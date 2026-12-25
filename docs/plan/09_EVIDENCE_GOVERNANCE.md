# 09 — Gobernanza de evidencias · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Marco

La evidencia es el único puente entre los detectores y el resto del sistema. Por ello se gobierna de
forma centralizada (P-03): **ningún consumidor accede a evidencias sin pasar por `EvidenceGate`** y
su política (`EvidencePolicyRegistry`). Esto evita que un detector bloqueado se use como si fuera
válido, que una evidencia provisional se presente como confirmada o que la IA cite datos no
autorizados.

## 2. Diagrama de flujo de evidencias (Mermaid)

```mermaid
flowchart LR
  D["Detector (domain)<br/>DET-01..DET-16"] --> DO["DetectorOutput (C-15)"]
  DO --> DE["DetectionEngine"]
  DE --> E0["Evidence (estado inicial)<br/>PROVISIONAL/EXPERIMENTAL"]
  E0 --> REG["EvidencePolicyRegistry<br/>(C-08)"]
  REG --> G["EvidenceGate"]
  G -->|allow| C["Consumidor<br/>(chat/dibujo/análisis/decisión/IA)"]
  G -->|deny| AUD["Auditoría (motivo)"]
  G -->|allow_with_restriction| C
  style G fill:#ffe0b2
  style AUD fill:#ffcdd2
  style E0 fill:#fff3e0
```

## 3. EvidencePolicyRegistry (C-08)

Registro central y **única vía** para definir políticas por detector. Campos (ver C-08 en
`06_DATA_CONTRACTS.md`): `policy_id`, `detector`, `version`, `allowed_states`, `permissions`,
`conditions`, `owner`, `effective_from_utc`, `changelog`.

Reglas:
1. Nadie registra políticas fuera del registro.
2. Cada política tiene un responsable (`owner`) — vinculado a DP-03.
3. Los cambios de política son versionados y auditados.
4. Las restricciones heredadas (D-008) se conservan salvo aprobación humana explícita.

### 3.1 Políticas iniciales (derivadas del catálogo AUDIT-AI3 [HECHO])

| Detector | Estado heredado | Uso heredado | Permisos heredados | Permisos propuestos en AMI NEXT |
|---|---|---|---|---|
| LIQUIDITY | IMPLEMENTED_NOT_VALIDATED | CONTEXT_ONLY | draw=True, chat/analysis=False | DRAW (heredado) |
| SUPPLY_DEMAND | IMPLEMENTED_NOT_VALIDATED | NONE | ninguno | ninguno (heredado) |
| FVG | IMPLEMENTED_NOT_VALIDATED | NONE | ninguno | ninguno hasta nueva aprobación (D-008) |
| STRUCTURE_V2 | EXPERIMENTAL_BLOCKED | NONE | ninguno | **BLOCKED** (D-008) |
| STRUCTURE_V1 | IMPLEMENTED_NOT_VALIDATED | CONTEXT_ONLY | ninguno | contexto exclusivamente (D-008) |
| EMA_GAP | IMPLEMENTED_NOT_VALIDATED | DIAGNOSTIC_ONLY | chat/analysis=True, draw=False | CHAT, ANALYSIS (diagnóstico) |

Regla adicional: **ningún detector está `validated`** hoy [HECHO]. La promoción a `CONFIRMED` exige
datos históricos reales y aprobación del responsable del dominio (D-010, D-011, DP-03).

## 4. EvidenceGate

- Contrato de salida: verdict `allow / deny / allow_with_restriction`, con `motivo`, `policy_id`,
  `policy_version`, `audit_id`.
- **Obligatoriedad total**: chat, dibujo, análisis, decisión e IA pasan por él. No existe otra vía.
- `BLOCKED` es irrompible: siempre `deny`, sin excepciones ni flags.
- Todo `deny` queda auditado con motivo legible; todo `allow` cita `policy_id` y `policy_version`.

## 5. Estados y transiciones

| Estado | Significado | Transición permitida a |
|---|---|---|
| `PROVISIONAL` | Trazable, sin permisos de consumo. | CONFIRMED (con aprobación) / EXPERIMENTAL / BLOCKED |
| `EXPERIMENTAL` | En experimentación; consumo restringido. | CONFIRMED / BLOCKED |
| `CONFIRMED` | Validada con datos reales y aprobación humana. | BLOCKED (si se invalida) |
| `BLOCKED` | Irrompible. | — (sólo desbloqueo por aprobación humana explícita, documentada) |

Camino a `CONFIRMED`: datos históricos reales + resultados esperados aprobados por la persona
responsable del dominio (DP-03). Las fixtures `is_simulated=True` **no bastan** (D-010).

## 6. Permisos

- `DRAW`: autoriza anotación en el gráfico.
- `CHAT`: autoriza mención en el chat.
- `ANALYSIS`: autoriza uso en análisis/escenarios.
- `DECISION`: autoriza uso en la decisión analítica.

Reglas:
1. Conceder `CHAT` no concede `DECISION`.
2. El permiso se concede por política, no por implementación.
3. El estado efectivo es `mínimo(estado de la entrada, techo del detector)` (herencia [HECHO]
   `backend/app/models/evidence.py::effective_status`).

## 7. Migración diseñada (no ejecutada) del catálogo AUDIT-AI3

Tabla de correspondencia [PROPUESTA], pendiente de aprobación. El catálogo actual se conserva
intacto [HECHO].

| AUDIT-AI3 (legado) | AMI NEXT (propuesto) |
|---|---|
| `computed` (estado de cómputo) | evidencia nace `PROVISIONAL` |
| `traceable` | `PROVISIONAL` |
| `usable_chat` | `CONFIRMED` con permiso `CHAT` |
| `usable_analysis` | `CONFIRMED` con permiso `ANALYSIS` |
| `usable_draw` | `CONFIRMED` con permiso `DRAW` |
| `BLOCKED` | `BLOCKED` |
| `PublicStatus.experimental_blocked` | `EXPERIMENTAL`/`BLOCKED` |
| `allowed_use=context_only` | permiso de contexto (no consumo) |
| `allowed_use=diagnostic_only` | `CHAT`+`ANALYSIS` diagnóstico |
| `allowed_use=none` | sin permisos |
| `validated=true` (ninguno hoy) | requisito para `CONFIRMED`+`DECISION` |

## 8. Procedencia y trazabilidad

- `evidence_key` (herencia [HECHO]): `{detector}:{snapshot_id}:{direction}:{origin_bar_index}:{hash12}`.
- Toda evidencia declara: `snapshot_id`, `as_of`, detector, versión de regla, procedencia.
- La auditoría registra quién, qué, cuándo y con qué política.

## 9. Consumo autorizado

| Consumidor | Permiso mínimo | Restricción |
|---|---|---|
| Gráfico (anotaciones) | DRAW | 4 requisitos de `may_draw` [HECHO]. |
| Chat AMI | CHAT | No reconstruye reglas. |
| Análisis/escenarios | ANALYSIS | — |
| Decisión | DECISION | Único productor (D-016). |
| IA | CHAT/ANALYSIS (según contexto) | No crea evidencias ni cambia estados. |

## 10. Pruebas EvidenceGate (mínimo 15)

1. Evidencia `BLOCKED` ⇒ `deny` siempre, sin flags.
2. Permiso insuficiente ⇒ `deny` con motivo.
3. Evidencia desconocida ⇒ `deny`.
4. Snapshot_id distinto al del store ⇒ `deny`.
5. Techo del detector limita el estado efectivo.
6. `allow` cita `policy_id` y `policy_version`.
7. `deny` queda auditado.
8. Transición `PROVISIONAL→CONFIRMED` sin aprobación ⇒ rechazo.
9. Fixtures `is_simulated` no promueven a CONFIRMED.
10. `may_draw` con 4 requisitos [HECHO].
11. Prefijos prohibidos en `evidence_keys` (supply_demand:, fvg:, structure_v1:, structure_v2:) [HECHO].
12. `usable()` filtra por umbral [HECHO].
13. Determinismo de `evidence_key` [HECHO, test AI3-1].
14. Estado efectivo = mínimo(entrada, techo) [HECHO].
15. Auditoría append-only de decisiones del gate.

## 11. Criterios de aceptación

1. `EvidencePolicyRegistry` es el único registro de políticas.
2. `EvidenceGate` es obligatorio para todo consumidor.
3. `BLOCKED` es irrompible.
4. Estados y permisos están definidos y distintos.
5. La migración de AUDIT-AI3 está diseñada, no ejecutada.
6. Restricciones heredadas (Structure V2, Structure V1, FVG) se conservan.
7. Toda evidencia declara snapshot_id, as_of, detector, versión de regla.
8. Toda decisión del gate queda auditada.
9. Las fixtures no promueven a CONFIRMED.
10. Ningún detector está validado sin datos reales y aprobación humana.

## 12. Riesgos

| Riesgo | Mitigación |
|---|---|
| Gate demasiado restrictivo ⇒ nada usable | `deny` con motivo legible; revisable en F4. |
| Evidencia bloqueada usada por la IA | Validación de completados + prefijos prohibidos [HECHO]. |
| Política registrada fuera del registro | Architecture test + code review. |
| Promoción prematura a CONFIRMED | Requiere datos reales + aprobación humana. |

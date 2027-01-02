# 20 — Registro de decisiones · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Decisiones tomadas (D-nnn)

| ID | Decisión | Fuente | Clase |
|---|---|---|---|
| D-001 | Greenfield aislado, coexistente con AMI v1; no sustituye ni migra. | Encargo §4.2 | [APROBADO] |
| D-002 | Expediente en `docs/ami-next/`. | Encargo §4.1 | [APROBADO] |
| D-003 | Contratos nuevos e internos; heredados congelados, sin migración en bloque. | Encargo §4.3 | [APROBADO] |
| D-004 | Se aprovecha el catálogo AUDIT-AI3 y se diseña su migración (no se ejecuta). | Encargo §4.4 | [APROBADO] |
| D-005 | Estados de evidencia: CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED. | Encargo §4.4 | [APROBADO] |
| D-006 | Permisos: DRAW/CHAT/ANALYSIS/DECISION. | Encargo §4.4 | [APROBADO] |
| D-007 | `EvidencePolicyRegistry` central + `EvidenceGate` obligatorio. | Encargo §4.4 | [APROBADO] |
| D-008 | Restricciones heredadas: Structure V2 BLOCKED; V1 contexto; FVG sin uso. | Encargo §4.4 | [APROBADO] |
| D-009 | Reglas duplicadas del frontend fuera de Fase 0 (deuda prioritaria). | Encargo §4.5 | [APROBADO] |
| D-010 | Fixtures `is_simulated=True` útiles para prueba, insuficientes para cerrar. | Encargo §4.6 | [APROBADO] |
| D-011 | Aprobador funcional pendiente de designación. | Encargo §4.7 | [APROBADO] |
| D-012 | `domain/` única lógica pura; `engines/` orquesta sin duplicar. | Encargo §4.8 | [APROBADO] |
| D-013 | REUSE/REWRITE/ISOLATE/REJECT por detector; sin trasladar código. | Encargo §4.8 | [APROBADO] |
| D-014 | Snapshot/Preview separados, inmutabilidad profunda, `SnapshotFactory` única. | Encargo §6.B | [APROBADO] |
| D-015 | `AnalysisContext` único y versionado. | Encargo §6.C | [APROBADO] |
| D-016 | Un único productor de `Decision`. | Encargo §6.H | [APROBADO] |
| D-017 | IA subordinada al motor determinista. | Encargo §6.J | [APROBADO] |
| D-018 | Snapshot y contexto por temporalidad; compositor sólo combina contextos. | Encargo §6.I | [APROBADO] |
| D-019 | Anti-lookahead obligatorio (`DetectionInput`). | Encargo §8 | [APROBADO] |
| D-020 | `VersionRegistry` central, SemVer, versionado por análisis. | Encargo §7 | [APROBADO] |
| D-021 | Sin microservicios ni colas sin justificación. | Encargo §5 | [APROBADO] |
| D-022 | Sin operaciones financieras reales; `trading_implemented=False`. | AGENTS.md §4 | [APROBADO] |
| D-023 | Almacenamiento SQLite (línea base). | AGENTS.md §6 | [APROBADO] |
| D-024 | Código de AMI NEXT en `ami-next/` aislado de `backend/`. | Este expediente | [PROPUESTA] |
| D-025 | Monolito modular con API + trabajador + SPA. | Este expediente | [PROPUESTA] |
| D-026 | Implementación de Swing High/Low (DET-02) en el dominio, DTO y UI. | F3 | [APROBADO] | -- DP-06 limitado a DET-02; D-008 sin cambios |
| D-027 | Regla DET-06/DET-07 (Equal Highs/Lows): entrada swings confirmados DET-02 (solo velas cerradas); referencia = primer swing (no recalcula); otro swing se une si abs(p-ref) <= ref*tol, tol=0.001 configurable; se muestra desde el segundo swing confirmado; roto si cierre posterior al primer swing supera ref*(1+tol) en máximos o cae bajo ref*(1-tol) en mínimos; nivel roto no admite más swings (si ya tenía dos, se conserva como roto); si encaja en varios niveles activos usa el más antiguo. Limitación: no detecta máximos/mínimos iguales que DET-02 descarta por cercanía. Adelanto de DET-06/07 desde F4 por dependencia satisfecha con DET-02. DP-03 no resuelto. | F4->adelantado | [APROBADO] | -- Regla autorizada por propietario; D-008/DP-03 sin cambios |
| D-028 | Regla DET-14 (Falsas rupturas/fakeout) sobre niveles confirmados DET-06/07: solo velas j > confirmed_idx; entrada velas cerradas OHLC + niveles DET-06/07. Banda ref*(1±tol), tol=0.001. Fakeout HIGH: high_j > upper y close_j <= upper. Fakeout LOW: low_j < lower y close_j >= lower. Confirmación: cierre de j. Invalidación: solo si cierre fuera de banda en misma dirección en j+1..j+3; después no cambia. No emitir otra falsa ruptura del mismo nivel entre j+1 y j+3. No evaluar nivel ya roto (broken_idx <= j). DTO sin confirmed_date (repite date). DP-03 no resuelto. | F3/F4 | [APROBADO] | -- Regla autorizada por propietario; D-008/DP-03 sin cambios |

## 2. Decisiones pendientes (DP-nn)

| ID | Pendiente | Bloquea | Clase |
|---|---|---|---|
| DP-01 | Ampliación de la línea base "sólo diario, sin intradía" a 15m/1h/4h. | F0, F2 | [PENDIENTE] |
| DP-02 | Identidad de los siete contratos inicialmente aprobados. | F0 | [PENDIENTE] |
| DP-03 | Designación de la persona responsable del dominio. | Cierre de detectores | [PENDIENTE] |
| DP-04 | Ámbito de activos de AMI NEXT. | F1, F2 | [PENDIENTE] |
| DP-05 | Fuente de datos gratuita y con licencia para intradía. | F2 | [PENDIENTE] |
| DP-06 | Reglas exactas de los 16 detectores. **Resueltos: DET-02 (Swing High/Low), DET-06/DET-07 (Equal Highs/Lows, adelantados de F4) y DET-14 (Falsas rupturas/fakeout). Los 12 restantes siguen pendientes.** | F3/F4 | [APROBADO] |
| DP-07 | Stack tecnológico concreto. | F1 | [PENDIENTE] |

## 3. ADRs adicionales (derivados)

- ADR-001 (heredado [HECHO] docs\ARCHITECTURE.md §6): consenso 4/4 inmutable.
- ADR-002 (heredado): P2 como compuerta única.
- ADR-003 (heredado): persistencia JSONL append-only para señales/transiciones.
- ADR-004 (heredado): proveedor forzado por símbolo, sin fallback.
- ADR-005 (heredado): módulos experimentales informativos, fuera del consenso.

## 4. Criterios de aceptación del registro

1. Toda decisión tiene ID, descripción, fuente y clase.
2. Ninguna decisión pendiente aparece como aprobada.
3. Las decisiones heredadas de AMI v1 se marcan [HECHO].
4. Los bloqueos DP-nn están mapeados a fases.

# 12 — IA y Chat AMI · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Principio (D-017)

La IA es **subordinada al motor determinista**. Explica, resume y responde sobre contexto validado.
Nunca crea evidencias, nunca altera detectores, nunca cambia estados de validación, nunca inventa
precios, nunca genera decisiones independientes, nunca ignora bloqueos, nunca presenta hipótesis
como hechos.

## 2. Diagrama de integración de IA (Mermaid)

```mermaid
flowchart LR
  AC["AnalysisContext (C-09)"] --> G["EvidenceGate<br/>(sólo evidencias permitidas)"]
  DEC["Decision (C-11)"] --> G
  G --> REQ["AIAnalysisRequest (C-13)"]
  REQ --> AD["Adaptador de IA<br/>(proveedor desacoplado)"]
  AD --> RAW["Respuesta cruda"]
  RAW --> VAL["Validador<br/>(validate_completion)"]
  VAL -->|válida| RES["AIAnalysisResponse (C-14)"]
  VAL -->|inválida| REJ["Rechazo tipado<br/>(unusable_evidence / unknown_evidence / unbacked_number)"]
  RES --> IF["Interfaces / Chat"]
  style G fill:#ffe0b2
  style VAL fill:#ffe0b2
  style REJ fill:#ffcdd2
```

## 3. Contratos C-13 y C-14

Ver `06_DATA_CONTRACTS.md` §C-13 y §C-14. Puntos clave:
- `AIAnalysisRequest` lleva `allowed_evidence_keys` (≤ 8, herencia [HECHO] `ai/gemini.py:176`,
  `ai/anthropic.py:80`).
- `AIAnalysisResponse` lleva `cited_evidence_keys`, `cited_numbers`, `uncertainty`,
  `missing_data`, `validated`.
- Adaptador de proveedor: arquitectura desacoplada (línea base §6: IA desacoplada del proveedor).

## 4. Capacidades y prohibiciones

| Permitido | Prohibido (con validación asociada) |
|---|---|
| Recibir el contexto completo y validado. | Crear evidencias oficiales → rechazo si aparecen claves nuevas. |
| Explicar estructura y liquidez. | Alterar detectores → no hay canal de escritura. |
| Resumir evidencias. | Cambiar estados de validación → no hay canal. |
| Explicar escenarios. | Inventar precios → `unbacked_number` (tolerancia 2 decimales) [HECHO]. |
| Responder preguntas. | Generar decisiones independientes → sólo `DecisionEngine` produce `Decision`. |
| Reconocer incertidumbre. | Ignorar bloqueos → prefijos prohibidos en `evidence_keys` [HECHO]. |
| Declarar datos ausentes. | Presentar hipótesis como hechos → `uncertainty` obligatorio. |
| Citar identificadores de evidencias. | — |

## 5. Validación de salidas de IA

Herencia [HECHO] `chat/ai_adapter.py::validate_completion`:
- `empty_answer`, `missing_provider_or_model`.
- `unusable_evidence:<keys>`: prefijo de `DetectorName` no usable ⇒ rechazo.
- `unknown_evidence:<keys>`: clave inexistente ⇒ rechazo.
- `unbacked_number:`: cifra sin respaldo (tolerancia de redondeo 2 decimales).

Además: `evidence_keys` limitadas a 8 al llamar al modelo; la IA sólo recibe evidencias gateadas.

## 6. Chat AMI

- Chat permanente que consulta `AnalysisContext` y decisiones oficiales.
- Responde preguntas sobre estructura, liquidez, temporalidad, confirmaciones, invalidaciones,
  escenarios, decisión.
- Distingue obligatoriamente: **CONFIRMED / PROVISIONAL / EXPERIMENTAL / BLOCKED / NO DISPONIBLE**.
- No reconstruye indicadores ni reglas por su cuenta (consume `AnalysisContext`).
- Si el contexto está desactualizado, lo declara (`ContextStale`), no silencia.
- Nunca propone órdenes (D-022).
- Herencia [HECHO] `chat/context.py`: `CONTEXT_VERSION="ami-context-3"`, `STRUCTURE_BLOCKED`
  inyectado en `ctx.structure`, `evidence_keys` = snapshot + indicadores computed + quality +
  provenance + sólo `usable_keys`; `instruction` literal que declara los detectores no habilitados.

## 7. Contrato de respuesta del chat

DTO con: `answer`, `context_id`, `snapshot_id`, `evidence_keys`, `cited_numbers`,
`uncertainty`, `missing_data`, `validation_status`. Ejemplo JSON (corto):

```json
{"answer":"Estructura: ...","context_id":"ctx-1","snapshot_id":"snap-1","evidence_keys":["ema_gap:snap-1:..."],"cited_numbers":[103.5],"uncertainty":"media","missing_data":["liquidez: no habilitada"],"validation_status":"ok"}
```

## 8. Pruebas

- AI context tests: el contexto que recibe la IA es el gateado.
- Tests de citas: toda cita debe existir y ser usable.
- Tests de bloqueo: evidencias bloqueadas no aparecen.
- Tests de no-decisión: la IA no produce `Decision`.
- Herencia [HECHO]: `test_ai3_integration.py` (9 tests AI3-1..9), `test_ai3_live_regression.py`
  (9 tests L1..L6), `test_ai_completion_contract.py`, `test_ai_tools_respect_snapshot.py`.

## 9. Criterios de aceptación

1. La IA recibe sólo contexto gateado.
2. La IA no crea evidencias ni decisiones.
3. La IA cita identificadores de evidencias existentes y usables.
4. Cifras sin respaldo son rechazadas.
5. Evidencias bloqueadas no se filtran.
6. El chat distingue los 5 estados.
7. El chat no reconstruye reglas.
8. El chat declara datos ausentes.
9. La arquitectura de IA es desacoplada del proveedor.
10. No hay decisiones paralelas.

## 10. Riesgos

| Riesgo | Mitigación |
|---|---|
| Alucinación de precios | `unbacked_number` + tolerancia 2 decimales. |
| Decisiones paralelas por la IA | Canal de escritura inexistente + architecture test. |
| Fuga de evidencia bloqueada | Prefijos prohibidos + validación. |
| Coste de proveedor | Límite de evidencias (≤ 8) + rate limit. |
| Dependencia de red | Adaptador desacoplado; tests offline. |

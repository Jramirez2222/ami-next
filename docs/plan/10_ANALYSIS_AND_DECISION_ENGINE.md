# 10 — Motor de análisis y decisión · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. AnalysisContextEngine

Construye el `AnalysisContext` (C-09) — contexto único y versionado (D-015) — consumido por todos
los módulos sin reconstrucciones independientes.

Campos (ver C-09): `analysis_id`, `context_id`, `snapshot_id`, símbolo, temporalidad, calidad de
datos, indicadores, tendencia, estructura, liquidez, evidencias (gateadas), limitaciones,
conflictos, versiones utilizadas, timestamp de análisis.

Reglas:
1. Un único constructor (`AnalysisContextEngine`).
2. Inmutable tras construcción.
3. Las evidencias que contiene ya pasaron por `EvidenceGate`.
4. Los conflictos se registran, nunca se resuelven en silencio (herencia [HECHO]
   `engine/trend_conflict.py`).

## 2. Indicators Engine

Indicadores: EMA20, EMA50, RSI(14), MACD(12,26,9), ATR(14), volumen, volumen relativo, y otros
que se justifiquen. Para cada uno: fórmula, período, inicialización, datos insuficientes, precisión
numérica (herencia [HECHO] `engine/indicators.py`).

| Indicador | Fórmula/parámetros | Semilla/insuficiente | Precisión |
|---|---|---|---|
| EMA20/EMA50 | α = 2/(span+1) | primer valor como semilla; `None` + motivo si falta dato | decimal |
| RSI(14) | Wilder, α = 1/period | ≥ 15 barras; `None` + motivo | decimal |
| MACD | 12, 26, 9 | ≥ 34 barras | decimal |
| ATR(14) | Wilder | ≥ 15 barras | decimal |
| Volumen | serie directa | ≥ 1 barra | decimal |
| Volumen relativo | volumen / media móvil | ≥ N barras | decimal |
| OBV | semilla 0 | ≥ 1 barra | decimal |

Regla: los indicadores son **evidencia auxiliar**; no deciden por sí solos la estructura del
mercado (§6.E). El histograma MACD reportado como "histograma" debe usar el histograma real, no la
línea (pendiente [HECHO] docs\ESTADO_2026-11-15.md §38).

## 3. Market Scenario Engine (C-10)

Escenarios: ALCISTA / BAJISTA / NEUTRAL. Cada uno declara:

| Campo | Contenido |
|---|---|
| Evidencias a favor | lista de `Evidence` (gateadas) |
| Evidencias en contra | lista de `Evidence` |
| Condiciones de confirmación | lista de condiciones verificables |
| Condiciones pendientes | lista |
| Niveles relevantes | lista de niveles |
| Condiciones de invalidación | lista |
| Calidad de información | `QualityLevel` |
| Grado de incertidumbre | [0,1], **no es probabilidad calibrada** sin validación (§6.G) |

Reglas heredadas [HECHO] `engine/scenarios.py`: `RULES_VERSION=1.1.0`, pesos `_TREND_WEIGHT=2.0`,
`_MACD_WEIGHT=1.5`, `_POSITION_WEIGHT=1.0`, `_RSI_WEIGHT=1.0`; `score ∈ [0,1]` **no es
probabilidad**; `provenance=hypothesis`; si faltan indicadores clave → un único escenario neutral.
Sin look-ahead ni IA generativa. Los pesos son fijos y no se cambian sin autorización (regla de AMI
v1).

## 4. Decision Engine (C-11)

- **Único productor oficial de `Decision`** (D-016). Chat, IA, API y frontend nunca crean
  decisiones paralelas.
- Separación estricta: Evidencia / Escenario / Diagnóstico / Decisión analítica / Candidato de
  operación.
- La decisión explica por qué **acepta, mantiene, invalida o rechaza** un escenario.
- Candidato de operación: informativo, **no es una orden** (D-022).
- Trazabilidad: qué evidencias y versiones soportan la decisión (`AnalysisRunManifest` C-16).

## 5. Diagrama de decisión analítica (Mermaid)

```mermaid
flowchart TB
  EV["Evidencias gateadas<br/>(EvidenceGate)"] --> SC["ScenarioEngine<br/>ALCISTA / BAJISTA / NEUTRAL"]
  SC --> DIAG["Diagnóstico<br/>(conflictos declarados)"]
  DIAG --> DEC["DecisionEngine<br/>(único productor)"]
  DEC -->|acepta| A["Decisión: aceptar escenario"]
  DEC -->|mantiene| M["Decisión: mantener"]
  DEC -->|invalida| I["Decisión: invalidar<br/>+ motivo"]
  DEC -->|rechaza| R["Decisión: rechazar<br/>+ motivo"]
  A --> CO["Candidato de operación<br/>(informativo, no orden)"]
  M --> CO
  I --> CO
  R --> CO
  CO --> IF["Interfaces / Chat / IA"]
  style DEC fill:#ffe0b2
  style CO fill:#fff3e0
```

## 6. Relación con el motor de tendencia de tres fuentes

Herencia [HECHO] `engine/trend_conflict.py`: tres fuentes (`ema_gap`, `structure_v1`,
`structure_v2`); tabla 3/3 → `aligned`; 2/3 → `partial_conflict` (**nunca** `aligned`); 1/3 o tres
distintas → `conflict`; no computable → `insufficient`; tres neutras → `neutral`.
`suppresses_directional()` = `{partial_conflict, conflict, insufficient}`. El motor de decisión
respeta esta supresión: no produce dirección cuando está suprimida.

## 7. Criterios de aceptación

1. `AnalysisContext` es único y compartido (D-015).
2. Los indicadores son evidencia auxiliar (no deciden estructura).
3. `ScenarioEngine` produce escenarios con evidencias a favor/en contra.
4. El score no se presenta como probabilidad calibrada.
5. `DecisionEngine` es el único productor de `Decision` (D-016).
6. La decisión explica aceptar/mantener/invalidar/rechazar.
7. El candidato de operación no es una orden.
8. Los conflictos se registran, no se resuelven en silencio.
9. Toda decisión cita evidencias y versiones.
10. No hay decisiones paralelas por chat/IA/API/frontend.

## 8. Riesgos

| Riesgo | Mitigación |
|---|---|
| Decisión sin evidencia | EvidenceGate obligatorio + tests. |
| Doble productor de Decision | Architecture test de productor único. |
| Probabilidad malinterpretada | Regla documentada + tests de presentación. |
| Contexto desactualizado | Estado `ContextStale` visible, no silenciado. |
| Pesos de escenario cambiados sin autorización | Regla de AMI v1: pesos fijos, cambio requiere autorización. |

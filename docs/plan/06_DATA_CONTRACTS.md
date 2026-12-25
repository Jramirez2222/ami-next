# 06 — Contratos de datos · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Principios de contrato

1. **Validación en la frontera**: todo dato externo se valida al entrar; dentro del dominio se asume válido.
2. **Inmutabilidad**: los contratos publicados (`MarketSnapshot`, `AnalysisContext`, `Decision`, `Evidence`) son inmutables tras su construcción.
3. **Versionado SemVer** (D-020): cada contrato tiene versión `MAJOR.MINOR.PATCH`; cada análisis registra las versiones exactas (C-16).
4. **Compatibilidad**: cambios `MAJOR` rompen; `MINOR` añaden campos opcionales; `PATCH` corrigen sin cambiar semántica. Los consumidores deben tolerar campos desconocidos.
5. **Errores tipados**: cada contrato declara sus errores asociados (tabla de errores en `13_API_AND_FRONTEND.md`).
6. **Unicidad por análisis**: `analysis_id`, `snapshot_id`, `context_id` identifican de forma única.
7. **Timestamps UTC siempre** con los 5 timestamps distinguidos (apertura, cierre, disponibilidad, confirmación, análisis).
8. **Moneda**: USD por defecto, conservando moneda y valores originales (línea base).
9. **Procedencia y calidad**: todo dato de mercado lleva `provenance` y `quality_status`.
10. **`is_simulated`** identifica fixtures; nunca se presentan como datos reales.

## 2. Los 16 contratos

Cada contrato: propósito, productor, consumidores, campos (tabla), validaciones, ejemplo JSON, errores, estado.

### C-01 `Candle`

- Propósito: vela OHLCV normalizada de un proveedor.
- Productor: `MarketDataEngine` (a partir de adaptador outbound).
- Consumidores: `SnapshotEngine`, indicadores, detectores.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `open_time_utc` | datetime | sí | timestamp de apertura (UTC) |
| `close_time_utc` | datetime | sí | > open_time_utc |
| `available_at_utc` | datetime | sí | ≥ close_time_utc |
| `open` | decimal | sí | > 0 |
| `high` | decimal | sí | ≥ max(open, close) |
| `low` | decimal | sí | ≤ min(open, close) |
| `close` | decimal | sí | > 0 |
| `volume` | decimal | sí | ≥ 0 |
| `currency` | string | sí | ISO-4217 |
| `provider` | string | sí | id del proveedor |
| `is_simulated` | bool | sí | true sólo en fixtures |

Validaciones: monotonía temporal, OHLC coherente, precios > 0, volume ≥ 0 (herencia [HECHO] docs\proveedores-datos.md). Ejemplo JSON:

```json
{"open_time_utc":"2026-11-27T00:00:00Z","close_time_utc":"2026-11-27T01:00:00Z","available_at_utc":"2026-11-27T01:00:00Z","open":"100.00","high":"105.00","low":"99.00","close":"103.50","volume":"1234.5","currency":"USD","provider":"binance_spot","is_simulated":false}
```

### C-02 `MarketSnapshot`

- Propósito: snapshot oficial basado en velas cerradas (D-014).
- Productor: `SnapshotFactory` (único).
- Consumidores: `AnalysisContextEngine`, `MultiTimeframeEngine`, interfaces, chat, IA.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `snapshot_id` | string | sí | único |
| `symbol` | Symbol | sí | |
| `interval` | Interval | sí | |
| `bars` | list[Candle] | sí | sólo velas cerradas |
| `provider` | string | sí | |
| `provenance` | Provenance (C-05) | sí | |
| `quality` | QualityReport (C-04) | sí | |
| `market_ts_utc` | datetime | sí | timestamp de mercado |
| `ingested_at_utc` | datetime | sí | timestamp de ingestión |
| `as_of_utc` | datetime | sí | instante de análisis |
| `is_simulated` | bool | sí | |
| `content_hash` | string | sí | SHA-256 canónico |
| `contract_version` | string | sí | SemVer |
| `metadata` | object | no | extensible |

Validaciones: sólo velas cerradas (`close_time_utc ≤ as_of`), inmutabilidad profunda, hash estable. Ejemplo JSON (resumido):

```json
{"snapshot_id":"snap-abc","symbol":"AAPL","interval":"1d","bars":[{"open_time_utc":"2026-11-26T00:00:00Z","close_time_utc":"2026-11-26T23:59:59Z","available_at_utc":"2026-11-26T23:59:59Z","open":"190.00","high":"192.00","low":"188.00","close":"191.00","volume":"1000","currency":"USD","provider":"massive","is_simulated":false}],"provider":"massive","provenance":"observed","quality":{"quality_status":"ok","staleness_minutes":5,"bars_used":1,"is_simulated":false},"market_ts_utc":"2026-11-26T23:59:59Z","ingested_at_utc":"2026-11-27T00:05:00Z","as_of_utc":"2026-11-27T00:05:00Z","is_simulated":false,"content_hash":"sha256:...","contract_version":"1.0.0","metadata":{}}
```

### C-03 `MarketPreview`

- Propósito: vista provisional de vela abierta para representación visual.
- Productor: `SnapshotEngine` (camino paralelo).
- Consumidores: frontend (sólo visual), chat (sólo informativo).

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `preview_id` | string | sí | |
| `symbol` | Symbol | sí | |
| `interval` | Interval | sí | |
| `open_bar` | Candle | sí | vela abierta marcada `is_preview=true` |
| `as_of_utc` | datetime | sí | |
| `ttl_seconds` | int | sí | TTL corto |
| `is_preview` | bool | sí | siempre true |

Restricción: **no puede confirmar BOS, CHOCH ni decisiones analíticas** (D-014). Consumo limitado a visualización.

### C-04 `QualityReport`

- Propósito: calidad y procedencia de los datos.
- Productor: `MarketDataEngine`.
- Consumidores: snapshot, contexto, escenarios, decisiones, interfaces.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `quality_status` | enum | sí | ok / delayed / stale / insufficient / error / unknown / anomaly |
| `staleness_minutes` | int | sí | ≥ 0 |
| `bars_used` | int | sí | ≥ 0 |
| `provenance` | Provenance | sí | |
| `is_simulated` | bool | sí | |
| `gaps_detected` | int | no | |
| `duplicates_removed` | int | no | |
| `limitations` | list[string] | no | |

Regla: sólo `quality_status="ok"` habilita análisis (herencia [HECHO] `engine/quality.py`).

### C-05 `Provenance`

- Propósito: procedencia y licencia.
- Campos: `source_type` (observed/simulated/derived/hypothesis/imported), `provider`, `license`, `fetched_at_utc`, `is_simulated`.

### C-06 `DetectionInput`

- Propósito: entrada canónica de un detector (anti-lookahead, D-019).
- Productor: `DetectionEngine`.
- Consumidores: los 16 detectores en `domain/`.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `snapshot_id` | string | sí | |
| `symbol` | Symbol | sí | |
| `interval` | Interval | sí | |
| `as_of_utc` | datetime | sí | instante de análisis |
| `available_bars` | list[Candle] | sí | sólo velas con `close_time_utc ≤ as_of` |
| `contract_version` | string | sí | SemVer |
| `rule_version` | string | sí | versión de reglas del detector |
| `parameters` | object | no | parámetros del detector |

### C-07 `Evidence`

- Propósito: evidencia con estado y permisos.
- Productor: `DetectionEngine` (vía `EvidenceGate`).
- Consumidores: contexto, escenarios, decisiones, chat, IA, frontend (gateado).

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `detector` | DetectorName | sí | |
| `evidence_key` | string | sí | determinista, 5 partes |
| `snapshot_id` | string | sí | |
| `direction` | Direction | no | |
| `origin_bar_index` | int | no | |
| `origin_ts_utc` | datetime | no | |
| `normalized_level_or_range` | string | sí | |
| `value` | decimal | no | |
| `top` / `bottom` | decimal | no | |
| `source` | enum | sí | bars_closed / derivation |
| `quality` | string | sí | |
| `status` | EvidenceState | sí | CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED |
| `created_at_utc` | datetime | sí | |

### C-08 `EvidencePolicy`

- Propósito: política por detector (registro central).
- Productor: `EvidencePolicyRegistry`.
- Consumidores: `EvidenceGate`.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `policy_id` | string | sí | |
| `detector` | DetectorName | sí | |
| `version` | string | sí | SemVer |
| `allowed_states` | list[EvidenceState] | sí | |
| `permissions` | list[EvidencePermission] | sí | DRAW/CHAT/ANALYSIS/DECISION |
| `conditions` | object | no | |
| `owner` | string | sí | persona responsable |
| `effective_from_utc` | datetime | sí | |
| `changelog` | list[string] | no | |

### C-09 `AnalysisContext`

- Propósito: contexto común versionado (D-015).
- Productor: `AnalysisContextEngine` (único).
- Consumidores: todos los módulos, chat, IA.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `analysis_id` | string | sí | |
| `context_id` | string | sí | |
| `snapshot_id` | string | sí | |
| `symbol` | Symbol | sí | |
| `interval` | Interval | sí | |
| `data_quality` | QualityLevel | sí | |
| `indicators` | object | sí | |
| `trend` | object | sí | |
| `structure` | object | sí | |
| `liquidity` | object | sí | |
| `evidences` | list[Evidence] | sí | gateadas |
| `limitations` | list[string] | sí | |
| `conflicts` | list[string] | sí | |
| `versions` | AnalysisRunManifest (C-16) | sí | |
| `analyzed_at_utc` | datetime | sí | |

### C-10 `MarketScenario`

- Propósito: escenario de mercado (§6.G).
- Productor: `ScenarioEngine`.
- Consumidores: `DecisionEngine`, interfaces, chat, IA.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `kind` | ScenarioKind | sí | ALCISTA/BAJISTA/NEUTRAL |
| `evidence_for` | list[Evidence] | sí | |
| `evidence_against` | list[Evidence] | sí | |
| `confirm_conditions` | list[string] | sí | |
| `pending_conditions` | list[string] | sí | |
| `relevant_levels` | list[Level] | sí | |
| `invalidation_conditions` | list[string] | sí | |
| `info_quality` | QualityLevel | sí | |
| `uncertainty` | float | sí | [0,1], no es probabilidad calibrada sin validación |

### C-11 `Decision`

- Propósito: única decisión analítica oficial (D-016).
- Productor: `DecisionEngine` (único).
- Consumidores: interfaces, chat, IA.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `decision_id` | string | sí | |
| `analysis_id` | string | sí | |
| `accepted_scenario` | ScenarioKind | sí | |
| `supporting_evidence` | list[Evidence] | sí | |
| `opposing_evidence` | list[Evidence] | sí | |
| `rationale` | string | sí | explicación |
| `operation_candidate` | object | no | candidato informativo, no orden |
| `versions` | AnalysisRunManifest (C-16) | sí | |
| `decided_at_utc` | datetime | sí | |

### C-12 `MultiTimeframeContext`

- Propósito: composición de contextos por TF (D-018).
- Productor: `MultiTimeframeEngine`.
- Consumidores: interfaces, chat, IA.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `context_id` | string | sí | |
| `contexts` | map[Interval, ContextId] | sí | |
| `alignment` | Alignment | sí | aligned/partial/conflict/insufficient |
| `conflicts` | list[Conflict] | sí | |
| `hierarchy` | Hierarchy | sí | |
| `gaps` | list[Gap] | sí | |
| `global_quality` | QualityLevel | sí | |
| `as_of_utc` | datetime | sí | |
| `versions` | AnalysisRunManifest (C-16) | sí | |

### C-13 `AIAnalysisRequest`

- Propósito: petición a la IA (desacoplada del proveedor).
- Productor: `application` (caso de uso).
- Consumidores: adaptador IA.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `request_id` | string | sí | |
| `analysis_context` | AnalysisContext (C-09) | sí | gateado |
| `decision` | Decision (C-11) | no | |
| `question` | string | no | pregunta del usuario |
| `allowed_evidence_keys` | list[string] | sí | ≤ 8 (herencia [HECHO]) |
| `provider` | string | no | preferencia, no obligatoria |
| `model` | string | no | |
| `max_tokens` | int | no | |

### C-14 `AIAnalysisResponse`

- Propósito: respuesta validada de la IA.
- Productor: adaptador IA + validador.
- Consumidores: interfaces, chat.

| Campo | Tipo | Oblig. | Restricción |
|---|---|---|---|
| `response_id` | string | sí | |
| `request_id` | string | sí | |
| `provider` | string | sí | |
| `model` | string | sí | |
| `answer` | string | sí | no vacía |
| `cited_evidence_keys` | list[string] | sí | deben existir y ser usables |
| `cited_numbers` | list[number] | no | deben estar respaldados |
| `uncertainty` | string | no | |
| `missing_data` | list[string] | no | |
| `validated` | bool | sí | true sólo si pasó validate_completion |

### C-15 `DetectorOutput` `[PROPUESTA]`

- Propósito: salida unificada de un detector.
- Justificación por consumidor: `EvidencePolicyRegistry` y `DetectionEngine` necesitan un contrato de
  salida común para evaluar políticas y construir evidencias. Sin él, cada detector emitiría una
  forma distinta y el gate no podría validar de forma uniforme.
- Campos: `detector`, `evidence` (C-07), `secondary_evidences`, `state`, `invalidations`,
  `parameters_used`, `rule_version`, `computed_at_utc`.

### C-16 `AnalysisRunManifest` `[PROPUESTA]`

- Propósito: versiones exactas por análisis (reproducibilidad, §7).
- Justificación por consumidor: motor de reproducibilidad y auditoría (`14_PERSISTENCE_AND_AUDIT.md`).
- Campos: `analysis_id`, `contract_versions` (mapa), `engine_version`, `rule_versions` (mapa detector→versión), `detector_versions`, `created_at_utc`.

## 3. Reglas transversales

- Timestamps: apertura, cierre, disponibilidad, confirmación, análisis — todos UTC, todos distintos por nombre.
- Unidades y moneda: USD por defecto, conservar moneda original; redondeo explícito, sin silencioso.
- Precisión numérica: decimales, no float para dinero; tolerancias numéricas explícitas en tests.
- `is_simulated`: true sólo en fixtures; nunca presentado como dato real.
- `quality_status`: herencia [HECHO] `engine/quality.py` (ok/delayed/stale/insufficient/error/unknown/anomaly).
- `provenance`: observed/simulated/derived/hypothesis/imported.
- `as_of`: instante de análisis; ningún detector ve datos posteriores.

## 4. VersionRegistry y SemVer

- Registro central: nombre del contrato, versión SemVer, fecha, estado (activo/deprecado), changelog.
- Cada análisis fija las versiones en `AnalysisRunManifest` (C-16).
- Política de deprecación: un contrato deprecado sigue legible durante N versiones; se elimina sólo con aprobación.
- Compatibilidad: consumidores toleran campos desconocidos; cambios `MAJOR` requieren migración documentada (no automática, D-003).

## 5. Los siete contratos inicialmente aprobados

El encargo indica que siete contratos son nuevos e internos de AMI NEXT, pero los documentos base
que los identifican **no existen** (README §0). Por tanto:

- **DP-02**: la identidad de los siete no puede determinarse aquí.
- Como `[PROPUESTA]` (marcada DP-02), se sugiere como criterio de selección los siete primeros del
  flujo crítico de datos (`Candle`, `MarketSnapshot`, `MarketPreview`, `QualityReport`,
  `Provenance`, `DetectionInput`, `Evidence`), **sin afirmar** que sean los aprobados.
- Ningún contrato se declara aprobado únicamente por estar en esta lista.

## 6. Matriz contrato → consumidor → fase → prueba

| Contrato | Consumidor principal | Fase | Prueba |
|---|---|---|---|
| C-01 Candle | MarketDataEngine | F2 | contract |
| C-02 MarketSnapshot | SnapshotEngine | F1 | immutability |
| C-03 MarketPreview | Frontend/chat | F1 | unit |
| C-04 QualityReport | MarketDataEngine | F2 | unit |
| C-05 Provenance | MarketDataEngine | F2 | unit |
| C-06 DetectionInput | DetectionEngine | F3 | anti-lookahead |
| C-07 Evidence | DetectionEngine | F4 | gate |
| C-08 EvidencePolicy | EvidencePolicyRegistry | F4 | unit |
| C-09 AnalysisContext | AnalysisContextEngine | F5 | unit |
| C-10 MarketScenario | ScenarioEngine | F6 | unit |
| C-11 Decision | DecisionEngine | F6 | uniqueness |
| C-12 MultiTimeframeContext | MultiTimeframeEngine | F7 | MTF |
| C-13 AIAnalysisRequest | application | F9 | contract |
| C-14 AIAnalysisResponse | interfaces | F9 | contract |
| C-15 DetectorOutput | DetectionEngine | F3 | contract |
| C-16 AnalysisRunManifest | persistencia | F10 | regression |

## 7. Correspondencia con contratos heredados (sólo referencia, no migración)

| Contrato heredado AMI v1 (congelado) | Contrato AMI NEXT | Nota |
|---|---|---|
| `Snapshot` (docs\ARCHITECTURE.md §4) | C-02 `MarketSnapshot` | Nuevo, inmutable profundo. |
| `Diagnosis` | C-09 `AnalysisContext` + C-11 `Decision` | Se separa contexto y decisión. |
| `StrategyResult` | C-11 `Decision` (candidato) | Informativo, fuera del consenso. |
| `SignalEvent` | (sin equivalente directo; auditoría) | Append-only heredado. |
| `Alert` | (sin equivalente directo; fuera de alcance) | No se migra. |
| `EvidenceEntry` / `EvidenceStore` | C-07 `Evidence` | Migración diseñada (D-004). |

## 8. Criterios de aceptación

1. Los 14 contratos obligatorios (§7 del encargo) están especificados con campos, validaciones y ejemplo JSON.
2. C-15 y C-16 están justificados por consumidor.
3. El VersionRegistry y SemVer están definidos.
4. La identidad de los siete contratos aprobados queda como DP-02 (no inventada).
5. La correspondencia con contratos heredados es sólo referencia.
6. Todos los contratos declaran productor y consumidores.
7. Las validaciones son explícitas y testeables.
8. Los timestamps UTC y los 5 timestamps están distinguidos.
9. `is_simulated` está presente donde aplica.
10. No hay código ejecutable ni migraciones reales.

## 9. Riesgos

| Riesgo | Mitigación |
|---|---|
| Contratos sobredimensionados | Revisión en F0; simplificación si procede. |
| Incompatibilidad con AMI v1 | Contratos congelados, no migrados (D-003). |
| Versionado inconsistente | VersionRegistry único y obligatorio. |
| Campos opcionales sin límite | Auditoría de cada contrato en F0. |

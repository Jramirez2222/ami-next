# 05 — Modelo de dominio · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Principios del dominio

- Lógica pura en `domain/` (P-08): sin E/S, sin reloj de sistema, sin red, sin base de datos,
  sin logging con efectos, sin IA, sin aleatoriedad.
- Inmutabilidad tras construcción: estructuras congeladas.
- Determinismo: mismas entradas ⇒ mismas salidas (P-06).
- El tiempo llega como parámetro (`as_of`); el reloj es inyectable en capas superiores.
- Identificadores canónicos y hashes deterministas (herencia de AUDIT-AI3, [HECHO] en
  `backend/app/models/evidence.py`).

## 2. Diagrama de dominio (Mermaid classDiagram)

```mermaid
classDiagram
  class MarketSnapshot {
    +SnapshotId id
    +Symbol symbol
    +Interval interval
    +list~Candle~ bars
    +Provenance provenance
    +QualityLevel quality
    +datetime marketTs
    +datetime ingestedAt
    +bool isSimulated
    +string contentHash
    +ContractVersion contractVersion
  }
  class MarketPreview {
    +SnapshotId id
    +bool isPreview
    +Candle openBar
  }
  class AnalysisContext {
    +AnalysisId analysisId
    +ContextId contextId
    +SnapshotId snapshotId
    +Symbol symbol
    +Interval interval
    +QualityLevel dataQuality
    +indicators
    +trend
    +structure
    +liquidity
    +evidences
    +limitations
    +conflicts
    +versions
    +datetime analyzedAt
  }
  class Evidence {
    +DetectorName detector
    +string evidenceKey
    +SnapshotId snapshotId
    +Direction direction
    +int originBarIndex
    +datetime originTsUtc
    +string normalizedLevelOrRange
    +float value
    +QualityLevel quality
    +EvidenceState status
    +datetime createdAt
  }
  class EvidencePolicy {
    +PolicyId id
    +DetectorName detector
    +Version version
    +list~EvidenceState~ allowedStates
    +list~Permission~ permissions
    +conditions
  }
  class MarketScenario {
    +ScenarioKind kind
    +list~Evidence~ for
    +list~Evidence~ against
    +conditions confirm
    +conditions pending
    +list~Level~ relevantLevels
    +conditions invalidation
    +QualityLevel infoQuality
    +float uncertainty
  }
  class Decision {
    +DecisionId id
    +AnalysisId analysisId
    +ScenarioKind accepted
    +list~Evidence~ supporting
    +list~Evidence~ opposing
    +string rationale
    +list~Version~ versions
    +datetime decidedAt
  }
  class MultiTimeframeContext {
    +ContextId id
    +map~Interval,ContextId~ contexts
    +Alignment alignment
    +list~Conflict~ conflicts
    +Hierarchy hierarchy
    +list~Gap~ gaps
  }
  MarketSnapshot "1" --> "*" Candle
  AnalysisContext "1" --> "1" MarketSnapshot
  AnalysisContext "1" --> "*" Evidence
  Evidence "1" --> "1" EvidencePolicy
  MarketScenario "1" --> "*" Evidence
  Decision "1" --> "1" MarketScenario
  MultiTimeframeContext "1" --> "*" AnalysisContext
```

## 3. Agregados y entidades

| Agregado | Identidad | Atributos clave | Invariantes |
|---|---|---|---|
| `MarketSnapshot` | `snapshot_id` | bars (cerradas), provenance, quality, marketTs, ingestedAt, isSimulated, contentHash, contractVersion, symbol, interval | Sólo velas cerradas; inmutable; hash canónico estable. |
| `MarketPreview` | `snapshot_id` (derivado) | openBar, isPreview, TTL corto | No confirma BOS/CHOCH ni decisiones (D-014). |
| `AnalysisContext` | `context_id` | analysis_id, snapshot_id, símbolo, temporalidad, calidad, indicadores, tendencia, estructura, liquidez, evidencias, limitaciones, conflictos, versiones, analyzedAt | Único por análisis; inmutable tras construcción. |
| `Evidence` | `evidence_key` | detector, snapshot_id, direction, originBarIndex, originTsUtc, normalizedLevelOrRange, value, quality, status, createdAt | Clave determinista de 5 partes (herencia AUDIT-AI3). |
| `EvidencePolicy` | `policy_id` | detector, versión, estados permitidos, permisos, condiciones, responsable, fecha | Una política por (detector, versión). |
| `MarketScenario` | (analysis_id, kind) | kind, evidencias a favor/en contra, confirmación, pendientes, niveles, invalidación, infoQuality, uncertainty | Score no es probabilidad. |
| `Decision` | `decision_id` | analysis_id, escenario aceptado, evidencias a favor/en contra, rationale, versiones, decidedAt | Un único productor (D-016); una decisión por análisis. |
| `MultiTimeframeContext` | `context_id` | mapa TF→context_id, alineación, conflictos, jerarquía, gaps | Sólo combina contextos ya analizados (D-018). |
| `AnalysisRunManifest` | `analysis_id` | versiones de contrato, motor, reglas, detectores | Reproducibilidad (C-16 [PROPUESTA]). |

## 4. Value objects

| Value object | Descripción | Reglas |
|---|---|---|
| `Symbol` | Identificador de instrumento. | Normalizado, sin alias implícitos. |
| `Interval` / `Timeframe` | 5m, 15m, 1h, 4h, 1d, 1w, 1mo (herencia [HECHO] `models/market.py:95`). | Orden canónico; habilitados por catálogo. |
| `Price`, `Quantity` | Valores numéricos con precisión. | > 0 donde aplique; sin redondeo silencioso. |
| `TimestampUtc` | Con los 5 timestamps: apertura, cierre, disponibilidad, confirmación, análisis. | UTC siempre; distinguidos por nombre. |
| `QualityLevel` | ok / delayed / stale / insufficient / error / unknown / anomaly (herencia [HECHO]). | Sólo `ok` habilita análisis. |
| `EvidenceState` | CONFIRMED / PROVISIONAL / EXPERIMENTAL / BLOCKED. | BLOCKED irrompible. |
| `EvidencePermission` | DRAW / CHAT / ANALYSIS / DECISION. | No hereda: CHAT no implica DECISION. |
| `Provenance` | observed / simulated / derived / hypothesis / imported. | `is_simulated` coherente. |
| `Direction` | alcista / bajista / neutral / none. | — |
| `ScenarioKind` | ALCISTA / BAJISTA / NEUTRAL. | — |
| `AnalysisId`, `ContextId`, `SnapshotId` | Identificadores únicos. | Deterministas cuando sea posible. |

## 5. Identificadores y determinismo

- `evidence_key` (herencia AUDIT-AI3 [HECHO], `backend/app/models/evidence.py`):
  `{detector}:{snapshot_id}:{direction}:{origin_bar_index}:{hash12(normalized_level_or_range)}`.
  Una clave por **evento**, nunca por tipo de detector. El valor crudo del nivel nunca aparece en la
  clave; se hashea a 12 hex con SHA-256.
- `snapshot_id`: identidad del snapshot; su hash canónico de contenido permite detectar cambios
  silenciosos.
- `analysis_id`, `context_id`: únicos por ejecución; permiten reconstruir el análisis histórico.
- Canonicidad: normalización ordenada, UTF-8, sin campos volátiles (timestamps de ingestión se
  registran pero no alteran el hash de contenido).

## 6. Invariantes del dominio (mínimo 12)

1. Un `MarketSnapshot` sólo contiene velas **cerradas** (por timestamp de cierre ≤ `as_of`).
2. `MarketSnapshot` es **profundamente inmutable** tras su construcción.
3. `MarketSnapshot` y `MarketPreview` son **objetos separados**; el preview nunca confirma BOS/CHOCH
   ni decisiones (D-014).
4. Un único `SnapshotFactory` construye snapshots (D-014).
5. Un único `AnalysisContextEngine` construye contextos (D-015).
6. `AnalysisContext` es único y compartido; no se reconstruye independientemente por módulo.
7. No se mezclan velas de distintas temporalidades en un mismo cálculo (D-018).
8. El estado efectivo de una evidencia es `mínimo(estado de la entrada, techo del detector)` (herencia
   AUDIT-AI3 [HECHO]).
9. `BLOCKED` es irrompible: el gate devuelve siempre `deny`.
10. La IA no crea evidencias, no altera detectores, no cambia estados de validación, no inventa
    precios, no genera decisiones (D-017).
11. Ningún detector ve datos posteriores a `as_of` (anti-lookahead, D-019).
12. Mismo snapshot + mismas versiones ⇒ mismo resultado (determinismo, P-06).
13. Un único productor de `Decision` (D-016).
14. `trading_implemented=False`: ningún artefacto produce órdenes (D-022).

## 7. Errores de dominio (diseño, sin código)

| Error de dominio | Causa | Tratamiento |
|---|---|---|
| `SnapshotNotClosed` | Vela abierta incluida en snapshot. | Rechazo en `SnapshotFactory`. |
| `LookaheadViolation` | Detector accede a datos posteriores a `as_of`. | Fallo de test / rechazo en runtime. |
| `EvidenceBlocked` | Consumo de evidencia `BLOCKED`. | `deny` del gate con motivo. |
| `PermissionDenied` | Permiso solicitado no concedido por la política. | `deny` con motivo. |
| `ContextStale` | Contexto desactualizado respecto al snapshot. | Estado visible, no se silencia. |
| `InsufficientData` | Menos barras de las requeridas. | `quality_status="insufficient"`, sin análisis direccional. |
| `MixedTimeframes` | Mezcla de velas de distintas temporalidades. | Error de dominio. |
| `ParallelDecision` | Intento de crear `Decision` fuera de `DecisionEngine`. | Prohibido por arquitectura; architecture test. |

## 8. Mapeo de referencia (SIN migración)

Tabla informativa: modelos heredados de AMI v1 → contratos AMI NEXT. Los contratos son **nuevos e
internos** (D-003); no se migra código ni datos.

| Modelo heredado AMI v1 (referencia) | Contrato AMI NEXT | Nota |
|---|---|---|
| `Snapshot` (docs\ARCHITECTURE.md §4) | C-02 `MarketSnapshot` | Nuevo, inmutable profundo. |
| `Diagnosis` (docs\ARCHITECTURE.md §4) | C-09 `AnalysisContext` + C-11 `Decision` | Se separa contexto y decisión. |
| `StrategyResult` (AMD/SL/M5) | C-11 `Decision` (candidato de operación) | Informativo, fuera del consenso. |
| `EvidenceEntry` / `EvidenceStore` (`backend\app\models\evidence.py`) | C-07 `Evidence` | Migración diseñada (D-004). |
| `DetectorStatus` (AUDIT-AI3) | C-08 `EvidencePolicy` | Estados y permisos. |
| `ChatSnapshot` (`backend\app\models\chat.py`) | C-02/C-09 | Referencia conceptual. |

## 9. Decisiones de dominio pendientes

- **DP-06**: reglas exactas de los 16 detectores (el encargo prohíbe inventarlas).
- **DP-03**: designación de la persona responsable del dominio que aprueba resultados esperados.
- **DP-01/DP-04/DP-05**: alcance de activos y temporalidades (afecta `Symbol`, `Interval`).
- **DP-02**: identidad de los siete contratos aprobados.

## 10. Criterios de aceptación del modelo de dominio

1. `domain/` no importa de ningún otro nivel (P-08).
2. Toda estructura es inmutable tras su construcción.
3. `MarketSnapshot` y `MarketPreview` son objetos distintos y no confundibles.
4. `EvidenceState` y `EvidencePermission` son tipos distintos (no se confluyen).
5. `evidence_key` es determinista y reproducible.
6. Los 5 timestamps están tipados y separados.
7. No hay aleatoriedad ni reloj de sistema en `domain/`.
8. El mapeo a modelos heredados es sólo referencia, no migración.

## 11. Riesgos

| Riesgo | Mitigación |
|---|---|
| Modelo de dominio demasiado abstracto | Validar con los 12 casos de referencia REF-01..REF-12. |
| Invariantes no verificables sin código | Architecture tests en F1. |
| Cambio de identificadores rompe trazabilidad | Versionado SemVer + `AnalysisRunManifest`. |
| Confusión `BLOCKED` con `EXPERIMENTAL` | Tipos distintos + gate irrompible. |

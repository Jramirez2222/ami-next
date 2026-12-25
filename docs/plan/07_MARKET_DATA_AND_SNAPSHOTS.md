# 07 — Datos de mercado y snapshots · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Market Data Engine

Responsabilidad: integrar proveedores, normalizar OHLCV, validar datos, controlar timestamps, detectar
faltantes/duplicados/corruptos, evaluar calidad y procedencia, gestionar cache y recuperación.
Los proveedores **no controlan la lógica de análisis** (D-001, línea base).

### 1.1 Integración y selección de proveedores

- Puerto outbound `MarketDataProvider` (CMP-45); adaptadores outbound implementan el puerto.
- Selección **sin fallback silencioso** (ADR-004, [HECHO] `backend/app/providers/selector.py`):
  cripto → `binance_spot` exclusivo; equity/ETF → `massive` luego `twelve_data`; fx/index →
  `twelve_data`; si nada disponible → `None` (el motor responde sin datos, no inventa).
- Proveedores verificados en AMI v1 [HECHO]: `binance_spot` (API pública, sin claves,
  `provenance=observed`), `massive` (acciones/ETF, AAPL delayed con plan free), `twelve_data`,
  `fixture` (sólo pruebas, `is_simulated=True`), más stubs `prepared_no_access`.
- Vela cerrada iff `ahora > close_time_utc` **estricto**; vela en curso nunca se fusiona con el
  motor (herencia [HECHO] docs\DATA_FLOW.md §76).
- Rate-limit: reintentos con backoff para 429/5xx; errores tipados (`ProviderFailure→502`,
  `ProviderRateLimited→503`, `UnsupportedRequest→400`) [HECHO].

### 1.2 Normalización OHLCV

- Salida: `Candle` (C-01): `open_time_utc`, `close_time_utc`, `available_at_utc`, OHLC, volume,
  currency, provider, is_simulated.
- Validación (herencia [HECHO] docs\proveedores-datos.md): monotonía temporal,
  `high ≥ max(open,close)`, `low ≤ min(open,close)`, `volume ≥ 0`, precios > 0.
- Procedencia: `Provenance` (C-05) con source_type, provider, license, fetched_at_utc,
  is_simulated.

### 1.3 Calidad y procedencia

- `QualityReport` (C-04): `quality_status` (ok/delayed/stale/insufficient/error/unknown/anomaly),
  `staleness_minutes`, `bars_used`, `provenance`, `is_simulated`, `gaps_detected`,
  `duplicates_removed`, `limitations`.
- Regla heredada [HECHO] `engine/quality.py`: sólo `quality_status="ok"` habilita análisis;
  bloquea `delayed, stale, insufficient, error, unknown, anomaly`.
- Anomalía: opt-in (`AMI_ALLOW_ANOMALY=1`), por defecto bloquea.
- Datos insuficientes: no genera análisis direccional.

### 1.4 Detección de problemas

- **Datos faltantes**: gaps en la serie; si el proveedor devuelve menos barras de las pedidas, se
  registra en `QualityReport.limitations`.
- **Duplicados**: deduplicación por timestamp; se registra `duplicates_removed`.
- **Datos corruptos**: validación OHLC; si falla, `quality_status="error"` y se bloquea.
- **Velas abiertas**: excluidas del snapshot por construcción (`SnapshotFactory` rechaza).

### 1.5 Cache y recuperación

- Cache en memoria (TTL por intervalo, herencia [HECHO] `providers/binance_spot_provider.py:79`:
  5m=30 s, 15m=60 s, 1h=60 s, 4h=300 s, 1d=300 s) y cache en disco opt-in (`data/cache.py`,
  `AMI_CACHE_ENABLED`).
- Recuperación: reintentos con backoff; si falla, el motor responde sin datos (no inventa).
- Invalidation: si `quality ∈ {stale, delayed, error, anomaly}` pasado el siguiente cierre teórico,
  se invalida (herencia [HECHO] `chat/snapshot.py`).

## 2. Snapshot Engine

### 2.1 Dos objetos separados (D-014)

| Objeto | Propósito | Contenido | Restricción |
|---|---|---|---|
| `MarketSnapshot` (C-02) | Información oficial basada en velas cerradas. | bars cerradas, provenance, quality, timestamps, hash, versiones. | Inmutable profundo; sólo `SnapshotFactory` lo construye. |
| `MarketPreview` (C-03) | Representación visual provisional de vela abierta. | openBar, TTL corto, is_preview=true. | **No puede confirmar BOS, CHOCH ni decisiones analíticas.** |

### 2.2 MarketSnapshot: campos y reglas

- Identidad: `snapshot_id` único.
- Hash canónico de contenido: normalización canónica (velas ordenadas por `open_time_utc`, UTF-8,
  campos estables) + SHA-256; permite detectar cambios silenciosos.
- Versiones: `contract_version` (SemVer) y referencia a `AnalysisRunManifest` (C-16).
- Procedencia: `provenance` (C-05).
- Calidad: `quality` (C-04).
- Timestamp del mercado: `market_ts_utc` (último cierre).
- Timestamp de ingestión: `ingested_at_utc`.
- Temporalidad: `interval`.
- Símbolo: `symbol`.
- Velas: `bars` (sólo cerradas).
- Metadatos: `metadata` (extensible, no afecta al hash de contenido).

### 2.3 SnapshotFactory (único constructor)

Responsabilidades:
1. Recibir series normalizadas + `as_of`.
2. Verificar que todas las velas tienen `close_time_utc ≤ as_of` (rechazo si no).
3. Verificar calidad mínima (`quality_status` no `error`/`unknown`); si falla, rechazo documentado.
4. Calcular `content_hash`.
5. Construir `MarketSnapshot` inmutable.
6. Registrar en auditoría la creación (quién, cuándo, con qué versión).

Rechazos documentados:
- Vela abierta en la serie → rechazo `SnapshotNotClosed`.
- `quality_status ∈ {error, unknown}` → rechazo `InsufficientQuality`.
- Timestamps futuros respecto a `as_of` → rechazo `LookaheadViolation`.
- Series vacía → rechazo `NoData`.

### 2.4 MarketPreview

- Construido por el mismo `SnapshotEngine` en un camino paralelo.
- Contiene la vela en curso (`is_preview=true`).
- TTL corto (herencia [HECHO]: 5m=60 s, 15m=300 s, 1h=900 s).
- Consumo limitado a visualización en frontend y chat informativo.
- **Prohibido** usarlo para confirmar BOS/CHOCH, calcular indicadores oficiales o alimentar
  decisiones.

## 3. Diagramas Mermaid

### 3.1 Flujo de datos end-to-end

```mermaid
flowchart LR
  P["Proveedor de mercado<br/>(adaptador outbound)"] --> V["Validación OHLCV"]
  V --> N["Normalización → Candle (C-01)"]
  N --> Q["QualityReport (C-04) + Provenance (C-05)"]
  Q --> SF["SnapshotFactory"]
  SF -->|velas cerradas| MS["MarketSnapshot (C-02)"]
  SF -->|vela abierta| MP["MarketPreview (C-03)"]
  MS --> ACE["AnalysisContextEngine"]
  ACE --> AC["AnalysisContext (C-09)"]
  AC --> DET["DetectionEngine → Evidence (C-07)"]
  DET --> G["EvidenceGate"]
  G --> SCE["ScenarioEngine → MarketScenario (C-10)"]
  SCE --> DCE["DecisionEngine → Decision (C-11)"]
  DCE --> IF["Interfaces / Chat / IA"]
  MP -. solo visual .-> FE["Frontend"]
  style MS fill:#e8f5e9
  style MP fill:#fff3e0
  style G fill:#ffe0b2
```

### 3.2 Construcción de snapshot

```mermaid
flowchart TB
  IN["Series normalizadas + as_of"] --> CHK1{"¿Todas las velas<br/>cerradas (close ≤ as_of)?"}
  CHK1 -- no --> R1["RECHAZO: SnapshotNotClosed"]
  CHK1 -- sí --> CHK2{"¿quality_status<br/>no error/unknown?"}
  CHK2 -- no --> R2["RECHAZO: InsufficientQuality"]
  CHK2 -- sí --> CHK3{"¿Sin timestamps futuros?"}
  CHK3 -- no --> R3["RECHAZO: LookaheadViolation"]
  CHK3 -- sí --> CHK4{"¿Serie no vacía?"}
  CHK4 -- no --> R4["RECHAZO: NoData"]
  CHK4 -- sí --> HASH["Calcular content_hash (SHA-256 canónico)"]
  HASH --> BUILD["Construir MarketSnapshot inmutable"]
  BUILD --> AUDIT["Registrar en auditoría"]
  AUDIT --> OUT["MarketSnapshot publicado"]
  style R1 fill:#ffcdd2
  style R2 fill:#ffcdd2
  style R3 fill:#ffcdd2
  style R4 fill:#ffcdd2
  style OUT fill:#c8e6c9
```

## 4. Reproducibilidad y anti-lookahead en la ingesta

- El snapshot sólo incluye velas con `close_time_utc ≤ as_of` (anti-lookahead por construcción).
- `as_of` se registra en `MarketSnapshot` y se propaga a `AnalysisContext` y `Decision`.
- Incorporar velas posteriores no puede alterar el resultado histórico del instante (test de prefijo,
  REF-10 en `16_TESTING_AND_REFERENCE_DATASETS.md`).
- Marca de datos posteriores: si un proveedor revisa una vela histórica, se registra en auditoría
  y se invalida el snapshot afectado (no se silencia).

## 5. Criterios de aceptación

1. Existe una única `SnapshotFactory` y ningún otro constructor de snapshots.
2. `MarketSnapshot` es profundamente inmutable.
3. `MarketSnapshot` y `MarketPreview` son objetos separados.
4. El preview no confirma BOS/CHOCH ni decisiones.
5. El snapshot sólo contiene velas cerradas.
6. El `content_hash` es estable y reproducible.
7. La calidad bloquea análisis si no es `ok`.
8. Los proveedores no controlan la lógica de análisis.
9. La selección de proveedor no tiene fallback silencioso.
10. Los rechazos de `SnapshotFactory` están documentados y auditados.

## 6. Riesgos

| Riesgo | Mitigación |
|---|---|
| Vela abierta incluida por error | Rechazo `SnapshotNotClosed` + test. |
| Hash inestable por campos volátiles | Canonicidad documentada; auditoría de hash. |
| Calidad degradada silenciada | Regla "sólo ok habilita" heredada. |
| Proveedor revisa datos históricos | Registro en auditoría + invalidación. |
| Cache stale | TTL + invalidación por calidad. |

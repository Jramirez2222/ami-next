# 04 — Catálogo de componentes · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Propósito

Catálogo completo de los componentes de AMI NEXT con su responsabilidad, entradas, salidas,
dependencias, contratos, pruebas y criterio de aceptación. Es la base para estimación, planificación
de F1–F11 y para los `architecture tests` (importaciones y responsabilidades).

Convención de identificadores: `CMP-nn`. Un componente = una responsabilidad única. Si una
responsabilidad se repite en dos componentes, es una violación de P-02/P-03.

## 2. Tabla maestra de componentes

| ID | Componente | Capa | Responsabilidad en una línea | Contratos | Pruebas |
|---|---|---|---|---|---|
| CMP-01 | Candle / Value Objects de mercado | domain/market | Vela OHLCV inmutable con timestamp de apertura y cierre, moneda, proveedor. | C-01 | unit |
| CMP-02 | MarketSnapshot | domain/market | Snapshot oficial inmutable de velas cerradas. | C-02 | unit, immutability |
| CMP-03 | MarketPreview | domain/market | Vista provisional de vela abierta; no confirma BOS/CHOCH ni decisiones. | C-03 | unit |
| CMP-04 | QualityReport | domain/market | Estado de calidad y procedencia de datos. | C-04 | unit |
| CMP-05 | Provenance | domain/market | Procedencia y licencia de los datos. | C-05 | unit |
| CMP-06 | DetectionInput | domain/shared | Entrada canónica de un detector con `as_of` y `available_bars`. | C-06 | contract, anti-lookahead |
| CMP-07 | Evidence | domain/evidence | Evidencia con estado y permisos. | C-07 | unit, gate |
| CMP-08 | EvidencePolicy | domain/evidence | Política por detector. | C-08 | unit |
| CMP-09 | AnalysisContext | domain/shared | Contexto común versionado. | C-09 | unit, immutability |
| CMP-10 | MarketScenario | domain/scenario | Escenario con evidencias a favor/en contra. | C-10 | unit |
| CMP-11 | Decision | domain/decision | Decisión analítica oficial. | C-11 | unit, uniqueness |
| CMP-12 | MultiTimeframeContext | domain/shared | Composición de contextos por TF. | C-12 | unit, MTF |
| CMP-13 | AIAnalysisRequest | domain/shared | Petición a la IA. | C-13 | contract |
| CMP-14 | AIAnalysisResponse | domain/shared | Respuesta validada de la IA. | C-14 | contract |
| CMP-15 | DetectorOutput | domain/shared | Salida unificada de detector [PROPUESTA]. | C-15 | contract |
| CMP-16 | AnalysisRunManifest | domain/shared | Versiones por análisis (reproducibilidad). | C-16 | contract |
| CMP-17 | DET-01 Tendencia | domain/structure | Regla de tendencia. | C-06/C-15 | unit, REF |
| CMP-18 | DET-02 Swing High/Low | domain/structure | Extremos locales. | C-06/C-15 | unit, REF |
| CMP-19 | DET-03 BOS | domain/structure | Ruptura de estructura por cierre. | C-06/C-15 | unit, REF |
| CMP-20 | DET-04 CHOCH | domain/structure | Cambio de carácter. | C-06/C-15 | unit, REF |
| CMP-21 | DET-05 Liquidity Sweep | domain/liquidity | Barrido de liquidez. | C-06/C-15 | unit, REF |
| CMP-22 | DET-06/07 Equal Highs/Lows | domain/levels | Igualdades de extremos. | C-06/C-15 | unit, REF |
| CMP-23 | DET-08 FVG | domain/liquidity | Fair Value Gap. | C-06/C-15 | unit, REF |
| CMP-24 | DET-09 Order Blocks | domain/liquidity | Bloques de órdenes. | C-06/C-15 | unit, REF |
| CMP-25 | DET-10 Imbalances | domain/liquidity | Desequilibrios. | C-06/C-15 | unit, REF |
| CMP-26 | DET-11 Impulsos | domain/motion | Desplazamientos fuertes. | C-06/C-15 | unit, REF |
| CMP-27 | DET-12 Retrocesos | domain/motion | Correcciones. | C-06/C-15 | unit, REF |
| CMP-28 | DET-13 Breakouts | domain/structure | Rupturas confirmadas. | C-06/C-15 | unit, REF |
| CMP-29 | DET-14 Falsas rupturas | domain/structure | Rupturas fallidas. | C-06/C-15 | unit, REF |
| CMP-30 | DET-15 Soportes/Resistencias | domain/levels | Niveles clave. | C-06/C-15 | unit, REF |
| CMP-31 | DET-16 Zonas de interés | domain/liquidity | Zonas de interés. | C-06/C-15 | unit, REF |
| CMP-32 | Indicadores (fórmulas puras) | domain/indicators | EMA, RSI, MACD, ATR, volumen. | C-09 (auxiliar) | unit |
| CMP-33 | MarketDataEngine | engines/market_data | Normalización OHLCV, calidad, procedencia, selección de proveedor. | C-01, C-04, C-05 | unit, integration |
| CMP-34 | SnapshotEngine + SnapshotFactory | engines/snapshot | Construcción única de snapshot/preview. | C-02, C-03 | unit, immutability |
| CMP-35 | AnalysisContextEngine | engines/context | Construcción del contexto común versionado. | C-09 | unit |
| CMP-36 | DetectionEngine | engines/detection | Orquesta detectores de domain/; sin segundas implementaciones. | C-06, C-07, C-15 | unit, integration |
| CMP-37 | IndicatorsEngine | engines/indicators | Cálculo aplicado de indicadores. | C-09 | unit |
| CMP-38 | ScenarioEngine | engines/scenario | Construcción de escenarios. | C-10 | unit |
| CMP-39 | DecisionEngine | engines/decision | Único productor de Decision. | C-11 | unit, uniqueness |
| CMP-40 | MultiTimeframeEngine | engines/multitimeframe | Composición de contextos por TF. | C-12 | unit, MTF |
| CMP-41 | EvidenceGate | application/gates | Compuerta obligatoria de evidencias. | C-07, C-08 | gate tests |
| CMP-42 | Casos de uso (application) | application/usecases | RunAnalysis, GetSnapshot, QueryEvidences, GetDecision, AskChat, GetStatus, ... | C-02, C-07, C-09, C-11, C-12 | integration |
| CMP-43 | EvidencePolicyRegistry | application (registro) | Registro central de políticas. | C-08 | unit, audit |
| CMP-44 | Puertos inbound | ports/inbound | Interfaces de casos de uso. | — | contract |
| CMP-45 | Puertos outbound | ports/outbound | MarketDataProvider, SnapshotRepository, ContextRepository, EvidenceRepository, ScenarioRepository, DecisionRepository, AuditLog, Cache, Clock, AiProvider, ConfigProvider, RateLimiter. | C-02, C-07, C-09, C-10, C-11 | contract |
| CMP-46 | Adaptadores inbound | adapters/inbound | HTTP/WS/CLI → ports/inbound. | DTOs | integration |
| CMP-47 | Adaptadores outbound (mercado) | adapters/outbound | Proveedores de mercado; selección sin fallback. | C-01, C-04, C-05 | integration |
| CMP-48 | Adaptadores IA | adapters/outbound | Proveedores de IA desacoplados. | C-13, C-14 | integration |
| CMP-49 | Persistencia (repositorios) | persistence/repositories | SQLite, migrations. | C-02, C-07, C-09, C-10, C-11, C-16 | integration, regression |
| CMP-50 | Cache | persistence/cache | Cache temporal con TTL. | C-02, C-09 | unit |
| CMP-51 | Interfaces API | interfaces/api | Rutas, DTOs, errores, paginación, versionado. | C-01..C-16 | API tests |
| CMP-52 | Chat AMI | interfaces/chat | Consulta de contexto y decisiones. | C-09, C-11 | integration |
| CMP-53 | System status | interfaces/system | Salud, versión, estado. | — | integration |
| CMP-54 | Frontend SPA | frontend/ | Visualización de DTOs; evidencias diferenciadas por estado. | DTOs | DTO tests |
| CMP-55 | Infrastructure | infrastructure/ | Config, secretos, logging, reloj, wiring. | — | unit |
| CMP-56 | Auditoría | persistence/audit | Registro append-only de cambios. | — | regression |

## 3. Detalle por grupos

### 3.1 Dominio: detectores (DET-01..DET-16)

Responsabilidad: reglas puras de negocio (P-08). Cada detector es un módulo con un único
propósito, recibiendo `DetectionInput` (C-06) y emitiendo `DetectorOutput` (C-15 [PROPUESTA]).
No importa nada fuera de `domain/`. Parámetros y reglas exactas en `08_TECHNICAL_DETECTORS.md`.

- Entradas: `DetectionInput` (snapshot_id, symbol, interval, as_of, available_bars, contract_version).
- Salidas: `DetectorOutput` (detector_id, evidencia, evidencias secundarias, estado, invalidaciones).
- Dependencias permitidas: `domain/indicators` (ATR para amplitud), `domain/shared` (tipos, tiempo).
- Dependencias prohibidas: `engines/`, `persistence/`, `interfaces/`, IA, proveedores.
- Pruebas: unit por detector + REF-01..REF-12 + anti-lookahead (prefijo) + repainting.
- Criterio de aceptación: regla exacta aprobada (DP-06) + tests verdes + datos históricos reales.

Restricciones heredadas que aplican a detectores específicos (D-008, [HECHO] en
`backend/app/models/evidence.py`):
- DET-03/DET-04 (BOS/CHOCH de Structure V2) → `BLOCKED`.
- Structure V1 → contexto exclusivamente (niveles no valen como evidencia).
- DET-08 (FVG) → sin uso autorizado hasta nueva aprobación.
- DET-05 (Liquidity Sweep) → sólo `DRAW`.
- DET-09/DET-16 (Order Blocks / Zonas de interés = supply/demand) → uso `NONE`.
- Ningún detector está `validated` hoy.

### 3.2 Motores (engines/)

Cada motor orquesta y aplica políticas; **no** contiene segundas implementaciones de detectores
(D-012). Todos consumen y producen contratos de dominio (ver `03_SYSTEM_ARCHITECTURE.md` §5).

| Motor | Entrada principal | Salida principal | Regla clave |
|---|---|---|---|
| MarketDataEngine | proveedor + símbolo + intervalo + as_of | series + QualityReport + Provenance | Proveedores no controlan la lógica de análisis. |
| SnapshotEngine (+SnapshotFactory) | series + as_of | MarketSnapshot / MarketPreview | Único constructor de snapshots (D-014). |
| AnalysisContextEngine | MarketSnapshot | AnalysisContext | Único constructor del contexto (D-015). |
| DetectionEngine | AnalysisContext | Evidence (vía EvidenceGate) | Orquesta, no reimplementa. |
| IndicatorsEngine | MarketSnapshot | valores auxiliares | Indicadores no deciden estructura. |
| ScenarioEngine | AnalysisContext + evidencias | MarketScenario | Score no es probabilidad. |
| DecisionEngine | AnalysisContext + escenarios + evidencias | Decision (único productor, D-016) | Explica aceptar/mantener/invalidar/rechazar. |
| MultiTimeframeEngine | varios AnalysisContext | MultiTimeframeContext | Sólo combina contextos ya analizados (D-018). |

### 3.3 Application

- **EvidenceGate** (CMP-41): compuerta obligatoria. Toda evidencia pasa por ella antes de llegar a
  cualquier consumidor. Devuelve `allow / deny / allow_with_restriction` con motivo, `policy_id`,
  `policy_version`, `audit_id`.
- **Casos de uso** (CMP-42): orquestan motores y puertos; no contienen reglas de dominio.
- **EvidencePolicyRegistry** (CMP-43): registro central; única vía para definir políticas por
  detector.

### 3.4 Puertos (ports/)

- **Inbound** (CMP-44): interfaces de casos de uso expuestos a `interfaces/`.
- **Outbound** (CMP-45): `MarketDataProvider`, `SnapshotRepository`, `ContextRepository`,
  `EvidenceRepository`, `ScenarioRepository`, `DecisionRepository`, `AuditLog`, `Cache`, `Clock`,
  `AiProvider`, `ConfigProvider`, `RateLimiter`. Cada uno describe qué se necesita, nunca cómo lo
  hace un proveedor concreto. Justificación por consumidor en `06_DATA_CONTRACTS.md` y
  `09_EVIDENCE_GOVERNANCE.md`.

### 3.5 Adaptadores (adapters/)

- **Inbound** (CMP-46): HTTP/WS/CLI traducen a puertos inbound; validación de entrada.
- **Outbound de mercado** (CMP-47): proveedores de mercado; selección sin fallback silencioso
  (ADR-004, [HECHO] en `backend/app/providers/selector.py`).
- **Outbound de IA** (CMP-48): proveedores de IA desacoplados (arquitectura desacoplada del
  proveedor, línea base §6).

### 3.6 Persistencia (persistence/)

- **Repositorios** (CMP-49): implementan puertos outbound; SQLite (D-023); sin lógica de negocio.
- **Cache** (CMP-50): temporal, con TTL; reconstruible.
- **Auditoría** (CMP-56): append-only.

### 3.7 Interfaces (interfaces/)

- **API** (CMP-51): rutas, DTOs, errores, paginación, versionado; no toca la API de AMI v1.
- **Chat AMI** (CMP-52): consulta de contexto y decisiones; distingue estados de evidencia.
- **System** (CMP-53): salud, versión, estado.

### 3.8 Frontend (frontend/)

- **SPA** (CMP-54): consumidora de DTOs; evidencias diferenciadas visualmente por estado
  (CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED); no recalcula reglas (§6.M). Deuda técnica D-009:
  las reglas duplicadas del frontend actual quedan fuera de Fase 0.

### 3.9 Infrastructure (infrastructure/)

- **Config, secretos, logging, reloj, wiring** (CMP-55): única capa que sabe cómo se despliega;
  reloj inyectable para anti-lookahead.

## 4. Reglas de aceptación del catálogo

1. Cada componente aparece una sola vez (sin duplicación de responsabilidad, P-02).
2. `domain/` no importa de ningún otro nivel (P-08).
3. `engines/` no contiene segundas implementaciones de BOS, CHOCH, FVG ni Liquidity Sweep (D-012).
4. `interfaces/` sólo consume puertos inbound y DTOs (no `domain/` directo).
5. `frontend/` no recalcula reglas (§6.M).
6. Toda evidencia pasa por `EvidenceGate` antes de llegar a cualquier consumidor (P-03).
7. `DecisionEngine` es el único productor de `Decision` (D-016).
8. `SnapshotFactory` es el único constructor de snapshots (D-014).
9. `AnalysisContextEngine` es el único constructor del contexto (D-015).
10. Cualquier componente nuevo requiere justificación y actualización de este catálogo.

## 5. Riesgos

| Riesgo | Mitigación |
|---|---|
| Duplicación de responsabilidad entre motores | Tabla maestra + architecture tests de imports. |
| Componentes sin dueño ni pruebas | Cada componente declara pruebas y criterio de aceptación. |
| Catálogo desactualizado respecto al código | Revisión obligatoria en cada fase (F0–F11). |
| Crecimiento no controlado del catálogo | Regla: componente nuevo requiere justificación. |

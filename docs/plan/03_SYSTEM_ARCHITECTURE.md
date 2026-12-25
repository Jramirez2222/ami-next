# 03 — Arquitectura del sistema · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Alcance y mapa de lectura

Este documento fija la **arquitectura física-lógica** de AMI NEXT: capas hexagonales, árbol de
carpetas (plano documental), diagramas y despliegue lógico. Es la contraparte estructural de
`02_ARCHITECTURE_PRINCIPLES.md` (principios y reglas) y precede al catálogo de componentes
(`04_COMPONENT_CATALOG.md`). El flujo de datos detallado vive en `07_MARKET_DATA_AND_SNAPSHOTS.md`;
el flujo de evidencias en `09_EVIDENCE_GOVERNANCE.md`; el de decisión en
`10_ANALYSIS_AND_DECISION_ENGINE.md`; el multitemporal en `11_MULTI_TIMEFRAME_DESIGN.md`; el de IA
en `12_AI_AND_CHAT_DESIGN.md`; las fases en `17_IMPLEMENTATION_ROADMAP.md`.

## 2. Arquitectura hexagonal: capas y dependencias

### 2.1 Mapa de capas

| Capa | Carpeta | Responsabilidad | Puede importar |
|---|---|---|---|
| Domain | `domain/` | Lógica pura de negocio (detectores, indicadores, evidencias, escenarios, decisiones, value objects, invariantes). | Sólo a sí mismo y biblioteca estándar. |
| Ports | `ports/` | Interfaces inbound/outbound: qué se necesita, nunca cómo. | `domain/` |
| Application | `application/` | Casos de uso, DTOs, `EvidenceGate` obligatorio. | `domain/`, `ports/` |
| Engines | `engines/` | Orquestación + aplicación de políticas; motores sin segundas implementaciones de detectores. | `domain/`, `application/`, `ports/` |
| Adapters | `adapters/` | Implementaciones de puertos outbound (proveedores de mercado, IA) e inbound (HTTP/WS/CLI). | `ports/`, `domain/` (tipos), `application/` (sólo inbound) |
| Persistence | `persistence/` | Adaptadores de almacenamiento (SQLite, cache, migrations). | `ports/`, `domain/` (tipos) |
| Interfaces | `interfaces/` | API, chat, system: rutas, DTOs, errores, paginación, versionado. | `ports/inbound/`, `application/dto/` |
| Infrastructure | `infrastructure/` | Config tipada, secretos, logging, reloj inyectable, composición/DI. | Cualquiera, sólo como composición. |
| Frontend | `frontend/` | SPA consumidora de DTOs. | DTOs publicados por la API. |

### 2.2 Reglas de dependencia prohibidas (las verifica la suite de `architecture tests`)

1. `domain/ → cualquier otro nivel` (incluidos `engines/`, `persistence/`, `interfaces/`, IA, API).
2. `engines/ → adapters/ | interfaces/ | persistence/` (los motores no saben quién los llama ni cómo se persiste).
3. `engines/ → engines/` por importación directa; la comunicación entre motores es por contratos de dominio (`MarketSnapshot`, `AnalysisContext`, `Evidence`, `Decision`). Excepción declarada: `ScenarioEngine` y `DecisionEngine` consumen `AnalysisContext` (contrato, no módulo).
4. `interfaces/ → domain/` (la capa API no modela reglas; sólo traslada DTOs).
5. Cualquier capa → código de AMI v1 (`backend/app/**`) — aislamiento D-001.
6. Cualquier capa → servicios externos sin pasar por un puerto en `ports/outbound/`.
7. `frontend/ → application/ | domain/` (recalcular reglas prohibido, §6.M del encargo).

### 2.3 Diagrama de capas (Mermaid)

```mermaid
flowchart TB
  subgraph Inbound["Capa inbound"]
    IF["interfaces/<br/>api · chat · system"]
    ADin["adapters/inbound<br/>HTTP · WS · CLI"]
  end
  subgraph App["Aplicación"]
    APP["application/<br/>casos de uso · DTOs · EvidenceGate"]
  end
  subgraph Ports["Puertos"]
    PI["ports/inbound"]
    PO["ports/outbound"]
  end
  subgraph Core["Dominio y orquestación"]
    ENG["engines/<br/>MarketData · Snapshot · Context<br/>Detection · Indicators · Scenario<br/>Decision · MultiTimeframe"]
    DOM["domain/<br/>detectores · indicadores · evidencias<br/>escenarios · decisiones · value objects"]
  end
  subgraph Outbound["Capa outbound"]
    ADo["adapters/outbound<br/>proveedores de mercado · IA"]
    PER["persistence/<br/>SQLite · cache · migrations"]
    INF["infrastructure/<br/>config · secretos · logging · DI"]
  end
  FE["frontend/ (SPA)"]

  IF --> APP
  ADin --> PI
  PI --> APP
  APP --> PO
  APP --> ENG
  ENG --> DOM
  ENG --> PO
  ADo -. implementa .-> PO
  PER -. implementa .-> PO
  INF -. compone .-> ADo
  INF -. compone .-> PER
  FE --> IF
  style DOM fill:#e8f5e9
  style ENG fill:#e1f5fe
  style APP fill:#fff3e0
```

## 3. Árbol de carpetas (plano documental; NO se crea nada)

```
ai-market-intelligence/                       # proyecto autorizado (raíz)
├── backend/                                   # AMI v1 — CONGELADO, sólo lectura
├── docs/ami-next/                             # ESTE EXPEDIENTE (única escritura autorizada)
└── ami-next/                                  # futuro código de AMI NEXT [PROPUESTA D-024]
    ├── domain/
    │   ├── market/                            # Candle (C-01), Value Objects, símbolos, intervalos
    │   ├── structure/                         # DET-01..DET-04, DET-13, DET-14 (reglas puras)
    │   ├── liquidity/                         # DET-05..DET-08, DET-10, DET-16
    │   ├── levels/                            # DET-06, DET-07, DET-15
    │   ├── motion/                            # DET-11, DET-12 (impulsos/retrocesos)
    │   ├── indicators/                        # fórmulas puras EMA/RSI/MACD/ATR/volumen
    │   ├── evidence/                          # Evidence, EvidencePolicy, evaluación pura
    │   ├── scenario/                          # reglas de escenario
    │   ├── decision/                          # reglas de decisión analítica
    │   └── shared/                            # tipos comunes, errores de dominio, tiempo de mercado
    ├── application/
    │   ├── usecases/                          # RunAnalysis, GetSnapshot, QueryEvidences, ...
    │   ├── gates/                             # EvidenceGate (obligatorio, D-007)
    │   └── dto/                               # DTOs de salida hacia interfaces
    ├── ports/
    │   ├── inbound/                           # casos de uso expuestos (interfaces → aplicación)
    │   └── outbound/                          # MarketDataProvider, SnapshotRepository, ...
    ├── adapters/
    │   ├── inbound/                           # HTTP/WS/CLI → ports/inbound
    │   └── outbound/                          # proveedores de mercado, IA → ports/outbound
    ├── engines/
    │   ├── market_data/                       # MarketDataEngine
    │   ├── snapshot/                          # SnapshotFactory/SnapshotEngine
    │   ├── context/                           # AnalysisContextEngine
    │   ├── detection/                         # DetectionEngine (orquesta detectores de domain/)
    │   ├── indicators/                        # IndicatorsEngine
    │   ├── scenario/                          # ScenarioEngine
    │   ├── decision/                          # DecisionEngine (único productor, D-016)
    │   └── multitimeframe/                    # MultiTimeframeEngine
    ├── interfaces/
    │   ├── api/                               # rutas, DTOs, errores, paginación, versionado
    │   ├── chat/                              # Chat AMI (sólo lectura de contexto/decisiones)
    │   └── system/                            # estado, salud, versión
    ├── persistence/
    │   ├── repositories/                      # implementan ports/outbound
    │   ├── migrations/
    │   └── cache/
    ├── infrastructure/
    │   ├── config/                            # configuración tipada
    │   ├── secrets/                           # gestión de secretos (sólo por nombre/inyección)
    │   ├── logging/                           # logging estructurado
    │   ├── clock/                             # reloj inyectable (anti-lookahead)
    │   └── wiring/                            # composición/DI, único arranque
    ├── frontend/                              # SPA; consumidora de DTOs (D-009 la afecta)
    ├── tests/                                 # unit / contract / architecture / integration / reference
    ├── datasets/                              # históricos reales + sintéticos (is_simulated=True)
    └── docs/                                  # documentación técnica propia de AMI NEXT (futura)
```

Cada carpeta con código implementa **exclusivamente** su responsabilidad; si una regla de negocio
aparece fuera de `domain/`, es una violación (D-012) detectada por los `architecture tests`.

## 4. Diagrama de componentes (Mermaid)

```mermaid
flowchart LR
  subgraph Engines["Engines (orquestación + políticas)"]
    MDE["MarketDataEngine"]
    SE["SnapshotEngine<br/>+ SnapshotFactory"]
    ACE["AnalysisContextEngine"]
    DE["DetectionEngine"]
    IE["IndicatorsEngine"]
    SCE["ScenarioEngine"]
    DCE["DecisionEngine"]
    MTE["MultiTimeframeEngine"]
  end
  subgraph Domain["Domain (lógica pura)"]
    DET["16 detectores<br/>DET-01..DET-16"]
    IND["Fórmulas de indicadores"]
    EV["Evidence + EvidencePolicy"]
    SCN["Reglas de escenario"]
    DEC["Reglas de decisión"]
  end
  subgraph Ports["Ports outbound"]
    P1["MarketDataProvider"]
    P2["SnapshotRepository"]
    P3["ContextRepository"]
    P4["EvidenceRepository"]
    P5["ScenarioRepository"]
    P6["DecisionRepository"]
    P7["AuditLog · Cache · Clock"]
    P8["AiProvider · ConfigProvider"]
  end
  subgraph Adapters["Adapters outbound"]
    PR["Proveedores de mercado<br/>(binance_spot, massive, ...)<br/>selección SIN fallback"]
    AI["Adaptadores IA<br/>(gemini/anthropic/...)"]
  end
  subgraph Persist["Persistence"]
    DB["SQLite (D-023)"]
    CA["Cache (TTL)"]
  end

  MDE --> P1
  MDE --> SE
  SE --> ACE
  ACE --> DE
  DE --> DET
  ACE --> IE
  IE --> IND
  ACE --> EV
  ACE --> SCE
  SCE --> SCN
  SCE --> DCE
  DCE --> DEC
  MTE --> ACE
  P1 -. impl .-> PR
  P2 -. impl .-> DB
  P3 -. impl .-> DB
  P4 -. impl .-> DB
  P5 -. impl .-> DB
  P6 -. impl .-> DB
  P7 -. impl .-> DB
  P7 -. impl .-> CA
  P8 -. impl .-> AI
  style DET fill:#e8f5e9
  style DOM fill:#e8f5e9
```

## 5. Interacción entre motores

Los motores **no se importan entre sí** (regla 2.2.3); se comunican por contratos de dominio:

| Productor | Contrato producido | Consumidores |
|---|---|---|
| `MarketDataEngine` | series OHLCV normalizadas + `QualityReport` (C-04) + `Provenance` (C-05) | `SnapshotEngine` |
| `SnapshotEngine` (con `SnapshotFactory`) | `MarketSnapshot` (C-02) / `MarketPreview` (C-03) | `AnalysisContextEngine`, `MultiTimeframeEngine` |
| `AnalysisContextEngine` | `AnalysisContext` (C-09) | `DetectionEngine`, `IndicatorsEngine`, `ScenarioEngine`, `DecisionEngine`, `MultiTimeframeEngine` |
| `DetectionEngine` | `DetectorOutput` (C-15) → `Evidence` (C-07) vía `EvidenceGate` | `AnalysisContextEngine` (enriquece), `ScenarioEngine` |
| `IndicatorsEngine` | valores auxiliares (EMA, RSI, MACD, ATR, volumen) | `AnalysisContext` (como indicadores), detectores que lo requieran (ATR para amplitud) |
| `ScenarioEngine` | `MarketScenario` (C-10) | `DecisionEngine`, interfaces |
| `DecisionEngine` | `Decision` (C-11) — **único productor** (D-016) | interfaces, chat, IA |
| `MultiTimeframeEngine` | `MultiTimeframeContext` (C-12) | interfaces, chat, IA |

Regla: un motor puede **consumir** contratos y **producir** contratos; nunca importa el módulo del otro motor.

## 6. Despliegue lógico (Mermaid)

```mermaid
flowchart TB
  subgraph Proc1["Proceso 1 — API (FastAPI-like)"]
    API["interfaces/api + chat + system"]
    GW["Validación · DTOs · Auth · Rate limit"]
  end
  subgraph Proc2["Proceso 2 — Trabajador de análisis"]
    W["Engines: MarketData, Snapshot, Context, Detection, Indicators, Scenario, Decision, MTF"]
  end
  subgraph Store["Almacenamiento"]
    SQL["SQLite (D-023)<br/>snapshots · contextos · evidencias · decisiones · auditoría"]
    CACHE["Cache temporal (TTL)"]
  end
  subgraph UI["Frontend"]
    SPA["SPA (consumidora de DTOs)"]
  end
  EXT["Proveedores de mercado (outbound)"]
  AI["Proveedores de IA (outbound)"]

  SPA --> API
  API --> W
  W --> SQL
  W --> CACHE
  W --> EXT
  W --> AI
  API --> SQL
  style Proc1 fill:#e3f2fd
  style Proc2 fill:#f3e5f5
  style Store fill:#fff8e1
```

Decisiones reflejadas:
- Monolito modular local: **sin microservicios ni colas** (D-021) — el proceso 2 puede estar en el
  mismo proceso que la API en desarrollo; se separa lógicamente.
- Sin ejecución de operaciones financieras (D-022): la capa de decisión produce un **candidato de
  operación** informativo; ninguna interfaz emite órdenes.
- Stack tecnológico concreto (lenguaje, framework, frontend): **[PROPUESTA]** (DP-07), no
  aprobado. Se propone como punto de partida: Python 3.11+ para el backend (consistencia con AMI v1
  y sus 187 tests verificados), framework HTTP con validación por esquema, SQLite (D-023), frontend
  SPA que consume DTOs. Requiere aprobación de la propietaria del proyecto.

## 7. Justificación de la no-complejidad distribuida

| Complejidad descartada | Motivo (D-021) | Cuándo reevaluar |
|---|---|---|
| Microservicios | Un solo dominio con un solo equipo; latencia y trazabilidad empeorarían; sin SLA que lo exija. | Sólo si se demuestra un cuello de botella medible y aprobado. |
| Colas de mensajes (Kafka/RabbitMQ) | El sistema es síncrono y determinista (P-06); la reproducibilidad histórica se rompería con procesamiento asíncrono no controlado. | Si aparece una necesidad real de análisis asíncrono de larga duración, con diseño aprobado. |
| Bus de eventos interno | Acopla por eventos lo que ya se acopla por contratos; oculta el flujo. | No previsto en F0–F11. |
| Base de datos remota / multi-tenant | Fuera de alcance (uso local, investigación y simulación). | Cambio de alcance aprobado. |

## 8. Criterios de aceptación de esta arquitectura

1. Existe un único árbol de carpetas canónico (`README.md` §6) referenciado por todos los
   documentos.
2. Las reglas de dependencia §2.2 son verificables por `architecture tests` automatizados.
3. `engines/` no contiene segundas implementaciones de BOS, CHOCH, FVG ni Liquidity Sweep (D-012).
4. `domain/` no importa de ningún otro nivel (P-08).
5. `interfaces/` no accede a `domain/` directamente (sólo DTOs y puertos inbound).
6. `frontend/` no recalcula reglas (§6.M).
7. El despliegue lógico no incluye microservicios ni colas sin justificación registrada (D-021).
8. El stack concreto figura como `[PROPUESTA]` y no como aprobado (DP-07).
9. El árbol es un plano documental: **no se ha creado ninguna carpeta de código**.
10. Todos los motores se comunican por contratos de dominio, no por importación directa.

## 9. Riesgos de arquitectura

| Riesgo | Mitigación |
|---|---|
| Duplicación accidental entre `engines/` y `domain/` | Architecture test de imports + code review con checklist P-02. |
| Sobrediseño hexagonal para un sistema local | D-021: sólo capas con responsabilidad real; reevaluación en F11. |
| Fuga de datos de mercado a la IA | Puertos outbound + EvidenceGate; la IA sólo recibe contexto gateado. |
| Mezcla accidental de temporalidades | Invariantes de dominio + tests de prefijo + prohibición en `domain/shared`. |
| Stack no aprobado bloquea F1 | DP-07 elevado en F0; la propuesta permite empezar F1 con Python. |

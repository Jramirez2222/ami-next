# AMI NEXT — Expediente Arquitectónico (índice y reglas del expediente)

**Proyecto:** AMI NEXT — Artificial Market Intelligence NEXT
**Ruta del expediente:** `C:\workspace\AQM-ERP\ai-market-intelligence\docs\ami-next\`
**Fecha:** 2026-11-27 · **Versión:** 0.1 · **Estado: BORRADOR — NO APROBADO PARA IMPLEMENTACIÓN**
**Naturaleza:** tarea de diseño documental. No se ha creado, modificado ni ejecutado código.

---

## 0. Registro de ausencias (obligatorio, §3 del prompt maestro)

Los documentos de referencia que el encargo manda estudiar **NO existen en el repositorio**.
Búsqueda realizada (patrones `Architecture Master`, `Addendum`, `F3.2`, `AMI NEXT`, `*addendum*`,
`*MASTER*`) sobre `C:\workspace\AQM-ERP` sin ninguna coincidencia.

| Documento de referencia pedido | Estado | Consecuencia en este expediente |
|---|---|---|
| AMI NEXT Architecture Master v1.0 | **AUSENTE** | No se reproduce ni se intuye su contenido. Las decisiones que se suponían ahí figuran como PENDIENTES. |
| Addendum de Corrección Arquitectónica v1.1 | **AUSENTE** | Igual que arriba. |
| AMI NEXT — Decisiones de Arquitectura y Alcance v1.0 | **AUSENTE** | El `20_DECISION_LOG.md` sólo recoge las decisiones explicitadas en el propio encargo o derivadas de él. |
| Informe de auditoría F3.2 de AMI actual | **AUSENTE** | Sustituido, como referencia del sistema actual, por `docs/` vigente de AMI v1 y por el catálogo AUDIT-AI3 en `backend/app/models/evidence.py` (leído en modo lectura). |
| Evaluación técnica del Addendum v1.1 contra el código real | **AUSENTE** | No se evalúa un addendum inexistente. |

**Dos ausencias derivadas de igual gravedad:**

1. **Los «siete contratos inicialmente aprobados» (§4.3 y §7) no pueden identificarse.** El encargo
   remite a documentos que no existen. Aquí se especifican los **14 contratos obligatorios del §7**
   (C-01…C-14); cuáles de ellos son los siete aprobados queda como **DECISIÓN PENDIENTE (DP-02)**.
2. **No está designada la persona responsable del dominio** que aprueba resultados esperados de
   detectores (§4.7). Sin esa designación **ningún detector puede declararse cerrado**.

Ningún documento de este expediente presenta como aprobado algo que no lo está.

---

## 1. Esquema de clasificación de afirmaciones

Toda afirmación relevante lleva una de estas etiquetas al final:

| Etiqueta | Significado |
|---|---|
| `[HECHO]` | Verificado en código o documentación de AMI v1, con ruta citada. |
| `[APROBADO]` | Decisión tomada explícitamente en el encargo (§4) o en la línea base de diseño. |
| `[PROPUESTA]` | Diseño propuesto por este expediente; requiere aprobación. |
| `[SUPUESTO]` | Supuesto de trabajo no verificado; puede ser falso. |
| `[PENDIENTE]` | Decisión que exige aprobación humana; bloqueante para avanzar de fase. |

La ausencia de etiqueta significa que el texto es explicación o contexto, no una decisión.

---

## 2. Reglas de escritura del expediente

1. Idioma: español. Prosa técnica, frases cortas, tablas para lo enumerable.
2. Referencias cruzadas por número y nombre de fichero: `ver 06_DATA_CONTRACTS.md`.
3. Diagramas Mermaid en los documentos indicados en la §12.
4. **Prohibido** incluir implementación: ni Python ejecutable, ni módulos, ni tests ejecutables.
   Se permiten **ejemplos JSON de contrato** y pseudoreglas en prosa o tablas.
5. Cada módulo declara: responsabilidad, entradas, salidas, dependencias, reglas, pruebas,
   criterios de aceptación y riesgos.
6. Ninguna fase se declara abierta ni cerrada por este expediente: todas quedan **PENDIENTES**.
7. `ami-next/` (árbol de carpetas) es un **plano documental**: no se crea ninguna carpeta de código.

---

## 3. Identificadores canónicos (los usan TODOS los documentos)

### 3.1 Contratos (§7: 14 obligatorios)

| ID | Contrato | ID | Contrato |
|---|---|---|---|
| C-01 | `Candle` | C-08 | `EvidencePolicy` |
| C-02 | `MarketSnapshot` | C-09 | `AnalysisContext` |
| C-03 | `MarketPreview` | C-10 | `MarketScenario` |
| C-04 | `QualityReport` | C-11 | `Decision` |
| C-05 | `Provenance` | C-12 | `MultiTimeframeContext` |
| C-06 | `DetectionInput` | C-13 | `AIAnalysisRequest` |
| C-07 | `Evidence` | C-14 | `AIAnalysisResponse` |

Contratos adicionales **[PROPUESTA]**, justificados por consumidor:

- **C-15 `DetectorOutput`** — consumidor: `EvidencePolicyRegistry` y `DetectionEngine` (el §7 exige
  que los adicionales se justifiquen por consumidor; sin él, los detectores no tendrían contrato de
  salida unificado).
- **C-16 `AnalysisRunManifest`** — consumidor: motor de reproducibilidad (§7 obliga a registrar por
  análisis las versiones exactas de contrato, motor, reglas y detectores).

Los **«siete contratos inicialmente aprobados»** no se identifican: documento base ausente → **DP-02**.

### 3.2 Detectores (§6.D, 16)

| ID | Detector | ID | Detector |
|---|---|---|---|
| DET-01 | Tendencia | DET-09 | Order Blocks |
| DET-02 | Swing High / Swing Low | DET-10 | Imbalances |
| DET-03 | BOS | DET-11 | Impulsos |
| DET-04 | CHOCH | DET-12 | Retrocesos |
| DET-05 | Liquidity Sweep | DET-13 | Breakouts |
| DET-06 | Equal Highs | DET-14 | Falsas rupturas |
| DET-07 | Equal Lows | DET-15 | Soportes y resistencias |
| DET-08 | FVG | DET-16 | Zonas de interés |

### 3.3 Evidencias: estados y permisos (§4.4) `[APROBADO]`

- Estados: `CONFIRMED`, `PROVISIONAL`, `EXPERIMENTAL`, `BLOCKED`.
- Permisos: `DRAW`, `CHAT`, `ANALYSIS`, `DECISION`.
- Componentes obligatorios: `EvidencePolicyRegistry` (central) y `EvidenceGate` (obligatorio).
- Restricciones heredadas que se conservan `[APROBADO]`:
  - **Structure V2 → `BLOCKED`.**
  - **Structure V1 → contexto exclusivamente** (niveles no valen como evidencia).
  - **FVG → sin uso autorizado hasta nueva aprobación.**
  - Además, heredados del catálogo AUDIT-AI3 verificado en código `[HECHO]`:
    `liquidity` → sólo dibujo (`draw=True`, chat/análisis NO); `supply_demand` → uso NINGUNO;
    `ema_gap` → diagnóstico (chat/análisis SÍ, dibujo NO); ningún detector está `validated`.

### 3.4 Fases (§10)

`F0` cierre documental · `F1` núcleo de dominio · `F2` datos de mercado · `F3` estructura ·
`F4` liquidez y evidencias · `F5` indicadores y contexto · `F6` escenarios y decisión ·
`F7` multitemporal · `F8` API/interfaces/gráficos · `F9` IA y Chat · `F10` persistencia/auditoría ·
`F11` validación integral. Cada una con puerta de aprobación; **ninguna está autorizada**.

### 3.5 Decisiones y pendientes

- `D-nnn`: decisión registrada (detalle en `20_DECISION_LOG.md`).
- `DP-nn`: decisión **pendiente de aprobación humana** (detalle en `20_DECISION_LOG.md` y `19_RISK_REGISTER.md`).

---

## 4. Decisiones base ya tomadas (resumen; detalle en `20_DECISION_LOG.md`)

| ID | Decisión |
|---|---|
| D-001 | AMI NEXT es **greenfield, aislado y coexistente** con AMI v1; no sustituye, migra ni modifica nada de AMI v1. |
| D-002 | Expediente en `docs/ami-next/`. |
| D-003 | Los contratos son **nuevos e internos** de AMI NEXT; los heredados quedan **congelados**, sin migración en bloque. |
| D-004 | Se aprovecha el catálogo AUDIT-AI3 y se **diseña su migración** al nuevo esquema (no se ejecuta). |
| D-005 / D-006 / D-007 | Estados y permisos de evidencia; `EvidencePolicyRegistry` + `EvidenceGate` obligatorio. |
| D-008 | Restricciones heredadas (Structure V2 bloqueado, V1 contexto, FVG sin uso). |
| D-009 | Eliminar reglas duplicadas del frontend: **fuera de Fase 0**, deuda técnica prioritaria. |
| D-010 | Fixtures `is_simulated=True` permitidos para pruebas internas; **insuficientes** para cerrar un detector. |
| D-011 | Aprobador funcional: persona responsable del dominio, **pendiente de designación**. |
| D-012 | `domain/` es la única fuente de lógica pura; `engines/` orquesta y aplica políticas sin duplicar. |
| D-013 | Detectores de AMI v1 a evaluar uno a uno: `REUSE / REWRITE / ISOLATE / REJECT`; **prohibido** trasladar código en esta etapa. |
| D-014 | `MarketSnapshot` y `MarketPreview` separados; snapshot inmutable profundo; `SnapshotFactory` única. |
| D-015 | `AnalysisContext` único, versionado y compartido; sin reconstrucciones independientes. |
| D-016 | Un **único** productor oficial de `Decision`. |
| D-017 | IA subordinada al motor determinista; nunca crea evidencias ni decisiones. |
| D-018 | Cada temporalidad con su propio snapshot y contexto; el compositor sólo combina contextos ya analizados. |
| D-019 | Protección anti-lookahead obligatoria (`DetectionInput` + tests de prefijo). |
| D-020 | `VersionRegistry` central, esquema SemVer, versionado por análisis. |
| D-021 | Sin microservicios ni colas sin justificación concreta: monolito modular local. |
| D-022 | Sin operaciones financieras reales; `trading_implemented=False` heredado de AMI. |
| D-023 | Almacenamiento: SQLite (línea base aprobada), evaluando licencia para cualquier otro. |
| D-024 | Árbol de código de AMI NEXT en `ami-next/`, aislado de `backend/` de AMI v1 **[PROPUESTA]**. |

---

## 5. Conflictos detectados entre el encargo y la línea base aprobada `[PENDIENTE]`

Estos conflictos **no se resuelven en este expediente**: se elevan a la propietaria del proyecto.

| ID | Conflicto |
|---|---|
| DP-01 | La línea base aprobada (§6 de AGENTS.md) fija **datos gratuitos y diarios; sin intradía**. El §6.I del encargo exige temporalidades **15m / 1h / 4h**. Ampliar la línea base requiere aprobación expresa. |
| DP-02 | Identidad de los **siete contratos** inicialmente aprobados (documento base ausente). |
| DP-03 | Designación de la **persona responsable del dominio** que aprueba resultados esperados (§4.7). |
| DP-04 | **Ámbito de activos** de AMI NEXT: la línea base dice acciones/ETF de EE. UU. sin mercado peruano; AMI v1 opera 17 cripto + acciones. AMI NEXT no lo declara en el encargo. |
| DP-05 | Fuente de datos para 15m/1h/4h con licencia **gratuita** compatible con DP-01. |
| DP-06 | Reglas exactas de los 16 detectores: el encargo prohíbe inventarlas; cada una queda `REGLA PENDIENTE DE APROBACIÓN` en `08_TECHNICAL_DETECTORS.md`. |
| DP-07 | Stack tecnológico concreto de AMI NEXT (lenguaje, framework HTTP, frontend) — no está fijado por el encargo; se propone en `03_SYSTEM_ARCHITECTURE.md` como **[PROPUESTA]**. |

---

## 6. Árbol canónico de carpetas (plano documental; NO se crea nada)

```
ai-market-intelligence/                  # proyecto autorizado (raíz)
├── backend/                             # AMI v1 — CONGELADO, sólo lectura
├── docs/
│   └── ami-next/                        # ESTE EXPEDIENTE (única escritura autorizada)
└── ami-next/                            # futuro código de AMI NEXT [PROPUESTA D-024]
    ├── domain/                          # ÚNICA lógica pura de negocio (D-012)
    │   ├── market/                      # Candle (C-01), Value Objects, símbolos, intervalos
    │   ├── structure/                   # DET-01…DET-04, DET-13, DET-14 (reglas puras)
    │   ├── liquidity/                   # DET-05…DET-08, DET-10, DET-16
    │   ├── levels/                      # DET-06, DET-07, DET-15
    │   ├── motion/                      # DET-11, DET-12 (impulsos/retrocesos)
    │   ├── indicators/                  # fórmulas puras EMA/RSI/MACD/ATR/volumen
    │   ├── evidence/                    # Evidence, EvidencePolicy, evaluación pura
    │   ├── scenario/                    # reglas de escenario
    │   ├── decision/                    # reglas de decisión analítica
    │   └── shared/                      # tipos comunes, errores de dominio, tiempo de mercado
    ├── application/                     # casos de uso; coordina vía puertos
    │   ├── usecases/
    │   ├── gates/                       # EvidenceGate (obligatorio, D-007)
    │   └── dto/                         # DTOs de salida hacia interfaces
    ├── ports/
    │   ├── inbound/                     # casos de uso expuestos (interfaces → aplicación)
    │   └── outbound/                    # servicios que el dominio necesita (definidos aquí)
    ├── adapters/
    │   ├── inbound/                     # HTTP/WS/CLI → ports/inbound
    │   └── outbound/                    # proveedores de mercado, IA → ports/outbound
    ├── engines/                         # orquestación + aplicación de políticas (D-012)
    │   ├── market_data/                 # MarketDataEngine
    │   ├── snapshot/                    # SnapshotFactory/SnapshotEngine
    │   ├── context/                     # AnalysisContextEngine
    │   ├── detection/                   # DetectionEngine (orquesta detectores de domain/)
    │   ├── indicators/                  # IndicatorsEngine
    │   ├── scenario/                    # ScenarioEngine
    │   ├── decision/                    # DecisionEngine (único productor, D-016)
    │   └── multitimeframe/              # MultiTimeframeEngine
    ├── interfaces/
    │   ├── api/                         # rutas, DTOs, errores, paginación, versionado
    │   ├── chat/                        # Chat AMI (sólo lectura de contexto/decisiones)
    │   └── system/                      # estado, salud, versión
    ├── persistence/                     # adaptadores de almacenamiento (implementan ports/outbound)
    │   ├── repositories/
    │   ├── migrations/
    │   └── cache/
    ├── infrastructure/                  # config, secretos, logging, reloj, composición/DI
    ├── frontend/                        # SPA; consumidora de DTOs (D-009 la afecta)
    ├── tests/                           # unit / contract / architecture / integration / reference
    ├── datasets/                        # históricos reales + sintéticos (is_simulated=True)
    └── docs/                            # documentación técnica propia de AMI NEXT (futura)
```

**Regla de dependencias (detallada en `02_ARCHITECTURE_PRINCIPLES.md` y `03_SYSTEM_ARCHITECTURE.md`):**

- `domain/` no importa de ningún otro nivel (ni de `engines/`, ni de `persistence/`, ni de IA, ni de API).
- `ports/` sólo conoce tipos de `domain/`.
- `application/` conoce `domain/` y `ports/`.
- `engines/` conoce `domain/`, `application/` y `ports/`; **nunca** `adapters/`, `interfaces/`, `persistence/`.
- `adapters/`, `persistence/` implementan `ports/`; `infrastructure/` los compone.
- `interfaces/` sólo consume casos de uso (`ports/inbound`) y DTOs; jamás lógica de dominio.
- `frontend/` sólo consume DTOs; no recalcula reglas (§6.M).

---

## 7. Índice del expediente

| # | Documento | Contenido principal |
|---|---|---|
| 00 | `00_EXECUTIVE_OVERVIEW.md` | Resumen ejecutivo, ausencias, estado de revisión. |
| 01 | `01_VISION_AND_SCOPE.md` | Visión, alcance, no-alcance, principios rectores del producto. |
| 02 | `02_ARCHITECTURE_PRINCIPLES.md` | Principios, reglas de dependencia, decisiones obligatorias. |
| 03 | `03_SYSTEM_ARCHITECTURE.md` | Arquitectura hexagonal, diagramas, flujo de datos, despliegue lógico. |
| 04 | `04_COMPONENT_CATALOG.md` | Catálogo de componentes con responsabilidad/entradas/salidas/pruebas. |
| 05 | `05_DOMAIN_MODEL.md` | Modelo de dominio, agregados, value objects, invariantes. |
| 06 | `06_DATA_CONTRACTS.md` | Los 14 contratos (+2 propuestos), esquemas, ejemplos JSON, versionado. |
| 07 | `07_MARKET_DATA_AND_SNAPSHOTS.md` | Market Data Engine, calidad, Snapshot vs Preview, SnapshotFactory. |
| 08 | `08_TECHNICAL_DETECTORS.md` | Los 16 detectores: reglas, permisos, repainting, lookahead, pruebas. |
| 09 | `09_EVIDENCE_GOVERNANCE.md` | EvidencePolicyRegistry, EvidenceGate, estados, permisos, auditoría. |
| 10 | `10_ANALYSIS_AND_DECISION_ENGINE.md` | Contexto, escenarios, único productor de Decision. |
| 11 | `11_MULTI_TIMEFRAME_DESIGN.md` | Composición multitemporal, jerarquía, conflictos. |
| 12 | `12_AI_AND_CHAT_DESIGN.md` | Capa IA subordinada y Chat AMI. |
| 13 | `13_API_AND_FRONTEND.md` | Endpoints nuevos, DTOs, errores, frontend. |
| 14 | `14_PERSISTENCE_AND_AUDIT.md` | Persistencia, auditoría, historial, verdad única. |
| 15 | `15_SECURITY_AND_OPERATIONS.md` | Secretos, auth, límites, logs, salud, backups, observabilidad. |
| 16 | `16_TESTING_AND_REFERENCE_DATASETS.md` | Estrategia de pruebas y 12 casos de referencia. |
| 17 | `17_IMPLEMENTATION_ROADMAP.md` | Fases F0–F11 con puertas de aprobación. |
| 18 | `18_ACCEPTANCE_CRITERIA.md` | Criterios de aceptación globales y por fase. |
| 19 | `19_RISK_REGISTER.md` | Registro de riesgos con mitigación y dueño. |
| 20 | `20_DECISION_LOG.md` | Registro de decisiones (D-nnn) y pendientes (DP-nn). |
| 21 | `21_GLOSSARY.md` | Glosario. |
| 22 | `22_TRACEABILITY_MATRIX.md` | DECISIÓN → COMPONENTE → CONTRATO → FLUJO → PRUEBA → CRITERIO. |

---

## 8. Estado de revisión arquitectónica

**BORRADOR.** Este expediente no constituye aprobación para implementar. La clasificación final
(BORRADOR / LISTO PARA REVISIÓN / APROBADO PARA IMPLEMENTACIÓN) se emite en
`00_EXECUTIVE_OVERVIEW.md` y exige revisión formal y autorización expresa de la propietaria del
proyecto.

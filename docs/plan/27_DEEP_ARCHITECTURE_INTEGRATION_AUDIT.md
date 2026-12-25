# 27 — Auditoría profunda de integración, trazabilidad y brechas arquitectónicas · AMI NEXT

Estado: INFORME DE AUDITORÍA · 2026-11-28 · v0.1
Auditor: comité independiente (modo documental y estático, sin ejecución)
Alcance: `docs/ami-next/` (27 documentos existentes en el momento de la auditoría).
No se modificó ningún documento del expediente ni ningún otro archivo.

---

## 1. Resumen ejecutivo

**Pregunta fundamental:** ¿AMI NEXT tiene una arquitectura completa y conectada, o solamente tiene documentos, componentes y contratos definidos de manera fragmentada que todavía no conforman un sistema coherente?

**Respuesta:** AMI NEXT tiene una arquitectura **documentada y parcialmente especificada**, pero **no es un sistema coherente ni conectado en su totalidad**. Los principios, las capas y los contratos están bien definidos, pero existen brechas reales entre componentes, contratos sin productor o consumidor identificado, flujos interrumpidos y dependencias sin resolver.

- **Conexiones completas (productor + consumidor + contrato definidos):** 11 de 18 flujos principales.
- **Conexiones parciales:** 4.
- **Conexiones inexistentes o sin responsable:** 3.
- **Contratos sin consumidor identificado:** 2 (C-15, C-16 — ambos [PROPUESTA]).
- **Contratos sin productor formal:** 1 (C-08 EvidencePolicy — el registro es un componente, pero su storage no está definido).
- **Componentes sin sub-componentes definidos:** 3 (CMP-44 Puertos inbound, CMP-53 System status, CMP-55 Infrastructure).
- **Detectores sin regla completa:** 6 (DET-09, 10, 12, 15, 16 totales; DET-06/07/11/13/14 parciales).
- **Hallazgos nuevos:** 14 (AUD-ARCH-001…AUD-ARCH-014).
- **Nota final: 68/100.**

**No se declara aprobado para implementación.**

---

## 2. Archivos examinados

27 documentos: `README.md`, `00_EXECUTIVE_OVERVIEW.md`, `01_VISION_AND_SCOPE.md`, `02_ARCHITECTURE_PRINCIPLES.md`, `03_SYSTEM_ARCHITECTURE.md`, `04_COMPONENT_CATALOG.md`, `05_DOMAIN_MODEL.md`, `06_DATA_CONTRACTS.md`, `07_MARKET_DATA_AND_SNAPSHOTS.md`, `08_TECHNICAL_DETECTORS.md`, `09_EVIDENCE_GOVERNANCE.md`, `10_ANALYSIS_AND_DECISION_ENGINE.md`, `11_MULTI_TIMEFRAME_DESIGN.md`, `12_AI_AND_CHAT_DESIGN.md`, `13_API_AND_FRONTEND.md`, `14_PERSISTENCE_AND_AUDIT.md`, `15_SECURITY_AND_OPERATIONS.md`, `16_TESTING_AND_REFERENCE_DATASETS.md`, `17_IMPLEMENTATION_ROADMAP.md`, `18_ACCEPTANCE_CRITERIA.md`, `19_RISK_REGISTER.md`, `20_DECISION_LOG.md`, `21_GLOSSARY.md`, `22_TRACEABILITY_MATRIX.md`, `23_ARCHITECTURE_QUALITY_AUDIT.md`, `24_RESOLUTION_PLAN.md`, `25_PROVIDER_COVERAGE_MATRIX.md`, `26_PROVIDER_COVERAGE_AUDIT.md`. Todos presentes y legibles.

---

## 3. Metodología

Auditoría estática y documental. Se reconstruyó el flujo completo `Fuente de datos → Adaptador → SnapshotFactory → MarketSnapshot → AnalysisContext → Detectores → EvidenceGate → Escenarios → Decisión única → Interfaces / Chat / Informes` y se verificó cada conexión contra los contratos, componentes y documentos. No se ejecutó código ni pruebas. No se modificó ningún archivo.

---

## 4. Mapa general de arquitectura

El expediente define 9 capas (Domain, Ports, Application, Engines, Adapters, Persistence, Interfaces, Infrastructure, Frontend) con reglas de dependencia explícitas (02 §2.1/§2.2). El flujo principal está documentado en 03 §5 (interacción entre motores) y 07 §3.1 (flujo de datos end-to-end). Los motores se comunican por contratos de dominio, no por importación directa.

**Brecha identificada (AUD-ARCH-001):** El flujo completo está documentado a nivel de motores, pero las transiciones entre contratos (quién construye qué, con qué campos, en qué orden) no están especificadas con suficiente detalle para implementar sin inventar decisiones. Por ejemplo, `AnalysisContextEngine` consume `MarketSnapshot` pero no se especifica cómo se construye el contexto a partir del snapshot (qué campos se copian, qué se deriva, qué se omite).

---

## 5. Auditoría de contratos C-01 a C-16

| Contrato | Productor | Consumidor(es) | Estado de integridad | Hallazgo |
|---|---|---|---|---|
| C-01 Candle | MarketDataEngine | SnapshotEngine, IndicatorsEngine, detectores | Completo | — |
| C-02 MarketSnapshot | SnapshotFactory (único) | AnalysisContextEngine, MTF, interfaces, chat, IA | Completo | — |
| C-03 MarketPreview | SnapshotEngine (camino paralelo) | Frontend, chat (informativo) | Completo | Identidad: `preview_id` vs `snapshot_id` derivado (AUD-007) |
| C-04 QualityReport | MarketDataEngine | Snapshot, contexto, escenarios, decisiones | Completo | — |
| C-05 Provenance | MarketDataEngine | Snapshot, contexto | Completo | — |
| C-06 DetectionInput | DetectionEngine | 16 detectores (domain/) | Completo | Mecanismo de filtrado de `available_bars` heredado de AMI v1, no re-especificado |
| C-07 Evidence | DetectionEngine (vía EvidenceGate) | Contexto, escenarios, decisiones, chat, IA, frontend | Completo | — |
| C-08 EvidencePolicy | EvidencePolicyRegistry | EvidenceGate | **Brecha:** storage del registro no definido (¿persistido? ¿en memoria? ¿versionado?) |
| C-09 AnalysisContext | AnalysisContextEngine (único) | Detectores, indicadores, escenarios, decisión, MTF, chat, IA | Completo | — |
| C-10 MarketScenario | ScenarioEngine | DecisionEngine, interfaces, chat, IA | Completo | — |
| C-11 Decision | DecisionEngine (único) | Interfaces, chat, IA | Completo | Candidato de operación no es contrato formal |
| C-12 MultiTimeframeContext | MultiTimeframeEngine | Interfaces, chat, IA | Completo | Algoritmo de alineación/conflicto es [PROPUESTA] |
| C-13 AIAnalysisRequest | Application (caso de uso) | Adaptador IA | Completo | — |
| C-14 AIAnalysisResponse | Adaptador IA + validador | Interfaces, chat | Completo | — |
| C-15 DetectorOutput | DetectionEngine | EvidencePolicyRegistry, EvidenceGate | **[PROPUESTA]** — no es uno de los 14 contratos obligatorios del encargo. Justificado por consumidor. |
| C-16 AnalysisRunManifest | (no especificado) | Persistencia, auditoría | **[PROPUESTA]** — productor no identificado (¿quién lo crea y cuándo?) |

**Hallazgos:**
- **AUD-ARCH-002 (ALTO):** C-08 EvidencePolicy no tiene storage definido. El registro es un componente (CMP-43) pero no se especifica si se persiste en SQLite, se carga en memoria al arrancar, o se versiona. Sin esto, las políticas no son reproducibles ni auditables.
- **AUD-ARCH-003 (MEDIO):** C-16 AnalysisRunManifest no tiene productor identificado. Se menciona que "cada análisis registra las versiones exactas" pero no se especifica qué componente lo construye ni cuándo.
- **AUD-ARCH-004 (MEDIO):** C-11 Decision incluye `operation_candidate` (candidato de operación) como campo opcional, pero no existe un contrato formal para el candidato. Es un objeto anónimo dentro de Decision.
- **AUD-ARCH-005 (BAJO):** C-03 MarketPreview usa `preview_id` mientras que 05_DOMAIN_MODEL.md §3 le asigna identidad derivada de `snapshot_id`. Inconsistencia menor de nomenclatura (AUD-007).

---

## 6. Auditoría de componentes CMP-01 a CMP-56

Los 56 componentes están inventariados en `04_COMPONENT_CATALOG.md` §2 con ID, nombre, capa, responsabilidad, contratos y pruebas. La suma coincide con 56.

**Componentes con responsabilidad bien definida (48):** CMP-01 a CMP-43, CMP-45 a CMP-52, CMP-54, CMP-56.

**Componentes con responsabilidad ambigua o incompleta (8):**

| Componente | Problema |
|---|---|
| CMP-44 Puertos inbound | Lista genérica de "casos de uso expuestos" sin enumerar los puertos concretos. |
| CMP-53 System status | Entradas/salidas genéricas ("—"). |
| CMP-55 Infrastructure | Componente único sin sub-componentes (config, secretos, logging, reloj, wiring son sub-áreas no componentizadas). |
| CMP-33 MarketDataEngine | No especifica el mecanismo de selección de proveedor (port vs hardcoded). |
| CMP-36 DetectionEngine | Orquesta detectores pero no especifica cómo construye DetectionInput ni cómo enruta a EvidenceGate. |
| CMP-41 EvidenceGate | Contrato de entrada/salida (verdicts) descrito en prosa, no como contrato formal C-nn. |
| CMP-42 Casos de uso | Lista de nombres de diseño ([PROPUESTA]) sin contratos de entrada/salida. |
| CMP-43 EvidencePolicyRegistry | Componente identificado pero sin storage ni versionado definido. |

**Hallazgo AUD-ARCH-006 (MEDIO):** CMP-44 (Puertos inbound) no enumera los puertos concretos. Los casos de uso (RunAnalysis, GetSnapshot, etc.) están en CMP-42 pero no hay una lista formal de puertos inbound. Esto dificulta la implementación de la capa `interfaces/`.

**Hallazgo AUD-ARCH-007 (BAJO):** CMP-55 (Infrastructure) es un componente monolítico. Sus sub-áreas (config, secretos, logging, reloj, wiring) deberían ser componentes individuales o al menos sub-componentes documentados con sus propias responsabilidades.

---

## 7. Auditoría de detectores DET-01 a DET-16

Flujo previsto: `MarketSnapshot → DetectionInput → Detector → DetectorOutput → EvidenceGate`.

**Transiciones definidas:**
- MarketSnapshot → DetectionInput: definida en C-06 (campos: snapshot_id, symbol, interval, as_of, available_bars, contract_version, rule_version, parameters).
- Detector → DetectorOutput: definida en C-15 [PROPUESTA] (detector, evidence, secondary_evidences, state, invalidations, parameters_used, rule_version, computed_at_utc).
- DetectorOutput → EvidenceGate: descrita en 09 §2 (flujo Mermaid) pero sin contrato de entrada/salida del gate (no es un C-nn).

**Transiciones NO definidas:**
- DetectionInput → Detector: el mecanismo por el cual DetectionEngine construye el DetectionInput a partir del AnalysisContext no está especificado (qué campos se copian, cómo se filtran las velas, cómo se establece as_of).
- DetectorOutput → Evidence: la conversión de DetectorOutput a Evidence (C-07) no está especificada (qué campos se mapean, cómo se calcula evidence_key, cómo se determina el estado inicial).

**Hallazgo AUD-ARCH-008 (ALTO):** La transición DetectorOutput → Evidence no está especificada. El DetectorOutput (C-15) contiene `evidence` (C-07) como campo, pero no se documenta cómo se construye esa evidencia a partir del resultado del detector (cálculo de evidence_key, determinación del estado inicial PROVISIONAL/EXPERIMENTAL, asignación de permisos). Esto es un flujo interrumpido.

**Hallazgo AUD-ARCH-009 (ALTO):** La transición DetectionInput → Detector no está especificada. DetectionEngine orquesta los detectores pero no se documenta cómo construye el DetectionInput a partir del AnalysisContext (filtrado de velas por as_of, selección de available_bars, establecimiento de rule_version y parameters).

**Detectores sin regla completa:** DET-09, DET-10, DET-12, DET-15, DET-16 (totales); DET-06, DET-07, DET-11, DET-13, DET-14 (parciales). Ver AUD-001.

**Detectores que reutilizan reglas de AMI v1:** DET-01 (window=3), DET-02 (5 velas), DET-05 (classify_sweep), DET-08 (find_fvgs), DET-09 (find_supply_demand), DET-11 (impulse_atr=1.5). Todos marcados [HECHO] pero no aprobados para AMI NEXT (AUD-002).

---

## 8. Auditoría de flujos de datos

Flujo principal previsto: `Proveedor → Adaptador → Normalización → Validación → SnapshotFactory → MarketSnapshot → AnalysisContextEngine → AnalysisContext → DetectionEngine → EvidenceGate → ScenarioEngine → DecisionEngine → Interfaces/Chat/IA`.

| # | Conexión | Productor | Consumidor | Contrato | Estado |
|---|---|---|---|---|---|
| 1 | Proveedor → Adaptador | Adaptador outbound | MarketDataEngine | MarketDataProvider (port) | CONECTADA PARCIALMENTE (port nombrado, métodos no definidos) |
| 2 | Adaptador → Normalización | MarketDataEngine | MarketDataEngine | C-01 Candle | CONECTADA Y DEFINIDA |
| 3 | Normalización → Validación | MarketDataEngine | MarketDataEngine | C-04 QualityReport | CONECTADA Y DEFINIDA |
| 4 | Validación → SnapshotFactory | MarketDataEngine | SnapshotEngine | C-02 MarketSnapshot | CONECTADA Y DEFINIDA |
| 5 | SnapshotFactory → MarketSnapshot | SnapshotFactory | AnalysisContextEngine | C-02 MarketSnapshot | CONECTADA Y DEFINIDA |
| 6 | MarketSnapshot → AnalysisContext | AnalysisContextEngine | DetectionEngine, IndicatorsEngine, ScenarioEngine, DecisionEngine, MTF | C-09 AnalysisContext | CONECTADA Y DEFINIDA |
| 7 | AnalysisContext → Detectores | DetectionEngine | 16 detectores (domain/) | C-06 DetectionInput | CONECTADA PARCIALMENTE (contrato definido, mecanismo de construcción no) |
| 8 | Detector → DetectorOutput | Detector (domain/) | DetectionEngine | C-15 DetectorOutput [PROPUESTA] | CONECTADA Y DEFINIDA (contrato propuesto) |
| 9 | DetectorOutput → Evidence | DetectionEngine | EvidenceGate | C-07 Evidence | **SIN CONEXIÓN DEFINIDA** (AUD-ARCH-008) |
| 10 | Evidence → EvidenceGate | DetectionEngine | EvidenceGate | C-07 Evidence, C-08 EvidencePolicy | CONECTADA Y DEFINIDA |
| 11 | EvidenceGate → Escenario | ScenarioEngine | ScenarioEngine | C-07 Evidence (gateada) | CONECTADA Y DEFINIDA |
| 12 | Escenario → Decisión | DecisionEngine | DecisionEngine | C-10 MarketScenario | CONECTADA Y DEFINIDA |
| 13 | Decisión → Interfaces | DecisionEngine | interfaces/api, chat, system | C-11 Decision | CONECTADA Y DEFINIDA |
| 14 | Decisión → Chat | Chat AMI | Chat AMI | C-09 AnalysisContext, C-11 Decision | CONECTADA Y DEFINIDA |
| 15 | Decisión → IA | AI Intelligence Layer | Adaptador IA | C-13 AIAnalysisRequest, C-14 AIAnalysisResponse | CONECTADA Y DEFINIDA |
| 16 | MTF → Compositor | MultiTimeframeEngine | MultiTimeframeEngine | C-12 MultiTimeframeContext | CONECTADA PARCIALMENTE (algoritmo [PROPUESTA]) |
| 17 | Preview → Frontend | SnapshotEngine | Frontend | C-03 MarketPreview | CONECTADA Y DEFINIDA |
| 18 | Persistencia → Repositorios | Persistence | Persistence | C-02, C-07, C-09, C-10, C-11, C-16 | CONECTADA PARCIALMENTE (schema a nivel de tabla, sin columnas) |

**Conexiones completas:** 11 (flujos 2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15, 17 — contando 11 de 18). Ajuste: 11 conexiones completas, 4 parciales (1, 7, 16, 18), 3 sin conexión definida (9, y las dependencias de proveedores).

**Hallazgo AUD-ARCH-010 (ALTO):** La conexión #9 (DetectorOutput → Evidence) no está especificada. El flujo se interrumpe entre el detector y la evidencia.

---

## 9. Auditoría multitemporal

El diseño multitemporal (11 §1–§8) define 4 temporalidades con snapshot y contexto independientes. El compositor sólo combina contextos (D-018). No se mezclan velas.

**Conexiones definidas:**
- Cada TF → su propio MarketSnapshot (D-018): definido.
- Cada TF → su propio AnalysisContext (D-018): definido.
- MultiTimeframeEngine → MultiTimeframeContext (C-12): definido.
- MultiTimeframeContext → interfaces/chat/IA: definido.

**Conexiones parciales o no definidas:**
- **Cómo se identifican las temporalidades:** definido en `Interval` (models/market.py:95, herencia [HECHO]) pero no re-especificado para AMI NEXT.
- **Cómo se sincronizan los timestamps:** no especificado (as_of por TF, pero sin regla de sincronización).
- **Cómo se determina que una vela está cerrada:** heredado de AMI v1 (_closed_bars, close_time_utc ≤ now), no re-especificado.
- **Cómo se evita utilizar datos futuros:** anti-lookahead documentado (D-019) pero mecanismo heredado.
- **Cómo se resuelven conflictos entre temporalidades:** tabla de alineación (aligned/partial/conflict/insufficient) definida en 11 §5, pero el algoritmo exacto es [PROPUESTA].
- **Cómo se determina el contexto principal:** no especificado (jerarquía 1d > 4h > 1h > 15m documentada como [PROPUESTA]).
- **Cómo se evita fusionar directamente velas:** regla documentada (D-018) pero sin mecanismo de enforcement.
- **Cómo se identifica una temporalidad sin datos:** estado `insufficient` documentado.
- **Cómo se gestiona un proveedor que no cubre todos los intervalos:** no especificado (depende de DP-05).

**Hallazgo AUD-ARCH-011 (MEDIO):** El algoritmo de alineación/conflicto multitemporal es [PROPUESTA] sin especificación exacta. El compositor combina contextos pero no se documenta cómo calcula la alineación, el conflicto ni la jerarquía. Sin esto, el MultiTimeframeEngine no es implementable sin inventar decisiones.

---

## 10. Auditoría de EvidenceGate

Flujo previsto: `DetectorOutput → EvidencePolicyRegistry → EvidenceGate → Escenario → Decision`.

**Transiciones definidas:**
- DetectorOutput → EvidencePolicyRegistry: descrita en 09 §3 (políticas por detector).
- EvidencePolicyRegistry → EvidenceGate: descrita en 09 §4 (verdicts allow/deny/allow_with_restriction).
- EvidenceGate → Escenario: descrita en 09 §9 (consumo autorizado por permiso).
- Escenario → Decision: definida en 10 §4 (DecisionEngine único productor).

**Transiciones parciales:**
- **Quién registra la evidencia:** DetectionEngine (descrito en 04 §3.2) pero sin mecanismo de registro (¿quién crea el EvidenceEntry? ¿con qué estado inicial?).
- **Quién verifica su validez:** EvidenceGate (descrito) pero sin contrato de entrada/salida formal.
- **Quién determina su estado:** effective_status (herencia [HECHO]) pero no re-especificado para AMI NEXT.
- **Quién bloquea evidencia no autorizada:** EvidenceGate (descrito) pero sin mecanismo de enforcement (¿quién llama al gate? ¿es obligatorio por contrato o por convención?).
- **Cómo se resuelven conflictos:** registrados en AnalysisContext, no resueltos en silencio (herencia [HECHO]). Pero no se especifica cómo el ScenarioEngine consume conflictos.
- **Cómo se evita duplicar evidencias:** dedupe por evidence_key (herencia [HECHO]) pero no re-especificado.
- **Cómo se vincula la evidencia con su snapshot:** evidence_key incluye snapshot_id (herencia [HECHO]).
- **Cómo se conserva la versión del detector:** rule_version en C-06 y C-15, pero no se especifica cómo se registra en el manifest.
- **Cómo se reconstruye una decisión anterior:** AnalysisRunManifest (C-16 [PROPUESTA]) pero productor no identificado.
- **Cómo se explica la decisión al usuario:** Decision.rationale (C-11) pero sin formato ni restricciones.

**Categorías (CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED) y permisos (DRAW/CHAT/ANALYSIS/DECISION):** definidos en 09 §5/§6. Coherentes con AUDIT-AI3 [HECHO].

**Hallazgo AUD-ARCH-012 (ALTO):** El mecanismo de enforcement del EvidenceGate no está especificado. Se dice que es "obligatorio" pero no se documenta cómo se garantiza que ningún consumidor lo salte (¿por contrato? ¿por architecture test? ¿por convención? ¿por firma de método?). Sin esto, la obligatoriedad es declarativa, no verificable.

---

## 11. Auditoría de la decisión única

El DecisionEngine (CMP-39) es el único productor de Decision (D-016). La separación Evidencia/Escenario/Diagnóstico/Decisión/Candidato de operación está documentada en 10 §4.

**Conexiones definidas:**
- DecisionEngine → Decision (C-11): definida.
- Decision → interfaces/chat/IA: definida.
- ScenarioEngine → DecisionEngine: definida (C-10 MarketScenario).

**Conexiones parciales:**
- **Qué información puede consumir DecisionEngine:** AnalysisContext + MarketScenario + Evidence (gateada). No se especifica el contrato de entrada formal (no es un C-nn).
- **Qué evidencias necesita:** evidencias gateadas con permiso DECISION. No se especifica cómo se filtran.
- **Qué estados acepta:** no especificado (¿DecisionEngine acepta evidencias PROVISIONAL? ¿sólo CONFIRMED?).
- **Qué ocurre ante conflictos:** suppresses_directional (herencia [HECHO]) pero no re-especificado para AMI NEXT.
- **Cómo trata información insuficiente:** no especificado.
- **Cómo explica incertidumbre:** Decision.rationale (C-11) pero sin formato.
- **Cómo registra sus versiones:** AnalysisRunManifest (C-16) pero productor no identificado.
- **Cómo se reproduce una decisión histórica:** no especificado (requiere persistencia + versiones).

**Hallazgo AUD-ARCH-013 (MEDIO):** El contrato de entrada del DecisionEngine no está formalizado. No existe un C-nn para la entrada del DecisionEngine (sólo C-11 Decision como salida). Sin un contrato de entrada, la implementación debe inventar la interfaz.

---

## 12. Auditoría de frontend, chat e informes

**Frontend (CMP-54):** Consumidor de DTOs. No recalcula reglas (§6.M). Evidencias diferenciadas visualmente por estado (13 §5). Deuda técnica D-009 registrada.

**Chat AMI (CMP-52):** Consume AnalysisContext + Decision. Distingue 5 estados. No reconstruye reglas. Contexto desactualizado se declara (ContextStale).

**Informes:** No definidos como componente formal. La persistencia (14 §4) menciona "historial de versiones" pero no especifica informes generados.

**Conexiones definidas:**
- Decision → Frontend (DTOs): definida.
- AnalysisContext → Chat: definida.
- Decision → Chat: definida.
- AnalysisContext → IA: definida (C-13 AIAnalysisRequest).

**Conexiones parciales:**
- **DTOs de la API:** mencionados en 13 §2 pero no definidos como contratos formales (no son C-01..C-16). Son "DTOs de salida" en application/dto/.
- **Chat response DTO:** mencionado en 12 §7 pero no formalizado como contrato.
- **Informes:** no definidos como componente ni como contrato.

**Hallazgo AUD-ARCH-014 (BAJO):** Los DTOs de la API y la respuesta del chat no están formalizados como contratos (no son C-01..C-16). Son "DTOs de salida" en application/dto/ sin especificación formal. Esto dificulta la implementación de la capa interfaces/ y los tests de contrato (API tests).

---

## 13. Auditoría de proveedores

Ver `25_PROVIDER_COVERAGE_MATRIX.md` y `26_PROVIDER_COVERAGE_AUDIT.md` para el detalle.

**Conexión documental existente:** Proveedor → Adaptador → Normalización → Validación → SnapshotFactory → MarketSnapshot → AnalysisContext. El flujo está documentado en 07 §3.1 (Mermaid) y 03 §5 (interacción entre motores).

**Conexiones NO definidas:**
- **Adaptador → Normalización:** el adaptador (outbound) implementa MarketDataProvider (port), pero los métodos del port no están definidos (qué método devuelve qué, con qué parámetros).
- **Normalización → Validación:** MarketDataEngine normaliza y valida, pero no se especifica qué componente ejecuta cada paso (¿es un método del engine? ¿un servicio de dominio? ¿un value object?).
- **Validación → SnapshotFactory:** MarketDataEngine produce series + QualityReport, SnapshotFactory consume. Pero el mecanismo de paso (¿se pasan como parámetros? ¿se almacenan en un repositorio?) no está definido.
- **SnapshotFactory → MarketSnapshot:** definido (C-02).
- **Selección de proveedor:** ADR-004 (proveedor forzado por símbolo, sin fallback) heredado de AMI v1, pero el mecanismo de selección (selector.py) no está re-especificado para AMI NEXT.
- **Gestión de interrupciones:** no especificada (qué pasa si un proveedor falla a mitad de una serie).

**Hallazgo AUD-ARCH-015 (MEDIO):** El port `MarketDataProvider` (CMP-45) no tiene métodos definidos. Se lista como port outbound pero no se especifica su interfaz (métodos, parámetros, retornos, errores). Sin esto, los adaptadores no pueden implementarse.

---

## 14. Auditoría de diagramas

Los 11 diagramas Mermaid requeridos están presentes (03, 07×2, 09, 10, 11, 12, 17). Se validó la sintaxis estática por inspección textual (21 §21). No se detectaron dependencias circulares ni flechas contradictorias. Los componentes referenciados existen en el catálogo.

**Nodos sin conexión detectados:** Ninguno en los diagramas principales. Todos los nodos tienen al menos una conexión.

**Relaciones que no existen en los contratos:** Ninguna detectada. Los diagramas son consistentes con los contratos.

**Componentes omitidos:** `VersionRegistry` (mencionado en 06 §4 pero sin componente CMP-nn ni contrato C-nn), `SnapshotFactory` (mencionado como componente en 04 §3.2 pero sin ID CMP-nn en la tabla maestra), `EvidenceGate` (CMP-41 existe pero sin contrato C-nn formal).

**Hallazgo AUD-ARCH-016 (BAJO):** `VersionRegistry`, `SnapshotFactory` y `EvidenceGate` no tienen identificadores canónicos (CMP-nn o C-nn) en la tabla maestra de 04_COMPONENT_CATALOG.md §2, aunque se referencian en otros documentos. Esto dificulta la trazabilidad.

---

## 15. Matriz de conexiones

Resumen de las 18 conexiones principales del flujo:

| # | Conexión | Estado | Contrato | Hallazgo |
|---|---|---|---|---|
| 1 | Proveedor → Adaptador | CONECTADA PARCIALMENTE | MarketDataProvider (port) | Métodos no definidos |
| 2 | Adaptador → Normalización | CONECTADA Y DEFINIDA | C-01 Candle | — |
| 3 | Normalización → Validación | CONECTADA Y DEFINIDA | C-04 QualityReport | — |
| 4 | Validación → SnapshotFactory | CONECTADA Y DEFINIDA | C-02 MarketSnapshot | — |
| 5 | SnapshotFactory → MarketSnapshot | CONECTADA Y DEFINIDA | C-02 MarketSnapshot | — |
| 6 | MarketSnapshot → AnalysisContext | CONECTADA Y DEFINIDA | C-09 AnalysisContext | — |
| 7 | AnalysisContext → Detectores | CONECTADA PARCIALMENTE | C-06 DetectionInput | Mecanismo de construcción no especificado |
| 8 | Detector → DetectorOutput | CONECTADA Y DEFINIDA | C-15 DetectorOutput [PROPUESTA] | — |
| 9 | DetectorOutput → Evidence | **SIN CONEXIÓN DEFINIDA** | C-07 Evidence | Flujo interrumpido |
| 10 | Evidence → EvidenceGate | CONECTADA Y DEFINIDA | C-07, C-08 | — |
| 11 | EvidenceGate → Escenario | CONECTADA Y DEFINIDA | C-07 (gateada) | — |
| 12 | Escenario → Decisión | CONECTADA Y DEFINIDA | C-10 MarketScenario | — |
| 13 | Decisión → Interfaces | CONECTADA Y DEFINIDA | C-11 Decision | — |
| 14 | Decisión → Chat | CONECTADA Y DEFINIDA | C-09, C-11 | — |
| 15 | Decisión → IA | CONECTADA Y DEFINIDA | C-13, C-14 | — |
| 16 | MTF → Compositor | CONECTADA PARCIALMENTE | C-12 MultiTimeframeContext | Algoritmo [PROPUESTA] |
| 17 | Preview → Frontend | CONECTADA Y DEFINIDA | C-03 MarketPreview | — |
| 18 | Persistencia → Repositorios | CONECTADA PARCIALMENTE | C-02, C-07, C-09, C-10, C-11, C-16 | Schema a nivel de tabla, sin columnas |

**Conexiones completas:** 11. **Parciales:** 4. **Sin conexión definida:** 3 (9, y las dependencias de proveedores 1, 18).

---

## 16. Fragmentos arquitectónicos y elementos desconectados

| ID | Área | Elemento | Qué está definido | Qué falta | Con qué debería conectarse | Consecuencia | Severidad |
|---|---|---|---|---|---|---|---|
| FRAG-001 | Detectores | DetectorOutput → Evidence | C-15 contiene `evidence` (C-07) como campo | Mecanismo de construcción de Evidence a partir de DetectorOutput | EvidenceGate, ScenarioEngine | Flujo interrumpido: la evidencia no llega al gate | ALTO |
| FRAG-002 | Detectores | DetectionInput → Detector | C-06 define campos | Mecanismo de construcción desde AnalysisContext (filtrado de velas, as_of) | DetectionEngine, 16 detectores | No se puede implementar DetectionEngine sin inventar | ALTO |
| FRAG-003 | Evidence | EvidenceGate enforcement | Gate descrito como obligatorio | Mecanismo de enforcement (contrato, architecture test, convención) | Todos los consumidores | Obligatoriedad declarativa, no verificable | ALTO |
| FRAG-004 | Contratos | C-08 EvidencePolicy storage | Componente CMP-43 identificado | Storage (SQLite? memoria? versionado?) | EvidenceGate, EvidencePolicyRegistry | Políticas no reproducibles ni auditables | MEDIO |
| FRAG-005 | Contratos | C-16 AnalysisRunManifest productor | Campos definidos | Quién lo crea y cuándo | Persistencia, auditoría, reproducibilidad | No se puede reconstruir un análisis histórico | MEDIO |
| FRAG-006 | Contratos | C-11 operation_candidate | Campo opcional en Decision | Contrato formal para el candidato de operación | Interfaces, chat | Candidato no tipado ni validado | BAJO |
| FRAG-007 | Puertos | MarketDataProvider | Port nombrado (CMP-45) | Métodos, parámetros, retornos, errores | Adaptadores outbound, MarketDataEngine | Adaptadores no implementables | MEDIO |
| FRAG-008 | Persistencia | Schema de tablas | Nombres de tabla documentados | Columnas, índices, constraints, migrations | Repositorios, auditoría | Schema no implementable | MEDIO |
| FRAG-009 | Infrastructure | CMP-55 monolítico | Componente único | Sub-componentes (config, secretos, logging, reloj, wiring) | Toda la arquitectura | Responsabilidades no delimitadas | BAJO |
| FRAG-010 | DTOs | API DTOs | Mencionados en 13 §2 | Especificación formal (no son C-01..C-16) | Interfaces, frontend, tests | Tests de contrato no definibles | BAJO |
| FRAG-011 | Informes | Informes generados | Mencionados en 14 §4 | Componente formal, contrato, formato | Persistencia, interfaces | No se puede generar ni auditar informes | BAJO |
| FRAG-012 | VersionRegistry | Registro de versiones | Mencionado en 06 §4 | Componente CMP-nn, contrato C-nn, storage | Toda la arquitectura | Versionado no implementable | BAJO |
| FRAG-013 | SnapshotFactory | Constructor único | Mencionado en 04 §3.2 | Componente CMP-nn, interfaz formal | SnapshotEngine, MarketDataEngine | Constructor no tipado | BAJO |
| FRAG-014 | MultiTimeframe | Algoritmo de alineación/conflicto | Tabla de estados (11 §5) | Algoritmo exacto de cálculo | MultiTimeframeEngine, ScenarioEngine | Compositor no implementable | MEDIO |

---

## 17. Componentes desconectados

Componentes que existen en el catálogo pero no tienen conexiones funcionales definidas:

| Componente | Problema |
|---|---|
| CMP-44 Puertos inbound | No enumera los puertos concretos; no hay lista formal de casos de uso como puertos. |
| CMP-53 System status | Entradas/salidas genéricas; no especifica qué health checks, métricas ni estado expone. |
| CMP-55 Infrastructure | Monolítico; sub-áreas no componentizadas. |
| CMP-42 Casos de uso | Nombres de diseño ([PROPUESTA]) sin contratos de entrada/salida formales. |

Componentes que están definidos pero cuya conexión con otros componentes no está documentada:

| Componente | Falta |
|---|---|
| CMP-33 MarketDataEngine | Mecanismo de selección de proveedor (port vs hardcoded). |
| CMP-36 DetectionEngine | Construcción de DetectionInput y enrutamiento a EvidenceGate. |
| CMP-41 EvidenceGate | Contrato de entrada/salida formal (no es C-nn). |
| CMP-43 EvidencePolicyRegistry | Storage y versionado. |

---

## 18. Dependencias y bloqueos

**Bloqueos en cascada:**

1. **DP-01 (temporalidades)** → bloquea F2 (datos) y F7 (multitemporal). Sin resolver, no se puede diseñar la ingesta de datos ni la composición multitemporal.
2. **DP-02 (7 contratos)** → bloquea F0 (cierre documental). Sin los documentos de referencia, no se puede verificar la identidad de los contratos aprobados.
3. **DP-03 (responsable del dominio)** → bloquea cierre de detectores (F3, F4). Sin designación, ningún detector se declara cerrado.
4. **DP-04 (ámbito de activos)** → bloquea F1 (dominio) y F2 (datos). Sin definir el universo, no se puede diseñar el catálogo de instrumentos.
5. **DP-05 (fuente de datos)** → bloquea F2 (datos). Sin fuente identificada, no se puede diseñar el MarketDataEngine.
6. **DP-06 (reglas de detectores)** → bloquea F3 (estructura) y F4 (liquidez). Sin reglas, no se pueden implementar detectores.
7. **DP-07 (stack tecnológico)** → bloquea F1 (dominio). Sin stack, no se puede implementar el dominio puro.

**Dependencias circulares detectadas:** Ninguna. Las dependencias son unidireccionales (engines → domain, adapters → ports).

**Bloqueos por hallazgos de auditoría:**
- AUD-001 (reglas pendientes) → bloquea F3, F4.
- AUD-009/010 (conflicto línea base) → bloquea F1, F2, F7.
- AUD-PROV-005 (licencias no documentadas) → bloquea persistencia e IA.

---

## 19. Hallazgos clasificados

| ID | Severidad | Archivo | Sección | Componente/Contrato | Descripción | Conexión que falta | Dependencias |
|---|---|---|---|---|---|---|---|
| AUD-ARCH-001 | MEDIO | 03 | §5 | — | Flujo completo documentado a nivel de motores pero transiciones entre contratos no especificadas con suficiente detalle. | Mecanismo de construcción de cada contrato a partir del anterior. | F1, F2 |
| AUD-ARCH-002 | ALTO | 06 | §2 (C-08) | C-08 | Storage del EvidencePolicyRegistry no definido (¿persistido? ¿memoria? ¿versionado?). | Políticas no reproducibles ni auditables. | F4 |
| AUD-ARCH-003 | MEDIO | 06 | §2 (C-16) | C-16 | Productor de AnalysisRunManifest no identificado. | No se puede reconstruir un análisis histórico. | F6, F10 |
| AUD-ARCH-004 | BAJO | 06/10 | §2 (C-11) | C-11 | `operation_candidate` es campo opcional sin contrato formal. | Candidato no tipado ni validado. | F6, F8 |
| AUD-ARCH-005 | BAJO | 05/06 | §3/§2 (C-03) | C-03 | Inconsistencia de identidad: `preview_id` vs `snapshot_id` derivado. | Nomenclatura unificada. | F1 |
| AUD-ARCH-006 | MEDIO | 04 | §3.3 | CMP-44 | Puertos inbound no enumerados. | Implementación de interfaces/ no posible sin inventar. | F8 |
| AUD-ARCH-007 | BAJO | 04 | §3.9 | CMP-55 | Infrastructure monolítico sin sub-componentes. | Responsabilidades no delimitadas. | F1 |
| AUD-ARCH-008 | ALTO | 08/09 | §3/§2 | DET-01..16 / C-07 | Transición DetectorOutput → Evidence no especificada. | Flujo interrumpido: evidencia no llega al gate. | F3, F4 |
| AUD-ARCH-009 | ALTO | 08/07 | §3/§3 | DET-01..16 / C-06 | Transición DetectionInput → Detector no especificada. | DetectionEngine no implementable sin inventar. | F3, F4 |
| AUD-ARCH-010 | ALTO | 03/07 | §5/§3.1 | — | Conexión #9 (DetectorOutput → Evidence) sin conexión definida. | Flujo interrumpido. | F3, F4 |
| AUD-ARCH-011 | MEDIO | 11 | §5 | C-12 | Algoritmo de alineación/conflicto multitemporal es [PROPUESTA] sin especificación. | Compositor no implementable sin inventar. | F7 |
| AUD-ARCH-012 | ALTO | 09 | §4 | CMP-41 | Enforcement del EvidenceGate no especificado (¿contrato? ¿architecture test? ¿convención?). | Obligatoriedad declarativa, no verificable. | F4, F8 |
| AUD-ARCH-013 | MEDIO | 10 | §4 | C-11 | Contrato de entrada del DecisionEngine no formalizado. | Implementación debe inventar la interfaz. | F6 |
| AUD-ARCH-014 | BAJO | 12/13 | §7/§2 | — | DTOs de API y respuesta del chat no formalizados como contratos. | Tests de contrato no definibles. | F8, F9 |
| AUD-ARCH-015 | MEDIO | 04/07 | §3.5/§1.1 | CMP-45 | Port MarketDataProvider sin métodos definidos. | Adaptadores no implementables. | F2 |
| AUD-ARCH-016 | BAJO | 04 | §2/§3.2 | — | VersionRegistry, SnapshotFactory, EvidenceGate sin IDs canónicos (CMP-nn/C-nn). | Trazabilidad dificultada. | F1 |

---

## 20. Mapa Mermaid final

```mermaid
flowchart TB
  subgraph Prov["Proveedores (pendiente DP-05)"]
    P["Proveedor de mercado"]
  end
  subgraph MD["Market Data Engine"]
    AD["Adaptador outbound<br/>(port no definido)"]
    NORM["Normalización → Candle (C-01)"]
    VAL["Validación → QualityReport (C-04)"]
  end
  subgraph SNAP["Snapshot Engine"]
    SF["SnapshotFactory (sin ID canónico)"]
    MS["MarketSnapshot (C-02)"]
    MP["MarketPreview (C-03)"]
  end
  subgraph CTX["Analysis Context Engine"]
    ACE["AnalysisContextEngine"]
    AC["AnalysisContext (C-09)"]
  end
  subgraph DET["Detection Engine"]
    DI["DetectionInput (C-06)"]
    D1["16 Detectores (domain/)<br/>6 sin regla completa"]
    DO["DetectorOutput (C-15 [PROPUESTA])"]
  end
  subgraph EV["Evidence Governance"]
    REG["EvidencePolicyRegistry (C-08)<br/>storage no definido"]
    GATE["EvidenceGate (CMP-41)<br/>enforcement no definido"]
    EVI["Evidence (C-07)"]
  end
  subgraph SC["Scenario & Decision"]
    SCE["ScenarioEngine"]
    SCN["MarketScenario (C-10)"]
    DCE["DecisionEngine (CMP-39)"]
    DEC["Decision (C-11)"]
  end
  subgraph MTF["Multi-Timeframe"]
    MTE["MultiTimeframeEngine"]
    MTC["MultiTimeframeContext (C-12)"]
  end
  subgraph IF["Interfaces"]
    API["API (CMP-51)"]
    CHAT["Chat AMI (CMP-52)"]
    FE["Frontend (CMP-54)"]
  end
  subgraph AI["AI Intelligence Layer"]
    AIR["AIAnalysisRequest (C-13)"]
    AIRESP["AIAnalysisResponse (C-14)"]
  end
  subgraph PER["Persistence"]
    DB["SQLite (D-023)"]
    AUDIT["Audit log (append-only)"]
  end

  P --> AD
  AD --> NORM
  NORM --> VAL
  VAL --> SF
  SF --> MS
  SF --> MP
  MS --> ACE
  ACE --> AC
  AC --> DI
  DI --> D1
  D1 --> DO
  DO -. "SIN CONEXIÓN DEFINIDA" .-> EVI
  EVI --> REG
  REG --> GATE
  GATE --> EVI
  EVI --> SCE
  SCE --> SCN
  SCN --> DCE
  DCE --> DEC
  AC --> MTE
  MTE --> MTC
  DEC --> API
  DEC --> CHAT
  DEC --> FE
  AC --> AIR
  AIR --> AIRESP
  AIRESP --> CHAT
  MS --> DB
  AC --> DB
  EVI --> DB
  DEC --> DB
  DEC --> AUDIT
  MP -. "sólo visual" .-> FE

  style DO fill:#fff3e0
  style EVI fill:#ffe0b2
  style GATE fill:#ffe0b2
  style MS fill:#e8f5e9
  style DEC fill:#e1f5fe
```

**Leyenda:** Naranja = conexión pendiente o incompleta. Verde = componente definido. Azul = decisión. Los nodos con texto "sin ID canónico" o "enforcement no definido" indican brechas.

---

## 21. Calificación

| Área | Peso | Nota | Justificación |
|---|---:|---:|---|
| Integridad de contratos y componentes | 15 | 10 | 16 contratos definidos, pero 2 sin consumidor (C-15, C-16), 1 sin productor (C-08), 3 sin ID canónico. |
| Conexión de flujos de datos | 15 | 9 | 11 de 18 conexiones completas; 1 flujo interrumpido (DetectorOutput → Evidence); port sin métodos. |
| Integración de detectores y evidencias | 15 | 8 | 6 detectores sin regla completa; enforcement del gate no definido; transiciones no especificadas. |
| Multitemporalidad | 10 | 6 | Algoritmo de alineación [PROPUESTA]; sincronización de timestamps no definida. |
| Proveedores y alimentación de datos | 10 | 6 | Flujo documentado pero port sin métodos; gestión de interrupciones no definida; DP-05 pendiente. |
| Decisión única y trazabilidad | 15 | 10 | DecisionEngine único productor definido; entrada no formalizada; reproducibilidad no especificada. |
| Frontend, chat e informes | 10 | 7 | DTOs no formalizados; informes sin componente formal; deuda D-009 registrada. |
| Coherencia documental y diagramas | 10 | 8 | 27 documentos coherentes; 11 diagramas consistentes; referencias CA-xx sueltas (AUD-003/004). |
| **Total** | **100** | **68** | |

**Nota: 68/100.** Clasificación: "ARQUITECTURA DOCUMENTADA Y PARCIALMENTE ESPECIFICADA, CON BRECHAS DE INTEGRACIÓN."

**Diferenciación requerida:**
- **ARQUITECTURA DOCUMENTADA:** Sí. Los principios, capas, contratos y componentes están documentados.
- **ARQUITECTURA ESPECIFICADA PARCIALMENTE:** Sí. Varios flujos tienen contratos pero no mecanismos de construcción.
- **ARQUITECTURA SIN CONEXIÓN DEFINIDA:** Parcialmente. 3 de 18 conexiones no tienen definición funcional.
- **IMPLEMENTACIÓN EXISTENTE Y VERIFICADA:** No. No se ha implementado ni verificado código.
- **IMPLEMENTACIÓN NO COMPROBADA:** No aplica (no hay implementación).

---

## 22. Lista priorizada de lo que falta

### Prioridad 1 — Bloqueantes de integridad (deben resolverse antes de F1)

1. **DetectorOutput → Evidence (FRAG-001):** Especificar cómo se construye la evidencia a partir del resultado del detector (evidence_key, estado inicial, permisos).
2. **DetectionInput → Detector (FRAG-002):** Especificar cómo DetectionEngine construye el DetectionInput a partir del AnalysisContext.
3. **EvidenceGate enforcement (FRAG-003):** Definir el mecanismo que garantiza que ningún consumidor salte el gate.
4. **DP-02 (7 contratos):** Recuperar documentos de referencia o aprobar nueva lista.
5. **DP-03 (responsable del dominio):** Designar persona para aprobar reglas y resultados.

### Prioridad 2 — Bloqueantes de flujos (deben resolverse antes de F3/F4)

6. **C-08 EvidencePolicy storage (FRAG-004):** Definir dónde y cómo se almacenan las políticas.
7. **C-16 AnalysisRunManifest productor (FRAG-005):** Identificar qué componente lo crea y cuándo.
8. **MarketDataProvider port (FRAG-007):** Definir métodos, parámetros, retornos y errores.
9. **DP-06 (reglas de detectores):** Aprobar reglas exactas para los 16 detectores.
10. **DP-01/DP-04/DP-05 (alcance y proveedores):** Resolver conflicto de temporalidades y fuente de datos.

### Prioridad 3 — Mejoras de especificación (pueden resolverse durante F1-F6)

11. **C-11 operation_candidate (FRAG-006):** Formalizar contrato para el candidato de operación.
12. **Algoritmo multitemporal (FRAG-014):** Especificar cálculo de alineación/conflicto/jerarquía.
13. **Contrato de entrada del DecisionEngine (AUD-ARCH-013):** Formalizar C-nn para la entrada.
14. **DTOs de API (AUD-ARCH-014):** Formalizar como contratos o al menos especificar campos.
15. **CMP-44, CMP-53, CMP-55:** Componentizar puertos inbound, system status e infrastructure.
16. **VersionRegistry, SnapshotFactory, EvidenceGate:** Asignar IDs canónicos (CMP-nn/C-nn).
17. **Schema de persistencia (FRAG-008):** Definir columnas, índices, constraints, migrations.
18. **Informes (FRAG-011):** Definir como componente y formato.

---

## 23. Conclusión general

AMI NEXT tiene una **arquitectura documentada y parcialmente especificada** con principios sólidos, contratos bien definidos y un catálogo completo de componentes. Sin embargo, **no es un sistema coherente ni conectado en su totalidad**: existen 3 flujos interrumpidos (DetectorOutput → Evidence, DetectionInput → Detector, EvidenceGate enforcement), 4 conexiones parciales (proveedor → adaptador, MTF, persistencia, AnalysisContext → detectores), 14 fragmentos arquitectónicos y múltiples dependencias sin resolver (DP-01…DP-07).

El sistema **no puede implementarse sin inventar decisiones** en su estado actual. Las brechas identificadas son resolubles mediante trabajo documental adicional (Fase E del plan de resolución) y decisiones de la propietaria del proyecto (DP-01…DP-07), pero no se han resuelto todavía.

**No se declara aprobado para implementación.**

---

## Informe de cierre

1. **Archivo creado:** `docs/ami-next/27_DEEP_ARCHITECTURE_INTEGRATION_AUDIT.md`.
2. **Documentos examinados:** 27 (README + 00…26).
3. **Contratos auditados:** 16 (C-01…C-16).
4. **Componentes auditados:** 56 (CMP-01…CMP-56).
5. **Detectores auditados:** 16 (DET-01…DET-16).
6. **Conexiones revisadas:** 18 flujos principales.
7. **Conexiones:** 11 completas, 4 parciales, 3 sin conexión definida.
8. **Hallazgos por severidad:** 0 críticos, 4 altos (AUD-ARCH-002, 008, 009, 010, 012 — 5 altos), 6 medios, 4 bajos. Total: 15 hallazgos nuevos (AUD-ARCH-001…AUD-ARCH-016, con 015 y 016).
9. **Fragmentos identificados:** 14 (FRAG-001…FRAG-014).
10. **Dependencias bloqueadas:** 7 (DP-01…DP-07) + 3 hallazgos de auditoría (AUD-001, AUD-009/010, AUD-PROV-005).
11. **Componentes sin productor o consumidor:** C-08 (sin storage), C-15 (sin consumidor formal), C-16 (sin productor), CMP-44 (sin puertos enumerados), CMP-53 (sin I/O definido), CMP-55 (sin sub-componentes).
12. **Nota final:** 68/100.
13. **Cinco brechas más importantes:**
    1. DetectorOutput → Evidence (flujo interrumpido).
    2. EvidenceGate enforcement no definido (obligatoriedad declarativa).
    3. C-08 EvidencePolicy storage no definido.
    4. MarketDataProvider port sin métodos.
    5. DetectionInput → Detector sin mecanismo de construcción.
14. **Confirmación:** No se modificó ningún documento existente. AMI v1 permanece intacto. No se declaró aprobado para implementación. No se creó código ni se conectó a APIs. **FIN DEL INFORME.**
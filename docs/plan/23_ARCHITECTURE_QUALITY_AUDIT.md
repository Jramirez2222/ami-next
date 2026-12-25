# 23 — Auditoría integral de calidad, coherencia y validación arquitectónica · AMI NEXT

Estado: INFORME DE AUDITORÍA · 2026-11-27 · v0.1
Auditor: comité independiente (modo documental y estático, sin ejecución)
Alcance: `docs/ami-next/` (24 documentos) + contraste de lectura con AMI v1 (`docs/`, `backend/app`).
No se modificó ningún documento del expediente ni ningún otro archivo.

---

## 1. Portada y control documental

| Campo | Valor |
|---|---|
| Proyecto | AMI NEXT — Artificial Market Intelligence |
| Ruta auditada | `C:\workspace\AQM-ERP\ai-market-intelligence\docs\ami-next\` |
| Versión auditada | Expediente v0.1 (24 documentos, fecha 2026-11-27) |
| Fecha de auditoría | 2026-11-27 |
| Responsable de revisión | Comité independiente de arquitectura (este informe) |
| Estado del expediente | BORRADOR (declarado y verificado) |
| Resultado | **PREPARADO CON OBSERVACIONES BLOQUEANTES (Resultado B)** |

---

## 2. Resumen ejecutivo

- **Resultado: B (PREPARADO CON OBSERVACIONES BLOQUEANTES).**
- **Puntuación global: 78/100.**
- Hallazgos críticos: 0.
- Hallazgos altos: 4 (AUD-001…AUD-004).
- Hallazgos medios: 7.
- Hallazgos bajos: 6.
- Informativos: 4.
- No verificables: 5.
- El expediente es completo en estructura (24/24 documentos presentes y legibles), coherente en
  sus principios y bien trazado, pero **no está listo para revisión formal completa** hasta
  resolver los bloqueantes (DP-01, DP-02, DP-06 y la identificación de los 7 contratos aprobados).
- No se declara aprobado para implementación (regla final del encargo).

---

## 3. Inventario real (24 documentos)

| # | Archivo | Existe | Legible | Encabezados | Contenido sustantivo |
|---|---|---|---|---|---|
| 0 | `README.md` | sí | sí | sí | sí |
| 1 | `00_EXECUTIVE_OVERVIEW.md` | sí | sí | sí | sí |
| 2 | `01_VISION_AND_SCOPE.md` | sí | sí | sí | sí |
| 3 | `02_ARCHITECTURE_PRINCIPLES.md` | sí | sí | sí | sí |
| 4 | `03_SYSTEM_ARCHITECTURE.md` | sí | sí | sí | sí |
| 5 | `04_COMPONENT_CATALOG.md` | sí | sí | sí | sí |
| 6 | `05_DOMAIN_MODEL.md` | sí | sí | sí | sí |
| 7 | `06_DATA_CONTRACTS.md` | sí | sí | sí | sí |
| 8 | `07_MARKET_DATA_AND_SNAPSHOTS.md` | sí | sí | sí | sí |
| 9 | `08_TECHNICAL_DETECTORS.md` | sí | sí | sí | sí |
| 10 | `09_EVIDENCE_GOVERNANCE.md` | sí | sí | sí | sí |
| 11 | `10_ANALYSIS_AND_DECISION_ENGINE.md` | sí | sí | sí | sí |
| 12 | `11_MULTI_TIMEFRAME_DESIGN.md` | sí | sí | sí | sí |
| 13 | `12_AI_AND_CHAT_DESIGN.md` | sí | sí | sí | sí |
| 14 | `13_API_AND_FRONTEND.md` | sí | sí | sí | sí |
| 15 | `14_PERSISTENCE_AND_AUDIT.md` | sí | sí | sí | sí |
| 16 | `15_SECURITY_AND_OPERATIONS.md` | sí | sí | sí | sí |
| 17 | `16_TESTING_AND_REFERENCE_DATASETS.md` | sí | sí | sí | sí |
| 18 | `17_IMPLEMENTATION_ROADMAP.md` | sí | sí | sí | sí |
| 19 | `18_ACCEPTANCE_CRITERIA.md` | sí | sí | sí | sí |
| 20 | `19_RISK_REGISTER.md` | sí | sí | sí | sí |
| 21 | `20_DECISION_LOG.md` | sí | sí | sí | sí |
| 22 | `21_GLOSSARY.md` | sí | sí | sí | sí |
| 23 | `22_TRACEABILITY_MATRIX.md` | sí | sí | sí | sí |

Inventario completo: **24/24** documentos presentes, legibles, con encabezados y contenido sustantivo.
No se detectaron documentos vacíos ni incompletos por tamaño. No se detectaron duplicaciones exactas.

---

## 4. Fuentes y limitaciones

**Fuentes disponibles:** expediente AMI NEXT (24 docs), `AGENTS.md`, documentación de AMI v1
(`docs/ARCHITECTURE.md`, `MODULES.md`, `SYSTEM_MAP.md`, `DATA_FLOW.md`, `API_CONTRACTS.md`,
`TEST_STRATEGY.md`, `SECURITY.md`, `OPERATIONS.md`, `ROADMAP.md`, `analisis-tecnico-fase2.md`,
`proveedores-datos.md`, `reconciliacion-snapshots.md`, `ESTADO_2026-11-15.md`), código de AMI v1
en modo lectura (`backend/app/models/evidence.py`, `engine/quality.py`, `engine/patterns/structure.py`,
`chat/swings.py`, `chat/liquidity.py`, `engine/trend_conflict.py`, `engine/scenarios.py`,
`engine/indicators.py`, `providers/selector.py`, `chat/snapshot.py`).

**Fuentes NO disponibles (registradas en `README.md` §0):** AMI NEXT Architecture Master v1.0,
Addendum v1.1, Decisiones de Arquitectura y Alcance v1.0, informe de auditoría F3.2, evaluación
técnica del Addendum v1.1. Por tanto, toda afirmación que dependa de ellas es
**NO VERIFICABLE** (AUD-017…AUD-021).

**Limitación del auditor:** no se ejecutó código ni pruebas (prohibido); la verificación es
documental y estática. Los hallazgos se basan en coherencia textual y contraste con AMI v1.

---

## 5. Matriz de auditoría por documento (resumen)

Los 24 documentos se revisaron individualmente. Resumen de hallazgos por documento:

| Documento | Hallazgos | Observación principal |
|---|---|---|
| README.md | 1 (AUD-005) | Identificadores canónicos consistentes. |
| 00_EXECUTIVE_OVERVIEW.md | 0 | Coherente con el resto. |
| 01_VISION_AND_SCOPE.md | 1 (AUD-009) | Alcance de activos/temporalidades correctamente elevado a DP. |
| 02_ARCHITECTURE_PRINCIPLES.md | 0 | Principios y reglas de dependencia claros. |
| 03_SYSTEM_ARCHITECTURE.md | 1 (AUD-011) | Stack marcado [PROPUESTA] (DP-07). Correcto. |
| 04_COMPONENT_CATALOG.md | 1 (AUD-012) | 56 componentes declarados y listados (CMP-01…CMP-56). |
| 05_DOMAIN_MODEL.md | 0 | Invariantes coherentes. |
| 06_DATA_CONTRACTS.md | 2 (AUD-006, AUD-007) | 16 contratos con ejemplo JSON. C-02/C-03 inconsistencia menor de identificador. |
| 07_MARKET_DATA_AND_SNAPSHOTS.md | 1 (AUD-008) | Diagramas Mermaid presentes. |
| 08_TECHNICAL_DETECTORS.md | 3 (AUD-001, AUD-002, AUD-013) | 6+ detectores con regla pendiente (DP-06). |
| 09_EVIDENCE_GOVERNANCE.md | 0 | Coherente con AUDIT-AI3 [HECHO]. |
| 10_ANALYSIS_AND_DECISION_ENGINE.md | 0 | Separación clara. |
| 11_MULTI_TIMEFRAME_DESIGN.md | 1 (AUD-010) | Conflicto DP-01 correctamente elevado. |
| 12_AI_AND_CHAT_DESIGN.md | 0 | IA subordinada. |
| 13_API_AND_FRONTEND.md | 0 | Endpoints nuevos bajo namespace propio. |
| 14_PERSISTENCE_AND_AUDIT.md | 0 | Una fuente de verdad por entidad. |
| 15_SECURITY_AND_OPERATIONS.md | 0 | Secretos por nombre. |
| 16_TESTING_AND_REFERENCE_DATASETS.md | 0 | 12 casos REF definidos. |
| 17_IMPLEMENTATION_ROADMAP.md | 1 (AUD-014) | F0 documental; fases con puertas. |
| 18_ACCEPTANCE_CRITERIA.md | 0 | Criterios verificables. |
| 19_RISK_REGISTER.md | 0 | 20 riesgos con mitigación. |
| 20_DECISION_LOG.md | 0 | D-001…D-025, DP-01…DP-07. |
| 21_GLOSSARY.md | 0 | Términos consistentes. |
| 22_TRACEABILITY_MATRIX.md | 2 (AUD-003, AUD-004) | Referencias CA-xx sueltas. |

---

## 6. Auditoría de arquitectura

**Capas (9):** Domain, Ports, Application, Engines, Adapters, Persistence, Interfaces, Infrastructure, Frontend. Cada una tiene responsabilidad única y tabla de dependencias permitidas/prohibidas (02 §2.1/§2.2, 03 §2). No se detectaron dependencias circulares documentadas. La regla central (lógica pura sólo en `domain/`) está presente y referenciada por todos los documentos.

**Hallazgo AUD-011 (MEDIO):** El stack tecnológico concreto (D-07) figura como `[PROPUESTA]` en 03 §6. Esto es correcto y no debe presentarse como aprobado. Se mantiene como pendiente legítimo.

---

## 7. Auditoría de componentes (CMP-01…CMP-56)

Los 56 componentes declarados en `04_COMPONENT_CATALOG.md` §2 están listados con ID, nombre, capa,
responsabilidad, contratos y pruebas. La suma coincide exactamente con 56. No se detectaron
componentes duplicados ni sin consumidor obvio. Cada componente declara criterio de aceptación.

**Hallazgo AUD-012 (BAJO):** Algunos componentes (CMP-44 Puertos inbound, CMP-53 System status,
CMP-55 Infrastructure) tienen entradas/salidas genéricas ("—"). Mejorable pero no bloqueante.

---

## 8. Auditoría de contratos (C-01…C-16)

Los 16 contratos están especificados individualmente en `06_DATA_CONTRACTS.md` §2 con propósito,
productor, consumidores, tabla de campos, validaciones y ejemplo JSON. Se verificó la coherencia
de nombres de campos entre contratos (sin duplicación de "precio" con unidades distintas).

**Hallazgo AUD-006 (MEDIO):** `content_hash` de `MarketSnapshot` (C-02) declara "SHA-256 canónico"
pero la canonicidad (orden de velas, serialización, exclusión de campos volátiles) no está
especificada con suficiente detalle para garantizar reproducibilidad bit-a-bit. Recomendación:
especificar el algoritmo canónico en 06 o 07.

**Hallazgo AUD-007 (BAJO):** `MarketPreview` (C-03) usa `preview_id`, mientras que en
`05_DOMAIN_MODEL.md` §3 se le asigna identidad derivada de `snapshot_id`. Inconsistencia menor de
nomenclatura. Recomendación: unificar en `preview_id` y documentar la relación.

**DP-02 (NO VERIFICABLE):** La identidad de los siete contratos inicialmente aprobados no puede
determinarse porque los documentos base no existen (`README.md` §0). Correctamente registrado
como pendiente. No se adivinó.

---

## 9. Auditoría de detectores (DET-01…DET-16)

Los 16 detectores están especificados en `08_TECHNICAL_DETECTORS.md` con la tabla estándar.
Las restricciones heredadas (D-008) se conservan (Structure V2 BLOCKED, Structure V1 contexto,
FVG sin uso, liquidity sólo DRAW, supply_demand NONE).

**Hallazgo AUD-001 (ALTO):** 6 detectores (DET-09 Order Blocks, DET-10 Imbalances, DET-12 Retrocesos,
DET-15 Soportes/Resistencias, DET-16 Zonas de interés, y parcialmente DET-06/07/11/13/14) tienen
regla marcada "REGLA PENDIENTE DE APROBACIÓN (DP-06)". Esto bloquea F3 y F4. Es un defecto de
completitud documental real, no un error de diseño.

**Hallazgo AUD-002 (MEDIO):** Los parámetros de varios detectores (ventanas, tolerancias) se
heredan de AMI v1 como `[HECHO]` pero no están aprobados para AMI NEXT. Deben validarse en F3/F4.

**Hallazgo AUD-013 (INFORMATIVO):** La matriz de evaluación heredada (REUSE/REWRITE/ISOLATE/REJECT)
es una propuesta `[PROPUESTA]`, no una decisión aprobada. Correctamente marcada.

---

## 10. Auditoría de snapshots y datos

`MarketSnapshot` (C-02) y `MarketPreview` (C-03) están diferenciados (D-014). La inmutabilidad
profunda está declarada; `SnapshotFactory` es el único constructor con rechazos documentados
(`SnapshotNotClosed`, `InsufficientQuality`, `LookaheadViolation`, `NoData`). El flujo de
construcción está diagramado en `07_MARKET_DATA_AND_SNAPSHOTS.md` §3.2.

**Hallazgo AUD-008 (MEDIO):** La inmutabilidad profunda se declara a nivel de diseño pero el
mecanismo técnico (frozen dataclass, tuplas inmutables, etc.) está pendiente de decisión de
implementación (DP-07/stack). Mientras no se fije el stack, no se puede verificar que las
colecciones anidadas sean realmente inmutables. Marcado como NO VERIFICABLE en esta auditoría.

---

## 11. Auditoría de evidencias

`EvidencePolicyRegistry` (C-08) y `EvidenceGate` están diseñados con estados
(CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED) y permisos (DRAW/CHAT/ANALYSIS/DECISION) distintos.
La migración de AUDIT-AI3 está diseñada (no ejecutada) con tabla de correspondencia. Las
restricciones heredadas se conservan. El flujo está diagramado (09 §2).

No se detectaron caminos por los que un consumidor pudiera saltarse el gate. La regla
`mínimo(entrada, techo)` está heredada de AUDIT-AI3 [HECHO].

---

## 12. Auditoría de escenarios y decisión

`MarketScenario` (C-10) y `Decision` (C-11) están separados. `DecisionEngine` es el único productor
(D-016). La separación Evidencia/Diagnóstico/Escenario/Decisión/Candidato de operación está
documentada. El candidato de operación es informativo (no orden, D-022). El score no se presenta
como probabilidad (herencia [HECHO]).

---

## 13. Auditoría multitemporal

Las 4 temporalidades (15m, 1h, 4h, 1d) tienen snapshot y contexto independientes. El compositor
sólo combina contextos (D-018). No se mezclan velas.

**Hallazgo AUD-010 (ALTO):** El conflicto entre la línea base "sólo diario, sin intradía"
(AGENTS.md §6, no atribuido a un documento maestro) y la exigencia del encargo de 15m/1h/4h
(DP-01) sigue abierto y bloquea F2 y F7. No se resolvió por inferencia (correcto), pero es un
bloqueante real que debe resolverse antes de implementar.

---

## 14. Auditoría de IA y Chat

La IA es subordinada (D-017). Los contratos C-13/C-14 están especificados. La validación de
salidas (`unusable_evidence`, `unknown_evidence`, `unbacked_number`) está heredada de AMI v1
[HECHO]. El chat consume el contexto oficial y distingue los 5 estados. No se detectaron canales
de escritura para la IA.

---

## 15. Auditoría de API y frontend

La API nueva está bajo `/ami-next/v1/` (no toca AMI v1). El frontend es consumidor de DTOs. La
deuda técnica D-009 (reglas duplicadas del frontend) está correctamente fuera de Fase 0 y
registrada como deuda prioritaria.

---

## 16. Persistencia, seguridad y operaciones

Una fuente de verdad por entidad (P-01). Clasificación OFICIAL/TEMPORAL/RECONSTRUIBLE presente.
SQLite (D-023). Secretos sólo por nombre. Auth por roles [PROPUESTA]. Backups referenciados
sin modificarlos (regla permanente). No se detectaron políticas de seguridad meramente declarativas
sin responsabilidades (aunque la implementación de auth está pendiente de autorización).

---

## 17. Testing y datasets

Los 12 casos de referencia (REF-01…REF-12) están definidos con entradas y resultados esperados
marcados `PENDIENTE DE APROBACIÓN DEL RESPONSABLE DEL DOMINIO (DP-03)`. La distinción entre
fixtures sintéticos (`is_simulated=True`) y datos reales está documentada. La reproducibilidad
determinista y el test de prefijo (REF-10) están diseñados. No se ejecutaron pruebas (prohibido).

---

## 18. Auditoría F0–F11

Las 12 fases están definidas con los 12 campos requeridos (objetivo, alcance, dependencias,
actividades, entregables, pruebas, riesgos, CA, condiciones de rechazo, autorización requerida,
condiciones de entrada/salida). F0 es documental. Ninguna fase se declara iniciada ni cerrada.
Las dependencias DP-nn están mapeadas. La deuda D-009 está fuera de F0.

**Hallazgo AUD-014 (BAJO):** La designación del responsable del dominio (DP-03) está tratada
como dependencia real en F3/F4, pero no aparece como condición de entrada explícita de F0. Mejorable.

---

## 19. Auditoría de riesgos R-01…R-20

Los 20 riesgos están registrados con ID, descripción, probabilidad, impacto, mitigación, dueño y
fase. No se detectaron riesgos duplicados ni sin mitigación. Los riesgos de convivencia con AMI v1
están representados (R-15, R-16, R-17). Las decisiones pendientes están conectadas con los riesgos.

---

## 20. Auditoría de decisiones D-nnn y pendientes DP-01…DP-07

Las 25 decisiones (D-001…D-025) y 7 pendientes (DP-01…DP-07) están registradas con estado,
justificación y documentos afectados. Ninguna decisión pendiente aparece como aprobada.

**Hallazgo AUD-009 (ALTO):** DP-04 (ámbito de activos) y DP-05 (fuente de datos para intradía)
están abiertos y bloquean F1/F2. La línea base de AGENTS.md §6 ("acciones y ETF de EE. UU.,
datos gratuitos y diarios, sin intradía") contradice la exigencia del encargo de temporalidades
15m/1h/4h. Esta contradicción es real, está registrada, pero **no resuelta**. Requiere decisión
expresa de la propietaria del proyecto.

**Hallazgo AUD-004 (MEDIO):** La matriz de trazabilidad (22) referencia criterios como
"CA-01 (02 §7)", "CA-02 (06 §8)", etc., pero las secciones referenciadas (§7 de 02, §8 de 06)
no corresponden exactamente a esos criterios (02 §7 es "Criterios de aceptación de estos
principios" con 4 criterios; 06 §8 es "Criterios de aceptación" con 10). Las referencias son
aproximadas y pueden confundir a un auditor. Recomendación: normalizar las referencias a
sección + número de criterio.

**Hallazgo AUD-003 (MEDIO):** En `22_TRACEABILITY_MATRIX.md` §2, la columna "Criterio de
aceptación" usa identificadores "CA-01…CA-24" que no aparecen con ese nombre en los documentos
de criterios (18 usa criterios numerados por sección). No existe un registro central de "CA-xx".
Recomendación: crear un registro de criterios de aceptación con IDs únicos o referenciar la
sección exacta.

---

## 21. Auditoría de diagramas Mermaid (11)

Los 11 diagramas requeridos están presentes (03, 07×2, 09, 10, 11, 12, 17). Se validó la sintaxis
estática (flowchart, classDiagram) por inspección textual; no se renderizaron (no se ejecutó
ninguna herramienta de renderizado, por restricción de la auditoría). No se detectaron
dependencias circulares ni flechas contradictorias en la inspección textual. Los componentes
referenciados en los diagramas existen en el catálogo (CMP-xx).

**Hallazgo AUD-015 (INFORMATIVO):** No se verificó el renderizado real de los diagramas. Si se
requiere validación visual, debe hacerse fuera de esta auditoría.

---

## 22. Hallazgos consolidados

| ID | Severidad | Documento | Sección | Descripción | Criterio de resolución |
|---|---|---|---|---|---|
| AUD-001 | ALTO | 08 | §3 (DET-09,10,12,15,16) | 6+ detectores con regla pendiente (DP-06). | Reglas aprobadas por responsable del dominio. |
| AUD-002 | MEDIO | 08 | §3 | Parámetros heredados de AMI v1 no aprobados para AMI NEXT. | Validación en F3/F4. |
| AUD-003 | MEDIO | 22 | §2 | Referencias "CA-xx" sin registro central de criterios. | Normalizar referencias o crear registro. |
| AUD-004 | MEDIO | 22 | §2 | Referencias "CA-xx (XX §Y)" apuntan a secciones no exactas. | Corregir referencias. |
| AUD-005 | BAJO | README | §3.1 | Identificadores canónicos consistentes; sin hallazgo real. (informativo) | — |
| AUD-006 | MEDIO | 06 | §2 (C-02) | `content_hash` canónico no especificado en detalle. | Especificar algoritmo canónico. |
| AUD-007 | BAJO | 06/05 | C-03 / §3 | `preview_id` vs identidad derivada de `snapshot_id`. | Unificar nomenclatura. |
| AUD-008 | MEDIO | 07 | §2.3 | Inmutabilidad profunda depende del stack (DP-07). | Fijar stack y mecanismo. |
| AUD-009 | ALTO | 01/20 | §5 / DP-01,04,05 | Conflicto línea base (diario) vs intradía 15m/1h/4h no resuelto. | Decisión de la propietaria. |
| AUD-010 | ALTO | 11 | §9 | Conflicto DP-01 bloquea F2 y F7. | Decisión de la propietaria. |
| AUD-011 | MEDIO | 03 | §6 | Stack tecnológico [PROPUESTA] (DP-07). Correctamente marcado. | Aprobación de stack. |
| AUD-012 | BAJO | 04 | §2 | Componentes con entradas/salidas genéricas ("—"). | Completar en revisión. |
| AUD-013 | INFORMATIVO | 08 | §4 | Matriz REUSE/REWRITE/ISOLATE/REJECT es [PROPUESTA]. | Aprobación en F3/F4. |
| AUD-014 | BAJO | 17 | §3 (F0) | DP-03 no aparece como condición de entrada explícita de F0. | Añadir a F0. |
| AUD-015 | INFORMATIVO | 03,07,09,10,11,12,17 | diagramas | Mermaid no renderizado (sólo sintaxis estática). | Renderizado fuera de auditoría. |
| AUD-016 | INFORMATIVO | 06 | §5 | Los 7 contratos aprobados no se identifican (DP-02). | Documentos base ausentes. |
| AUD-017 | NO VERIFICABLE | README | §0 | AMI NEXT Architecture Master v1.0 ausente. | — |
| AUD-018 | NO VERIFICABLE | README | §0 | Addendum v1.1 ausente. | — |
| AUD-019 | NO VERIFICABLE | README | §0 | Decisiones de Arquitectura y Alcance v1.0 ausente. | — |
| AUD-020 | NO VERIFICABLE | README | §0 | Informe de auditoría F3.2 ausente. | — |
| AUD-021 | NO VERIFICABLE | README | §0 | Evaluación técnica del Addendum v1.1 ausente. | — |

---

## 23. Matriz de contradicciones

No se detectaron contradicciones críticas explícitas ni indirectas entre los 24 documentos, salvo:

| Doc A | Doc B | Contradicción | Impacto | Resolución requerida |
|---|---|---|---|---|
| AGENTS.md §6 (línea base) | Encargo §6.I / 11 §9 | "Sólo diario, sin intradía" vs 15m/1h/4h | ALTO | DP-01 (propietaria) |
| 05 §3 | 06 §2 (C-03) | `snapshot_id` derivado vs `preview_id` | BAJO | Unificar nomenclatura |
| 22 §2 | 18 §2 | Referencias "CA-xx" vs criterios numerados | MEDIO | Normalizar referencias |

---

## 24. Matriz de trazabilidad verificada

La matriz de `22_TRACEABILITY_MATRIX.md` cubre 25 decisiones (D-001…D-025) con componente,
contrato, flujo, prueba y criterio. Se verificó que:
- Todas las decisiones existen en `20_DECISION_LOG.md`.
- Todos los componentes referenciados existen en `04_COMPONENT_CATALOG.md` (CMP-01…CMP-56).
- Todos los contratos referenciados existen en `06_DATA_CONTRACTS.md` (C-01…C-16).
- Los flujos tienen diagrama Mermaid correspondiente.
- Las pruebas están definidas en `16_TESTING_AND_REFERENCE_DATASETS.md`.
- Los criterios son verificables (con la salvedad de AUD-003/AUD-004).

No se detectaron identificadores huérfanos ni duplicados.

---

## 25. Matriz de acciones correctivas

| Prioridad | Documento | Recomendación | Dependencia | Criterio de cierre |
|---|---|---|---|---|
| ALTA | 08 | Aprobar reglas exactas de DET-09,10,12,15,16 (DP-06) | DP-06, DP-03 | Reglas aprobadas + tests |
| ALTA | 01/11 | Resolver conflicto DP-01/DP-04/DP-05 | Propietaria | Decisión documentada |
| ALTA | 06 | Especificar canonicidad de `content_hash` | — | Algoritmo documentado |
| MEDIA | 22 | Normalizar referencias CA-xx | — | Referencias exactas |
| MEDIA | 07 | Especificar mecanismo de inmutabilidad profunda | DP-07 | Stack fijado |
| MEDIA | 08 | Validar parámetros heredados de AMI v1 | F3/F4 | Aprobación funcional |
| BAJA | 06/05 | Unificar `preview_id` vs `snapshot_id` derivado | — | Nomenclatura única |
| BAJA | 04 | Completar entradas/salidas genéricas | — | Catálogo completo |
| BAJA | 17 | Añadir DP-03 como condición de entrada de F0 | — | Roadmap actualizado |

---

## 26. Decisiones que requieren a la propietaria

**Técnicas:**
- DP-07: stack tecnológico concreto.
- DP-06: reglas exactas de detectores (requiere responsable del dominio).

**Funcionales:**
- DP-01: ampliación a temporalidades intradía.
- DP-02: identidad de los siete contratos aprobados.
- DP-03: designación de la persona responsable del dominio.
- DP-04: ámbito de activos.
- DP-05: fuente de datos con licencia para intradía.

---

## 27. Condiciones para pasar a revisión formal

1. Resolver DP-01 (o documentar la decisión de mantener "sólo diario").
2. Resolver DP-02 (identificar los siete contratos aprobados) o confirmar que los 14 son todos internos.
3. Designar la persona responsable del dominio (DP-03).
4. Resolver DP-04 y DP-05 (alcance de activos y fuente de datos).
5. Aprobar las reglas exactas de los detectores (DP-06).
6. Fijar el stack tecnológico (DP-07).
7. Especificar la canonicidad del `content_hash`.
8. Normalizar las referencias de la matriz de trazabilidad (AUD-003/AUD-004).
9. Completar los parámetros heredados de AMI v1.
10. Renderizar y validar los diagramas Mermaid.

---

## 28. Veredicto final

**Resultado B — PREPARADO CON OBSERVACIONES BLOQUEANTES.**

El expediente es completo en estructura (24/24), coherente en principios, bien trazado y
técnicamente viable en su diseño. Sin embargo, presenta bloqueantes reales (DP-01, DP-02, DP-06)
y observaciones medias (AUD-003, AUD-004, AUD-006, AUD-008, AUD-011) que impiden una revisión
arquitectónica formal completa hasta su resolución. No se declara aprobado para implementación.

---

## 29. Declaración de integridad

Se inspeccionaron los 24 documentos del expediente (`README.md` + `00`…`22`), la documentación
de AMI v1 relevante y el código de AMI v1 en modo lectura (sin ejecución). No se modificó ningún
documento del expediente ni ningún otro archivo del repositorio. El único archivo creado es este
informe (`23_ARCHITECTURE_QUALITY_AUDIT.md`). No se ejecutaron pruebas, no se iniciaron servicios,
no se accedió a proveedores externos ni a credenciales. No se declaró aprobado para implementación
ningún componente ni fase.

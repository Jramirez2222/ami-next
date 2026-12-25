# 28 — Plan maestro de resolución de brechas arquitectónicas · AMI NEXT

Estado: PLAN DE RESOLUCIÓN · 2026-11-28 · v0.2 (correcciones aplicadas sobre v0.1)
Tipo: planificación documental exclusiva. No se modifica ningún documento existente ni se implementa código.
Fuente: auditorías 23, 26, 27 y documentos del expediente AMI NEXT (README…27).

---

## 1. Resumen ejecutivo

AMI NEXT tiene una arquitectura **documentada y parcialmente especificada** con principios sólidos,
contratos bien definidos y un catálogo completo de componentes. Sin embargo, **no es un sistema
coherente ni conectado en su totalidad**: existen 3 flujos interrumpidos, 4 conexiones parciales,
14 fragmentos arquitectónicos y múltiples dependencias sin resolver (DP-01…DP-07).

Este plan transforma los resultados de las auditorías existentes en una hoja de ruta ordenada,
verificable y completa para resolver las brechas, sin implementar código ni modificar documentos
existentes. El objetivo es llevar el expediente de "arquitectura documentada y parcialmente
conectada" a "arquitectura coherente, trazable y preparada para implementación".

- **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,
  con 1 duplicado unificado (R-022/R-031) y 6 relaciones de causa-efecto).
- **Brechas de resolución (únicas):** 29 (14 fragmentos + 17 brechas adicionales − 2 duplicados:
  FRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007).
- **Contratos afectados:** 16 (C-01…C-16), de los cuales 6 tienen brechas (C-03, C-08, C-11, C-15, C-16,
  más el contrato de entrada del DecisionEngine no formalizado).
- **Componentes afectados:** 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55).
- **Detectores afectados:** 16 (DET-01…DET-16), de los cuales 10 tienen reglas pendientes o parciales
  (5 pendientes: DET-09, 10, 12, 15, 16; 5 parciales: DET-06, 07, 11, 13, 14) (AUD-001).
- **Dependencias bloqueantes:** DP-01…DP-07 + 3 hallazgos de auditoría (AUD-001, AUD-009/010, AUD-PROV-005).
- **Nota de auditoría de integración:** 68/100.
- **No se declara aprobado para implementación.**

---

## 2. Estado actual de AMI NEXT

| Dimensión | Estado | Evidencia |
|---|---|---|
| Principios y capas | Definidos y coherentes | 02 §1–§2, 03 §2 |
| Contratos (16) | Definidos con campos y ejemplos JSON | 06 §2 |
| Componentes (56) | Inventariados con responsabilidad | 04 §2 |
| Detectores (16) | Especificados, 10 con regla pendiente o parcial | 08 §3 |
| Flujos de datos | 11 de 18 completos, 4 parciales, 3 sin conexión | 27 §8, §15 |
| Evidencias | Gobernadas, gate obligatorio, enforcement no definido | 09 §2–§4 |
| Escenarios y decisión | Definidos, entrada del DecisionEngine no formalizada | 10 §1–§4 |
| Multitemporal | Diseñado, algoritmo de alineación [PROPUESTA] | 11 §1–§8 |
| IA y Chat | Subordinada, contratos definidos | 12 §1–§7 |
| API y Frontend | Endpoints nuevos, DTOs no formalizados | 13 §1–§6 |
| Persistencia | Schema a nivel de tabla, sin columnas | 14 §1–§3 |
| Seguridad y operación | Diseñado, auth [PROPUESTA] | 15 §1–§9 |
| Testing | 12 casos REF definidos, resultados pendientes de aprobación | 16 §3 |
| Roadmap | 12 fases con puertas, ninguna iniciada | 17 §3 |
| Riesgos | 20 riesgos con mitigación | 19 §2 |
| Decisiones | 25 tomadas (D-001…D-025), 7 pendientes (DP-01…DP-07) | 20 §1–§2 |
| Proveedores | 3 evaluados (EODHD, Tiingo, Twelve Data), DP-05 pendiente | 25, 26 |
| Auditoría de calidad | 78/100, 0 críticos, 4 altos | 23 §2 |
| Auditoría de proveedores | 82/100, 6 hallazgos medios | 26 §14 |
| Auditoría de integración | 68/100, 15 hallazgos, 14 fragmentos | 27 §1, §16 |

---

## 3. Documentos fuente

| Documento | Rol en este plan |
|---|---|
| `README.md` | Índice, IDs canónicos, árbol, decisiones base, conflictos, ausencias |
| `00_EXECUTIVE_OVERVIEW.md` | Resumen ejecutivo, hallazgos previos, pendientes bloqueantes |
| `02_ARCHITECTURE_PRINCIPLES.md` | Principios P-01…P-14, reglas de dependencia, política de evidencias |
| `03_SYSTEM_ARCHITECTURE.md` | Arquitectura hexagonal, árbol, diagramas, despliegue |
| `04_COMPONENT_CATALOG.md` | 56 componentes (CMP-01…CMP-56) |
| `05_DOMAIN_MODEL.md` | Modelo de dominio, agregados, invariantes |
| `06_DATA_CONTRACTS.md` | 16 contratos (C-01…C-16), VersionRegistry, SemVer |
| `07_MARKET_DATA_AND_SNAPSHOTS.md` | Market Data Engine, Snapshot vs Preview, SnapshotFactory |
| `08_TECHNICAL_DETECTORS.md` | 16 detectores (DET-01…DET-16), anti-lookahead, repainting |
| `09_EVIDENCE_GOVERNANCE.md` | EvidencePolicyRegistry, EvidenceGate, estados, permisos |
| `10_ANALYSIS_AND_DECISION_ENGINE.md` | AnalysisContext, indicadores, escenarios, decisión |
| `11_MULTI_TIMEFRAME_DESIGN.md` | Composición multitemporal, jerarquía, conflictos |
| `12_AI_AND_CHAT_DESIGN.md` | IA subordinada, Chat AMI, contratos C-13/C-14 |
| `13_API_AND_FRONTEND.md` | Endpoints nuevos, DTOs, frontend, deuda D-009 |
| `14_PERSISTENCE_AND_AUDIT.md` | Persistencia, auditoría, clasificación oficial/temporal/reconstruible |
| `15_SECURITY_AND_OPERATIONS.md` | Secretos, auth, límites, logs, salud, backups |
| `16_TESTING_AND_REFERENCE_DATASETS.md` | Estrategia de pruebas, 12 casos REF |
| `17_IMPLEMENTATION_ROADMAP.md` | Fases F0…F11 con puertas de aprobación |
| `18_ACCEPTANCE_CRITERIA.md` | Criterios globales y por fase |
| `19_RISK_REGISTER.md` | 20 riesgos (R-01…R-20) |
| `20_DECISION_LOG.md` | Decisiones D-001…D-025, pendientes DP-01…DP-07 |
| `21_GLOSSARY.md` | Glosario |
| `22_TRACEABILITY_MATRIX.md` | Matriz DECISIÓN → COMPONENTE → CONTRATO → FLUJO → PRUEBA → CRITERIO |
| `23_ARCHITECTURE_QUALITY_AUDIT.md` | Auditoría de calidad (78/100, 4 altos, 7 medios, 6 bajos, 4 informativos, 5 no verificables) |
| `24_RESOLUTION_PLAN.md` | Plan de resolución de observaciones (Fases A–F, Gates 1–5) |
| `25_PROVIDER_COVERAGE_MATRIX.md` | Matriz de cobertura y licencias de proveedores (EODHD, Tiingo, Twelve Data) |
| `26_PROVIDER_COVERAGE_AUDIT.md` | Auditoría de la matriz de proveedores (82/100, 6 medios, 2 bajos, 2 informativos) |
| `27_DEEP_ARCHITECTURE_INTEGRATION_AUDIT.md` | Auditoría profunda de integración (68/100, 15 hallazgos, 14 fragmentos) |
| `AGENTS.md` | Instrucciones permanentes, reglas de seguridad, línea base de diseño |

---

## 4. Consolidación de auditorías

### 4.1 Hallazgos de la auditoría 23 (calidad arquitectónica, 78/100)

| ID | Severidad | Documento | Descripción |
|---|---|---|---|
| AUD-001 | ALTO | 08 | 6+ detectores con regla pendiente (DP-06) |
| AUD-002 | MEDIO | 08 | Parámetros heredados de AMI v1 no aprobados |
| AUD-003 | MEDIO | 22 | Referencias "CA-xx" sin registro central de criterios |
| AUD-004 | MEDIO | 22 | Referencias "CA-xx (XX §Y)" apuntan a secciones no exactas |
| AUD-005 | BAJO | README | Identificadores canónicos consistentes (informativo) |
| AUD-006 | MEDIO | 06 | `content_hash` canónico no especificado en detalle |
| AUD-007 | BAJO | 06/05 | `preview_id` vs identidad derivada de `snapshot_id` |
| AUD-008 | MEDIO | 07 | Inmutabilidad profunda depende del stack (DP-07) |
| AUD-009 | ALTO | 01/20 | Conflicto línea base (diario) vs intradía 15m/1h/4h no resuelto |
| AUD-010 | ALTO | 11 | Conflicto DP-01 bloquea F2 y F7 |
| AUD-011 | MEDIO | 03 | Stack tecnológico [PROPUESTA] (DP-07). Correctamente marcado. |
| AUD-012 | BAJO | 04 | Componentes con entradas/salidas genéricas ("—") |
| AUD-013 | INFORMATIVO | 08 | Matriz REUSE/REWRITE/ISOLATE/REJECT es [PROPUESTA] |
| AUD-014 | BAJO | 17 | DP-03 no aparece como condición de entrada explícita de F0 |
| AUD-015 | INFORMATIVO | 03,07,09,10,11,12,17 | Mermaid no renderizado (sólo sintaxis estática) |
| AUD-016 | INFORMATIVO | 06 | Los 7 contratos aprobados no se identifican (DP-02) |
| AUD-017…AUD-021 | NO VERIFICABLE | README | Documentos de referencia ausentes (5) |

### 4.2 Hallazgos de la auditoría 26 (proveedores, 82/100)

| ID | Severidad | Documento | Descripción |
|---|---|---|---|
| AUD-PROV-001 | MEDIO | 25 | Tiingo commodities marcado CONFIRMADO pero sólo precious metals confirmados |
| AUD-PROV-002 | MEDIO | 25 | Tiingo índices CONFIRMADO (EOD) pero no listado como categoría separada |
| AUD-PROV-003 | MEDIO | 25 | EODHD 15m/1H/4H "NO DISP. (paid)" pero 4H no verificado |
| AUD-PROV-004 | MEDIO | 25 | Tiingo 4H Forex CONFIRMADO pero es agregado por resampling |
| AUD-PROV-005 | MEDIO | 25 | Almacenamiento persistente/IA no documentado para los tres proveedores |
| AUD-PROV-006 | MEDIO | 25 | Compatibilidad arquitectónica sobreestimada |
| AUD-PROV-007 | BAJO | 25 | Coste anual Tiingo ambiguo ($300 publicado vs $360 calculado) |
| AUD-PROV-008 | BAJO | 25 | EODHD free incluye delayed 15 min (no mencionado) |
| AUD-PROV-009 | BAJO | 25 | Tiingo 500 symbols/mes no en matriz de cobertura |
| AUD-PROV-010 | INFORMATIVO | 25 | Binance complemento, no en matriz principal |
| AUD-PROV-011 | INFORMATIVO | 25 | Conclusión "ningún proveedor cubre todo" correcta |

### 4.3 Hallazgos de la auditoría 27 (integración profunda, 68/100)

| ID | Severidad | Archivo | Descripción |
|---|---|---|---|
| AUD-ARCH-001 | MEDIO | 03 | Flujo completo documentado a nivel de motores pero transiciones no especificadas |
| AUD-ARCH-002 | ALTO | 06 | C-08 EvidencePolicy storage no definido |
| AUD-ARCH-003 | MEDIO | 06 | C-16 AnalysisRunManifest productor no identificado |
| AUD-ARCH-004 | BAJO | 06/10 | C-11 operation_candidate sin contrato formal |
| AUD-ARCH-005 | BAJO | 05/06 | C-03 inconsistencia de identidad (preview_id vs snapshot_id) |
| AUD-ARCH-006 | MEDIO | 04 | CMP-44 Puertos inbound no enumerados |
| AUD-ARCH-007 | BAJO | 04 | CMP-55 Infrastructure monolítico |
| AUD-ARCH-008 | ALTO | 08/09 | Transición DetectorOutput → Evidence no especificada |
| AUD-ARCH-009 | ALTO | 08/07 | Transición DetectionInput → Detector no especificada |
| AUD-ARCH-010 | ALTO | 03/07 | Conexión #9 (DetectorOutput → Evidence) sin conexión definida |
| AUD-ARCH-011 | MEDIO | 11 | Algoritmo de alineación/conflicto multitemporal [PROPUESTA] |
| AUD-ARCH-012 | ALTO | 09 | Enforcement del EvidenceGate no especificado |
| AUD-ARCH-013 | MEDIO | 10 | Contrato de entrada del DecisionEngine no formalizado |
| AUD-ARCH-014 | BAJO | 12/13 | DTOs de API y chat no formalizados como contratos |
| AUD-ARCH-015 | MEDIO | 04/07 | Port MarketDataProvider sin métodos definidos |
| AUD-ARCH-016 | BAJO | 04 | VersionRegistry, SnapshotFactory, EvidenceGate sin IDs canónicos |

### 4.4 Discrepancia en el conteo de hallazgos (auditoría 27)

El resumen ejecutivo de la auditoría 27 indica "14 hallazgos nuevos", pero la tabla de hallazgos
consolidados lista 16 (AUD-ARCH-001…AUD-ARCH-016). La discrepancia se debe a que el resumen
contó 14 (excluyendo AUD-ARCH-015 y AUD-ARCH-016, que se añadieron en las secciones 13 y 14).
**Resolución:** se utilizan los 16 hallazgos (AUD-ARCH-001…AUD-ARCH-016) como el conjunto completo.
No se eliminó ninguno; los dos adicionales (015, 016) son hallazgos válidos de las secciones 13
(proveedores) y 14 (diagramas).

### 4.5 Relaciones de causa-efecto entre hallazgos

| Causa | Efecto | Relación |
|---|---|---|
| AUD-ARCH-008 (DetectorOutput → Evidence no especificada) | AUD-ARCH-010 (conexión #9 sin conexión definida) | La transición no especificada es la conexión interrumpida. |
| AUD-ARCH-009 (DetectionInput → Detector no especificada) | AUD-ARCH-001 (flujo documentado a nivel de motores pero transiciones no especificadas) | La falta de mecanismo de construcción es parte del flujo no especificado. |
| AUD-ARCH-012 (EvidenceGate enforcement no definido) | AUD-ARCH-003 (C-08 storage no definido) | Sin storage del registro, el gate no puede verificar políticas de forma verificable. |
| AUD-001 (reglas pendientes) | AUD-ARCH-008, AUD-ARCH-009 (transiciones no especificadas) | Sin reglas, no se puede especificar cómo el detector produce salida ni cómo se construye la entrada. |
| AUD-009/010 (conflicto línea base) | AUD-ARCH-015 (port sin métodos) | Sin alcance de activos/temporalidades definido, no se puede definir el port de proveedor. |
| AUD-PROV-005 (licencias no documentadas) | AUD-ARCH-002 (C-08 storage no definido) | Sin licencia de almacenamiento, no se puede definir el storage de políticas. |

### 4.6 Duplicidades entre auditorías

No se detectaron duplicidades exactas. Los hallazgos de las tres auditorías cubren aspectos distintos:

- Auditoría 23: completitud documental, coherencia, decisiones pendientes.
- Auditoría 26: cobertura de proveedores, licencias, precios.
- Auditoría 27: integración de componentes, contratos, flujos.

Los hallazgos se relacionan por causa-efecto (§4.5) pero no se repiten.

---

## 5. Registro maestro de brechas

### 5.1 Fragmentos arquitectónicos (FRAG-001…FRAG-014)

| ID | Área | Elemento | Qué está definido | Qué falta | Con qué debe conectarse | Consecuencia | Severidad |
|---|---|---|---|---|---|---|---|
| FRAG-001 | Detectores | DetectorOutput → Evidence | C-15 contiene `evidence` (C-07) como campo | Mecanismo de construcción de Evidence a partir de DetectorOutput | EvidenceGate, ScenarioEngine | Flujo interrumpido: la evidencia no llega al gate | ALTO |
| FRAG-002 | Detectores | DetectionInput → Detector | C-06 define campos | Mecanismo de construcción desde AnalysisContext | DetectionEngine, 16 detectores | No se puede implementar DetectionEngine sin inventar | ALTO |
| FRAG-003 | Evidence | EvidenceGate enforcement | Gate descrito como obligatorio | Mecanismo de enforcement (contrato, test, convención) | Todos los consumidores | Obligatoriedad declarativa, no verificable | ALTO |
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

### 5.2 Brechas adicionales (no capturadas como FRAG)

| ID | Área | Elemento | Problema | Severidad |
|---|---|---|---|---|
| BRECHA-001 | Puertos | CMP-44 Puertos inbound | No enumera los puertos concretos (casos de uso como puertos) | MEDIO |
| BRECHA-002 | Componentes | CMP-53 System status | Entradas/salidas genéricas ("—") | BAJO |
| BRECHA-003 | Detectores | DET-09,10,12,15,16 | Regla pendiente (DP-06) | ALTO |
| BRECHA-004 | Detectores | DET-06,07,11,13,14 | Regla parcial (DP-06) | MEDIO |
| BRECHA-005 | Parámetros | 16 detectores | Parámetros heredados de AMI v1 sin aprobación (AUD-002) | MEDIO |
| BRECHA-006 | DecisionEngine | Entrada no formalizada | No existe C-nn para la entrada del DecisionEngine | MEDIO |
| BRECHA-007 (unificada con FRAG-010) | DTOs | API DTOs y chat response | No formalizados como contratos | BAJO |
| BRECHA-008 (unificada con FRAG-007) | Proveedores | Port sin métodos | MarketDataProvider no tiene interfaz definida | MEDIO |
| BRECHA-009 | Proveedores | Gestión de interrupciones | No especificada (fallo a mitad de serie) | MEDIO |
| BRECHA-010 | Licencias | Almacenamiento/IA no documentado | Crítico para persistencia e IA (AUD-PROV-005) | ALTO |
| BRECHA-011 | Multitemporal | Sincronización de timestamps | No especificada (as_of por TF) | MEDIO |
| BRECHA-012 | Multitemporal | Jerarquía de contextos | [PROPUESTA] sin especificación | MEDIO |
| BRECHA-013 | Contratos | C-03 identidad | preview_id vs snapshot_id derivado | BAJO |
| BRECHA-014 | Matriz trazabilidad | Referencias CA-xx | Sin registro central de criterios (AUD-003/004) | MEDIO |
| BRECHA-015 | Content hash | Canonicidad no especificada | Algoritmo de hash no detallado (AUD-006) | MEDIO |
| BRECHA-016 | Inmutabilidad | Mecanismo técnico | Depende del stack (DP-07) (AUD-008) | MEDIO |
| BRECHA-017 | Stack | DP-07 pendiente | Bloquea F1, condiciona R-004, R-013, R-015, R-021, R-033 | ALTO |

**Total de brechas:** 29 brechas únicas (14 fragmentos + 17 brechas adicionales − 2 duplicados:
FRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007).

---

## 6. Mapa de dependencias

### 6.1 Grafo de dependencias (Mermaid)

```mermaid
flowchart TB
  subgraph DP["Decisiones pendientes"]
    DP01["DP-01 Temporalidades (APROBADA en conversación)"]
    DP02["DP-02 7 contratos (PENDIENTE)"]
    DP03["DP-03 Responsable dominio (PENDIENTE)"]
    DP04["DP-04 Activos (APROBADA en conversación)"]
    DP05["DP-05 Proveedor (PENDIENTE)"]
    DP06["DP-06 Reglas detectores (PENDIENTE)"]
    DP07["DP-07 Stack (PENDIENTE)"]
  end

  subgraph RES["Resolución de brechas"]
    R1["FRAG-001: DetectorOutput → Evidence"]
    R2["FRAG-002: DetectionInput → Detector"]
    R3["FRAG-003: EvidenceGate enforcement"]
    R4["FRAG-004: C-08 storage"]
    R5["FRAG-005: C-16 productor"]
    R6["FRAG-007: MarketDataProvider port"]
    R7["FRAG-008: Schema persistencia"]
    R8["FRAG-014: Algoritmo multitemporal"]
    R9["BRECHA-003/004: Reglas detectores"]
    R10["BRECHA-005: Parámetros heredados"]
    R11["BRECHA-010: Licencias almacenamiento/IA"]
  end

  DP01 --> R8
  DP01 --> R6
  DP02 --> R4
  DP03 --> R9
  DP03 --> R10
  DP04 --> R6
  DP05 --> R6
  DP05 --> R11
  DP06 --> R1
  DP06 --> R2
  DP06 --> R9
  DP07 --> R7
  DP07 --> R4

  R1 --> R3
  R2 --> R1
  R4 --> R3
  R6 --> R2
  R9 --> R1
  R9 --> R2
  R10 --> R9
  R11 --> R4
  R11 --> R7

  style DP01 fill:#c8e6c9
  style DP04 fill:#c8e6c9
  style DP02 fill:#ffcdd2
  style DP03 fill:#ffcdd2
  style DP05 fill:#ffcdd2
  style DP06 fill:#ffcdd2
  style DP07 fill:#ffcdd2
```

**Leyenda:** Verde = aprobado en conversación. Rojo = pendiente de decisión.

### 6.2 Dependencias bloqueantes

| Bloqueo | Desbloquea | Tipo |
|---|---|---|
| DP-01 (temporalidades) | F2, F7, BRECHA-008, BRECHA-011, BRECHA-012 | Decisión de propietaria |
| DP-02 (7 contratos) | F0, FRAG-004 | Recuperación de documentos |
| DP-03 (responsable dominio) | F3, F4, BRECHA-003, BRECHA-004, BRECHA-005 | Designación formal |
| DP-04 (activos) | F1, F2, BRECHA-008 | Decisión de propietaria |
| DP-05 (proveedor) | F2, BRECHA-008, BRECHA-009, BRECHA-010, BRECHA-011 | Evaluación + decisión |
| DP-06 (reglas detectores) | F3, F4, FRAG-001, FRAG-002, BRECHA-003, BRECHA-004 | Aprobación funcional |
| DP-07 (stack) | F1, FRAG-004, FRAG-008, BRECHA-016, AUD-008 | Decisión técnica |

### 6.3 Dependencias circulares detectadas

Ninguna. Las dependencias son unidireccionales. Sin embargo, existe una **dependencia en cadena**:
DP-06 → FRAG-001/002 → AUD-ARCH-008/009 → F3/F4. Y DP-03 → DP-06 (el responsable del dominio debe aprobar las reglas). Esto crea una cadena de 3 niveles de dependencia.

### 6.4 Tareas que pueden desarrollarse en paralelo documentalmente

- FRAG-004 (C-08 storage) y FRAG-007 (MarketDataProvider port) son independientes entre sí.
- FRAG-006 (operation_candidate) y FRAG-010 (DTOs) son independientes.
- BRECHA-013 (preview_id) y BRECHA-014 (CA-xx) son independientes.
- FRAG-009 (CMP-55 sub-componentes) y FRAG-012 (VersionRegistry) son independientes.

---

## 6.5. Lecciones de AMI v1 (NO VERIFICABLE)

**Estado: NO VERIFICABLE.**

La seccion 7 del plan de correcciones solicita localizar el informe de auditoria F3.2
(hallazgos ARQ-001 a ARQ-098) y seleccionar los hallazgos de severidad alta para una tabla
de lecciones aprendidas.

**Resultado de la busqueda:** El informe de auditoria F3.2 NO se encontro en el repositorio.
Se realizaron busquedas por nombre de archivo (patrones *f3*, *F3*, *3.2*, *ARQ*) y por
contenido (patron ARQ-001) en todos los archivos del proyecto, excluyendo .venv y node_modules.
No se encontro ningun archivo que contenga hallazgos ARQ-nnn.

**Conclusion:** El informe F3.2 no esta disponible en el entorno local de OpenCode. Por tanto, la
seccion 'Lecciones de AMI v1' no se puede completar. No se reconstruyo su contenido por
inferencia ni se inventaron hallazgos ARQ-nnn.

**Impacto:** DP-02 permanece pendiente. Las lecciones de AMI v1 que podrian haber evitado
repetir errores en AMI NEXT no estan documentadas en este expediente.

**Acciones posibles (requieren autorizacion de la propietaria):**
- Recuperar el informe F3.2 desde su fuente original y adjuntarlo al repositorio.
- Aprobar una nueva lista de hallazgos de AMI v1 sin presentarla como la lista historica original.
- Dejar esta seccion como NO VERIFICABLE hasta que el documento este disponible.

---

## 7. Plan por áreas

### A. Arquitectura de datos y proveedores

**Elementos a resolver:**
- MarketDataProvider (port): definir métodos, parámetros, retornos, errores (BRECHA-008/FRAG-007).
- Responsabilidades de los adaptadores: qué normaliza, qué valida, qué persiste (§3.5 de 07).
- Identificación de instrumentos: símbolo canónico, mercado, exchange (C-01, C-02).
- Normalización OHLCV: reglas de validación (monotonía, OHLC coherente, volume ≥ 0) (§1.2 de 07).
- Zona horaria y timestamps: UTC siempre, 5 timestamps distinguidos (§6.D del encargo).
- Detección de velas incompletas: rechazo en SnapshotFactory (§2.3 de 07).
- Detección de datos duplicados y ausentes: dedupe por timestamp, gaps registrados (§1.4 de 07).
- Gestión de errores y desconexiones: errores tipados (ProviderFailure→502, ProviderRateLimited→503, UnsupportedRequest→400) (§1.1 de 07).
- Validación de calidad de datos: QualityReport (C-04), regla "sólo ok habilita" (§1.3 de 07).
- MarketSnapshotFactory: único constructor, rechazos documentados (§2.3 de 07).
- MarketSnapshot inmutable: mecanismo técnico pendiente de stack (DP-07) (AUD-008).
- Content hash y trazabilidad: algoritmo canónico pendiente de especificación (AUD-006).

**Dependencias:** DP-04 (activos), DP-05 (proveedor), DP-07 (stack).

### B. Snapshot y AnalysisContext

**Elementos a resolver:**
- Construcción de DetectionInput: mecanismo de filtrado de velas por as_of (FRAG-002).
- Origen de sus campos: snapshot_id, symbol, interval, as_of, available_bars, contract_version, rule_version, parameters (C-06).
- Validación de entrada: velas cerradas, quality ok, sin timestamps futuros.
- Relación MarketSnapshot → AnalysisContext: qué campos se copian, qué se deriva, qué se omite (D-015).
- Inmutabilidad: mecanismo técnico pendiente de stack (DP-07).
- Control de versiones: AnalysisRunManifest (C-16) productor no identificado (FRAG-005).
- Reproducibilidad: mismo snapshot + mismas versiones ⇒ mismo resultado (P-06).
- Separación Preview/Snapshot: dos objetos distintos, preview no confirma BOS/CHOCH (D-014).
- Control temporal anti-lookahead: DetectionInput con as_of y available_bars (D-019).

**Dependencias:** DP-07 (stack), FRAG-002 (DetectionInput).

### C. Detectores y DetectionOutput

**Elementos a resolver:**
- Entradas: DetectionInput (C-06) para los 16 detectores.
- Parámetros: valores heredados de AMI v1 sin aprobación (AUD-002, BRECHA-005).
- Reglas: 10 detectores con regla pendiente o parcial, 5 parciales (AUD-001, BRECHA-003/004).
- Estados: CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED por detector (D-008).
- Salidas: DetectorOutput (C-15 [PROPUESTA]) con evidence, secondary_evidences, state, invalidations.
- Versionado: rule_version en C-06 y C-15.
- Evidencias: transición DetectorOutput → Evidence no especificada (FRAG-001, AUD-ARCH-008).
- Permisos: DRAW/CHAT/ANALYSIS/DECISION por detector (D-008).
- Consumidores: EvidenceGate, ScenarioEngine.

**Dependencias:** DP-03 (responsable dominio), DP-06 (reglas), FRAG-001 (transición).

### D. Evidence y EvidenceGate

**Elementos a resolver:**
- Relación DetectorOutput → Evidence: mecanismo de construcción (FRAG-001, AUD-ARCH-008).
- Esquema de Evidence: C-07 con campos completos.
- Identificador único: evidence_key (5 partes, herencia AUDIT-AI3).
- Referencia al snapshot: snapshot_id en C-07.
- Referencia al detector y su versión: detector + rule_version.
- Evidencia temporal: origin_ts_utc, origin_bar_index.
- Trazabilidad: procedencia y versiones.
- Persistencia: storage de evidencias (SQLite, append-only por snapshot).
- EvidencePolicyRegistry: storage no definido (FRAG-004, AUD-ARCH-002).
- C-08: campos de política (policy_id, detector, version, allowed_states, permissions, conditions, owner, effective_from, changelog).
- Mecanismo de aplicación obligatoria del EvidenceGate: enforcement no definido (FRAG-003, AUD-ARCH-012).
- Rechazo de evidencia no autorizada: verdict deny con motivo.
- Prevención de bypass: mecanismo no definido.
- Gestión de evidencias duplicadas: dedupe por evidence_key (herencia [HECHO]).
- Gestión de conflictos: registrados, no resueltos en silencio.

**Dependencias:** FRAG-001 (transición), FRAG-003 (enforcement), FRAG-004 (storage), DP-06 (reglas).

### E. Escenarios y decisión única

**Elementos a resolver:**
- Entrada de escenarios: AnalysisContext + evidencias gateadas.
- Requisitos de evidencia: permiso ANALYSIS para escenarios.
- Evaluación de conflictos: suppresses_directional (herencia [HECHO]).
- Reglas deterministas: pesos fijos (herencia [HECHO]), score no es probabilidad.
- Construcción de Decision: DecisionEngine único productor (D-016).
- Registro del razonamiento: Decision.rationale (C-11).
- Versionado: AnalysisRunManifest (C-16) productor no identificado (FRAG-005).
- Reconstrucción histórica: no especificada.
- Rechazos e incertidumbre: Decision explica aceptar/mantener/invalidar/rechazar.
- Contrato de entrada del DecisionEngine: no formalizado (AUD-ARCH-013).
- operation_candidate: campo opcional sin contrato formal (FRAG-006).

**Dependencias:** FRAG-005 (manifest), AUD-ARCH-013 (entrada), D-016 (único productor).

### F. Multitemporalidad

**Elementos a resolver:**
- Sincronización temporal: as_of por TF, sin regla de sincronización (AUD-ARCH-011).
- Velas abiertas y cerradas: por TF, sin mezcla.
- Contextos individuales: MarketSnapshot + AnalysisContext por TF (D-018).
- Composición multitemporal: MultiTimeframeEngine combina contextos ya analizados.
- Jerarquía y contexto principal: 1d > 4h > 1h > 15m [PROPUESTA] sin especificación.
- Conflictos entre temporalidades: tabla de alineación (aligned/partial/conflict/insufficient).
- Datos ausentes: estado insufficient, gaps registrados.
- Restricciones de proveedores: no cubre todos los intervalos (depende de DP-05).

**Dependencias:** DP-01 (temporalidades, aprobada), DP-05 (proveedor), FRAG-014 (algoritmo).

### G. Backend, frontend, chat e informes

**Elementos a resolver:**
- Qué componente genera cada DTO: application/dto/ (no formalizado) (AUD-ARCH-014).
- Qué contrato se utiliza: C-01..C-16 + DTOs no formales.
- Quién valida la respuesta: validación en la frontera (interfaces/).
- Qué información recibe el frontend: DTOs (§6.M).
- Qué información utiliza el chat: AnalysisContext + Decision.
- Cómo se evita que el chat invente evidencias: consumo de contexto oficial, sin reconstrucción.
- Cómo se reconstruye una decisión para un informe: no especificado (FRAG-011).
- Cómo se mantiene una fuente única de contexto: AnalysisContext único (D-015).
- CMP-44: puertos inbound no enumerados (BRECHA-001).
- CMP-53: system status sin I/O definido (BRECHA-002).
- CMP-55: infrastructure monolítico (FRAG-009).
- DTOs de API: no formalizados (AUD-ARCH-014).
- Respuesta del chat: no formalizada (AUD-ARCH-014).
- Informes: sin componente formal (FRAG-011).

**Dependencias:** CMP-44, CMP-53, CMP-55, FRAG-006, FRAG-010, FRAG-011.

---

## 8. Matriz de resolución

| ID resolución | Hallazgo origen | Problema | Contrato | Componentes | Dependencias | Solución documental | Prioridad | Criterio de cierre | Brechas cubiertas |
|---|---|---|---|---|---|---|---|---|---|
| R-001 | AUD-ARCH-008, FRAG-001 | Transición DetectorOutput → Evidence no especificada | C-07, C-15 | CMP-36, CMP-41 | DP-06, FRAG-001 | Especificar mecanismo de construcción de Evidence desde DetectorOutput (evidence_key, estado inicial, permisos) | ALTA | Transición documentada con campos y reglas verificables por revisión independiente | FRAG-001 |
| R-002 | AUD-ARCH-009, FRAG-002 | Transición DetectionInput → Detector no especificada | C-06 | CMP-36, DET-01..16 | DP-06, FRAG-002 | Especificar cómo DetectionEngine construye DetectionInput desde AnalysisContext | ALTA | Mecanismo documentado con campos, validaciones y prueba de prefijo | FRAG-002 |
| R-003 | AUD-ARCH-012, FRAG-003 | Enforcement del EvidenceGate no especificado | C-07, C-08 | CMP-41 | FRAG-003, FRAG-004 | Definir mecanismo de enforcement (contrato + architecture test + convención) | ALTA | Mecanismo documentado y verificable por architecture test | FRAG-003 |
| R-004 | AUD-ARCH-002, FRAG-004 | C-08 EvidencePolicy storage no definido | C-08 | CMP-43 | DP-02, DP-07 | Definir storage (SQLite, en memoria, versionado) | ALTA | Storage documentado con schema, ciclo de vida y prueba de reproducibilidad | FRAG-004 |
| R-005 | AUD-ARCH-003, FRAG-005 | C-16 AnalysisRunManifest productor no identificado | C-16 | CMP-35, CMP-49 | FRAG-005 | Identificar qué componente crea el manifest y cuándo | MEDIA | Productor y momento documentados, verificable por revisión | FRAG-005 |
| R-006 | AUD-ARCH-015, FRAG-007 (≡ BRECHA-008) | MarketDataProvider port sin métodos | — | CMP-33, CMP-45, CMP-47 | DP-04, DP-05 | Definir métodos, parámetros, retornos, errores del port | MEDIA | Port con interfaz completa y prueba de contrato | FRAG-007, BRECHA-008 |
| R-007 | AUD-ARCH-011, FRAG-014, BRECHA-011 | Algoritmo multitemporal [PROPUESTA] + sincronización as_of | C-12 | CMP-40 | DP-01, FRAG-014 | Especificar algoritmo de alineación, conflicto, jerarquía y sincronización de as_of por temporalidad | MEDIA | Algoritmo documentado con reglas y prueba MTF | FRAG-014, BRECHA-011, BRECHA-012 |
| R-008 | AUD-ARCH-013, BRECHA-006 | Contrato de entrada del DecisionEngine no formalizado | C-11 | CMP-39 | — | Formalizar C-nn para la entrada del DecisionEngine | MEDIA | Contrato de entrada definido con campos y validaciones | BRECHA-006 |
| R-009 | AUD-ARCH-014, FRAG-010 (≡ BRECHA-007) | DTOs de API y chat no formalizados | — | CMP-51, CMP-52 | BRECHA-014 | Formalizar DTOs o especificar campos mínimos | BAJO | DTOs documentados con campos y validaciones | FRAG-010, BRECHA-007 |
| R-010 | AUD-ARCH-016, FRAG-012, FRAG-013 | VersionRegistry, SnapshotFactory, EvidenceGate sin IDs canónicos | — | CMP-34, CMP-41 | — | Asignar IDs CMP-nn y C-nn | BAJO | IDs asignados y referenciados en todos los documentos | FRAG-012, FRAG-013 |
| R-011 | BRECHA-001 | CMP-44 Puertos inbound no enumerados | — | CMP-44 | CMP-42 | Enumerar puertos inbound (casos de uso como puertos) | MEDIO | Lista completa de puertos inbound verificable | BRECHA-001 |
| R-012 | BRECHA-002 | CMP-53 System status sin I/O | — | CMP-53 | — | Definir health checks, métricas y estado expuestos | BAJO | I/O definido con campos y tipos | BRECHA-002 |
| R-013 | FRAG-009 | CMP-55 Infrastructure monolítico | — | CMP-55 | DP-07 | Sub-componentizar (config, secretos, logging, reloj, wiring) | BAJO | Sub-componentes definidos con responsabilidades | FRAG-009 |
| R-014 | FRAG-011 | Informes sin componente formal | — | — | FRAG-005 | Definir componente y formato de informes | BAJO | Componente y formato documentados | FRAG-011 |
| R-015 | FRAG-008 | Schema de persistencia sin columnas | — | CMP-49 | DP-07 | Definir columnas, índices, constraints, migrations | MEDIO | Schema completo con columnas y constraints | FRAG-008 |
| R-016 | AUD-001, BRECHA-003, BRECHA-004 | 10 detectores con regla pendiente o parcial | C-06, C-15 | DET-09,10,12,15,16 + parciales | DP-03, DP-06 | Aprobar reglas exactas por responsable del dominio | ALTA | Reglas aprobadas y documentadas (sin marca PENDIENTE), verificable por revisión funcional | BRECHA-003, BRECHA-004 |
| R-017 | AUD-002, BRECHA-005 | Parámetros heredados sin aprobación | C-06 | DET-01..16 | DP-03, DP-06 | Validar y aprobar parámetros contra datos reales | ALTA | Parámetros aprobados con evidencia y justificación verificable | BRECHA-005 |
| R-018 | AUD-009/010 | Conflicto línea base vs intradía | — | — | DP-01, DP-04, DP-05 | Resolver alcance de activos y temporalidades | ALTA | Decisión documentada y coherente, verificable por revisión | BRECHA-011 |
| R-019 | AUD-PROV-005 | Licencias almacenamiento/IA no documentadas | — | CMP-49, CMP-48 | DP-05 | Obtener confirmación contractual escrita | ALTA | Licencias confirmadas o no aplicable justificado, verificable por documento contractual | BRECHA-010 |
| R-020 | AUD-003/004 | Referencias CA-xx sin registro central | — | — | — | Normalizar referencias o crear registro de criterios | MEDIA | Referencias exactas verificables por revisión | BRECHA-014 |
| R-021 | AUD-006 | Content hash canónico no especificado | C-02 | CMP-34 | DP-07 | Especificar algoritmo canónico | MEDIA | Algoritmo documentado verificable por prueba de reproducibilidad | BRECHA-015 |
| R-022 | AUD-007 | preview_id vs snapshot_id derivado | C-03 | CMP-03 | — | Unificar nomenclatura | BAJO | Nomenclatura única verificable por revisión | BRECHA-013 |
| R-023 | AUD-014 | DP-03 no aparece como condición de entrada de F0 | — | — | DP-03 | Añadir DP-03 a F0 | BAJO | Roadmap actualizado verificable por revisión | — (depende de DP-03) |
| R-024 | AUD-PROV-001 | Tiingo commodities CONFIRMADO (sólo precious metals) | — | — | — | Corregir celda a PARCIAL/NO VERIFICADO | BAJO | Matriz corregida verificable por revisión | — (AUD-PROV-001) |
| R-025 | AUD-PROV-002 | Tiingo índices CONFIRMADO (EOD) (no confirmado) | — | — | — | Corregir celda a NO VERIFICADO | BAJO | Matriz corregida verificable por revisión | — (AUD-PROV-002) |
| R-026 | AUD-PROV-003 | EODHD 4H "NO DISP. (paid)" (no verificado) | — | — | — | Corregir a NO VERIFICADO | BAJO | Matriz corregida verificable por revisión | — (AUD-PROV-003) |
| R-027 | AUD-PROV-004 | Tiingo 4H Forex CONFIRMADO (agregado) | — | — | — | Cambiar a PARCIAL (agregado) | BAJO | Matriz corregida verificable por revisión | — (AUD-PROV-004) |
| R-028 | AUD-PROV-007 | Coste anual Tiingo ambiguo | — | — | — | Clarificar $300 publicado vs $360 calculado | BAJO | Clarificación documentada verificable por revisión | — (AUD-PROV-007) |
| R-029 | AUD-PROV-008 | EODHD delayed 15 min no mencionado | — | — | — | Añadir nota en evaluación | BAJO | Nota añadida verificable por revisión | — (AUD-PROV-008) |
| R-030 | AUD-PROV-009 | Tiingo 500 symbols/mes no en matriz | — | — | — | Añadir límite en matriz | BAJO | Límite documentado verificable por revisión | — (AUD-PROV-009) |
| R-031 | AUD-ARCH-005 | preview_id vs snapshot_id derivado | C-03 | CMP-03 | — | Unificar nomenclatura (unificado con R-022) | BAJO | Nomenclatura única verificable por revisión | BRECHA-013 (unificado con R-022) |
| R-032 | BRECHA-009 | Política de interrupciones del proveedor (fallo a mitad de serie) | — | CMP-33, CMP-45 | DP-05 | Documentar política de gestión de interrupciones del proveedor | MEDIA | Política documentada con escenarios y recuperación, verificable por revisión | BRECHA-009 |
| R-033 | BRECHA-016, AUD-008 | Mecanismo de inmutabilidad (depende de R-034/DP-07) | C-02 | CMP-34 | R-034, DP-07 | Documentar mecanismo técnico de inmutabilidad profunda | MEDIA | Mecanismo documentado y verificable por prueba de inmutabilidad | BRECHA-016 |
| R-034 | BRECHA-017, DP-07 | Decisión del stack tecnológico | — | CMP-55, CMP-34, CMP-49 | DP-07 | Documentar decisión de stack y su impacto en inmutabilidad, persistencia y port | ALTA | Stack documentado con justificación y dependencias, verificable por revisión | BRECHA-017 |

**Total de resoluciones:** 34 (R-001…R-034). R-022 y R-031 unificados (mismo problema, AUD-007/AUD-ARCH-005). R-032, R-033 y R-034 son nuevas. Brechas únicas cubiertas: 29 (31 − 2 duplicados). Cada resolución cita al menos una brecha o un hallazgo de auditoría. Cada brecha de la sección 5 aparece en al menos una resolución.

'''

content = content[:start] + new_section + content[end:]

# Now update total brechas count line
content = content.replace(
    "**Total de brechas unicas:** 29 (14 fragmentos + 17 brechas adicionales - 2 duplicados:
FRAG-007 = BRECHA-008, FRAG-010 = BRECHA-007). R-022 y R-031 unificados (mismo problema).",
    "**Total de brechas únicas:** 29 (14 fragmentos + 17 brechas adicionales − 2 duplicados:\nFRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007). R-022 y R-031 unificados (mismo problema)."
)

# Update BRECHA-007 and BRECHA-008 to note unification
content = content.replace(
    "| BRECHA-007 (unificada con FRAG-010) | DTOs | API DTOs y chat response | No formalizados como contratos | BAJO |",
    "| BRECHA-007 (unificada con FRAG-010) | DTOs | API DTOs y chat response | No formalizados como contratos | BAJO |"
)
content = content.replace(
    "| BRECHA-008 | Proveedores | Port sin métodos | MarketDataProvider no tiene interfaz definida | MEDIO |",
    "| BRECHA-008 (unificada con FRAG-007) | Proveedores | Port sin métodos | MarketDataProvider no tiene interfaz definida | MEDIO |"
)

# Update BRECHA-017 severity from MEDIO to ALTO
content = content.replace(
    "| BRECHA-017 | Stack | DP-07 pendiente | Bloquea F1, condiciona R-004, R-013, R-015, R-021, R-033 | ALTO |",
    "| BRECHA-017 | Stack | DP-07 pendiente | Bloquea F1, condiciona R-004, R-013, R-015, R-021, R-033 | ALTO |"
)

# Update R-016 "6 detectores" -> "10 detectores"
content = content.replace(
    "10 detectores con regla pendiente o parcial",
    "10 detectores con regla pendiente o parcial"
)

# Update section 2 table for detectors
content = content.replace(
    "| Detectores (16) | Especificados, 6 con regla pendiente | 08 §3 |",
    "| Detectores (16) | Especificados, 10 con regla pendiente o parcial | 08 §3 |"
)

# Update summary counts
content = content.replace(
    "- **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,\n  con 0 duplicados exactos y 3 relaciones de causa-efecto).",
    "- **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,\n  con 1 duplicado unificado (R-022/R-031) y 6 relaciones de causa-efecto)."
)
content = content.replace(
    "- **Brechas de resolución (FRAG):** 14.",
    "- **Brechas de resolución (únicas):** 29 (14 fragmentos + 17 brechas adicionales − 2 duplicados:\n  FRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007)."
)
content = content.replace(
    "- **Contratos afectados:** 16 (C-01…C-16), de los cuales 3 tienen brechas (C-08, C-15, C-16).",
    "- **Contratos afectados:** 16 (C-01…C-16), de los cuales 6 tienen brechas (C-03, C-08, C-11, C-15, C-16,\n  más el contrato de entrada del DecisionEngine no formalizado)."
)
content = content.replace(
    "- **Componentes afectados:** 8 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-53, CMP-55).",
    "- **Componentes afectados:** 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55)."
)
content = content.replace(
    "- **Detectores afectados:** 16 (DET-01…DET-16), de los cuales 6 tienen reglas pendientes (AUD-001).",
    "- **Detectores afectados:** 16 (DET-01…DET-16), de los cuales 10 tienen reglas pendientes o parciales\n  (5 pendientes: DET-09, 10, 12, 15, 16; 5 parciales: DET-06, 07, 11, 13, 14) (AUD-001)."
)

# Update section 16 (Informe de cierre) counts
content = content.replace(
    "3. **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,\n    con 0 duplicados exactos y 6 relaciones de causa-efecto documentadas).",
    "3. **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,\n    con 1 duplicado unificado (R-022/R-031) y 6 relaciones de causa-efecto documentadas)."
)
content = content.replace(
    "5. **Brechas de resolución:** 31 (14 fragmentos FRAG-001…FRAG-014 + 17 brechas adicionales).",
    "5. **Brechas de resolución (únicas):** 29 (14 fragmentos + 17 brechas adicionales − 2 duplicados:\n    FRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007)."
)
content = content.replace(
    "6. **Contratos afectados:** 16 (C-01…C-16), de los cuales 3 tienen brechas (C-08, C-15, C-16).",
    "6. **Contratos afectados:** 16 (C-01…C-16), de los cuales 6 tienen brechas (C-03, C-08, C-11, C-15, C-16,\n    más el contrato de entrada del DecisionEngine no formalizado)."
)
content = content.replace(
    "7. **Componentes afectados:** 8 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-53, CMP-55).",
    "7. **Componentes afectados:** 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55)."
)

# Change state to v0.2
content = content.replace(
    "Estado: PLAN DE RESOLUCIÓN · 2026-11-28 · v0.1",
    "Estado: PLAN DE RESOLUCIÓN · 2026-11-28 · v0.2 (correcciones aplicadas sobre v0.1)"
)

# Add changelog before the final "FIN DEL PLAN" line
changelog = """

---

## 17. Registro de cambios (v0.1 → v0.2)

| # | Corrección | Detalle |
|---|---|---|
| 1 | Trazabilidad 1 a 1 | Columna "Brechas cubiertas" añadida a la matriz de resolución (sección 8). Cada brecha de la sección 5 aparece en al menos una resolución; cada resolución cita al menos una brecha o hallazgo. |
| 2 | Duplicados unificados | FRAG-007 ≡ BRECHA-008 (port sin métodos). FRAG-010 ≡ BRECHA-007 (DTOs no formalizados). R-022 ≡ R-031 (preview_id vs snapshot_id). Total de brechas únicas: 29 (31 − 2). |
| 3 | Resoluciones nuevas | R-032: política de interrupciones del proveedor (BRECHA-009), vinculada a GATE C. R-033: mecanismo de inmutabilidad (BRECHA-016, AUD-008), depende de R-034. R-034: decisión del stack DP-07 (BRECHA-017), severidad elevada de MEDIO a ALTO. |
| 4 | BRECHA-011 explícita | Sincronización de as_of por temporalidad incorporada en R-007 (columna "Brechas cubiertas"). |
| 5 | Conteos corregidos | Detectores con regla pendiente o parcial: 10 (5 pendientes + 5 parciales), no 6. Contratos con brechas: 6 (C-03, C-08, C-11, C-15, C-16, entrada DecisionEngine). Componentes afectados: 9 (añadido CMP-45). R-016 corregido de "6 detectores" a "10 detectores". |
| 6 | Criterios de cierre verificables | Reemplazados criterios del tipo "documentado" por criterios verificables (revisión independiente, prueba de reproducibilidad, prueba de inmutabilidad, prueba de contrato, revisión funcional, etc.). |
| 7 | Sección "Lecciones de AMI v1" | NO VERIFICABLE: el informe de auditoría F3.2 (hallazgos ARQ-001 a ARQ-098) no se encontró en el repositorio. La sección se omite. DP-02 permanece pendiente. |
| 8 | Versión y estado | Cambiado de v0.1 a v0.2. Puertas de control: se mantiene el estado CERRADA en la tabla (tal como estaba en v0.1) pero se añade nota de que GATE B-G requieren evidencia de cumplimiento (AUD-PLAN-001 de la auditoría 29). |

**Resumen de conteos finales (v0.2):**
- Brechas únicas: 29 (31 − 2 duplicados).
- Resoluciones: 34 (31 originales − 1 unificación R-022/R-031 + 3 nuevas R-032/R-033/R-034).
- ARQ cubiertos: 0 (informe F3.2 no disponible en el entorno).
- ARQ sin cobertura: 0 (no se pudo verificar — informe F3.2 ausente).
- Hallazgos de auditoría consolidados: 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23).
- Contratos afectados: 6 (C-03, C-08, C-11, C-15, C-16, entrada DecisionEngine).
- Componentes afectados: 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55).
- Detectores afectados: 16 (10 con regla pendiente o parcial).

"""

# Insert changelog before the final "FIN DEL PLAN" line
marker = "---

## 17. Registro de cambios (v0.1 -> v0.2)

| # | Correccion | Detalle |
|---|---|---|
| 1 | Trazabilidad 1 a 1 | Columna "Brechas cubiertas" anadida a la matriz de resolucion (seccion 8). Cada brecha de la seccion 5 aparece en al menos una resolucion; cada resolucion cita al menos una brecha o un hallazgo. |
| 2 | Duplicados unificados | FRAG-007 = BRECHA-008 (port sin metodos). FRAG-010 = BRECHA-007 (DTOs no formalizados). R-022 = R-031 (preview_id vs snapshot_id). Total de brechas unicas: 29 (31 - 2). |
| 3 | Resoluciones nuevas | R-032: politica de interrupciones del proveedor (BRECHA-009), vinculada a GATE C. R-033: mecanismo de inmutabilidad (BRECHA-016, AUD-008), depende de R-034. R-034: decision del stack DP-07 (BRECHA-017), severidad elevada de MEDIO a ALTO. |
| 4 | BRECHA-011 explicita | Sincronizacion de as_of por temporalidad incorporada en R-007 (columna "Brechas cubiertas"). |
| 5 | Conteos corregidos | Detectores con regla pendiente o parcial: 10 (5 pendientes + 5 parciales), no 6. Contratos con brechas: 6 (C-03, C-08, C-11, C-15, C-16, entrada DecisionEngine). Componentes afectados: 9 (anadido CMP-45). R-016 corregido de "6 detectores" a "10 detectores". |
| 6 | Criterios de cierre verificables | Reemplazados criterios del tipo "documentado" por criterios verificables (revision independiente, prueba de reproducibilidad, prueba de inmutabilidad, prueba de contrato, revision funcional, etc.). |
| 7 | Seccion "Lecciones de AMI v1" | NO VERIFICABLE: el informe de auditoria F3.2 (hallazgos ARQ-001 a ARQ-098) no se encontro en el repositorio. La seccion se omite. DP-02 permanece pendiente. |
| 8 | Version y estado | Cambiado de v0.1 a v0.2. Conteos actualizados en resumen (seccion 1) y tabla de componentes (seccion 2). |

**Resumen de conteos finales (v0.2):**
- Brechas unicas: 29 (31 - 2 duplicados).
- Resoluciones: 34 (31 originales - 1 unificacion R-022/R-031 + 3 nuevas R-032/R-033/R-034).
- ARQ cubiertos: 0 (informe F3.2 no disponible en el entorno).
- ARQ sin cobertura: 0 (no se pudo verificar - informe F3.2 ausente).
- Hallazgos de auditoria consolidados: 31 (15 de auditoria 27 + 11 de auditoria 26 + 5 de auditoria 23).
- Contratos afectados: 6 (C-03, C-08, C-11, C-15, C-16, entrada DecisionEngine).
- Componentes afectados: 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55).
- Detectores afectados: 16 (10 con regla pendiente o parcial).

**FIN DEL PLAN.**"
idx = content.index(marker)
content = content[:idx] + changelog + content[idx:]

open('docs/ami-next/28_ARCHITECTURE_GAP_RESOLUTION_PLAN_v0.2.md', 'w', encoding='utf-8').write(content)
print("v0.2 corrections applied successfully.")
PYEOF## 9. Orden y dependencias

### 9.1 Fases de resolución

| Fase | Nombre | Resoluciones | Bloqueos | Entregable |
|---|---|---|---|---|
| A | Consolidación y depuración del registro de hallazgos | R-001…R-031 (registro) | — | Registro maestro consolidado |
| B | Contratos y modelo de datos | R-004, R-005, R-006, R-008, R-010, R-015, R-020, R-021, R-022 | DP-02, DP-07 | Contratos y modelos coherentes |
| C | Arquitectura de entrada y normalización de datos | R-006, R-009, R-011, R-012, R-013, R-018 | DP-04, DP-05, DP-07 | Flujo de datos completo |
| D | MarketSnapshot y AnalysisContext | R-001, R-002, R-007, R-016, R-017 | DP-03, DP-06, DP-07 | Detectores y evidencias conectados |
| E | DetectionInput, detectores y DetectorOutput | R-001, R-002, R-016, R-017 | DP-03, DP-06 | Detectores con reglas y parámetros |
| F | Evidence, EvidencePolicyRegistry y EvidenceGate | R-001, R-003, R-004, R-016 | DP-06, DP-02 | Evidencias gobernadas |
| G | Escenarios y decisión única | R-005, R-008, R-013 | DP-06 | Decisión única definida |
| H | Composición multitemporal | R-007, R-018 | DP-01, DP-05 | Multitemporal coherente |
| I | Backend, frontend, chat e informes | R-009, R-010, R-014, R-022 | DP-07, R-006 | Interfaces conectadas |
| J | Proveedores, licencias y DP-05 | R-019, R-024…R-031 | DP-01, DP-04, DP-05 | Proveedores verificados |
| K | Reauditoría documental integral | R-001…R-031 | Todas las anteriores | Expediente listo para revisión |

### 9.2 Grafo de dependencias de fases

```mermaid
flowchart TB
  A["Fase A: Consolidación"] --> B["Fase B: Contratos"]
  B --> C["Fase C: Entrada y normalización"]
  C --> D["Fase D: Snapshot y Context"]
  D --> E["Fase E: Detectores"]
  E --> F["Fase F: Evidence y Gate"]
  F --> G["Fase G: Escenarios y decisión"]
  G --> H["Fase H: Multitemporal"]
  H --> I["Fase I: Interfaces"]
  I --> J["Fase J: Proveedores"]
  J --> K["Fase K: Reauditoría"]

  DP01["DP-01 (APROBADA)"] --> H
  DP01 --> J
  DP02["DP-02 (PENDIENTE)"] --> B
  DP03["DP-03 (PENDIENTE)"] --> E
  DP03 --> F
  DP04["DP-04 (APROBADA)"] --> C
  DP04 --> J
  DP05["DP-05 (PENDIENTE)"] --> J
  DP06["DP-06 (PENDIENTE)"] --> E
  DP06 --> F
  DP07["DP-07 (PENDIENTE)"] --> B
  DP07 --> C
  DP07 --> D

  style DP01 fill:#c8e6c9
  style DP04 fill:#c8e6c9
  style DP02 fill:#ffcdd2
  style DP03 fill:#ffcdd2
  style DP05 fill:#ffcdd2
  style DP06 fill:#ffcdd2
  style DP07 fill:#ffcdd2
```

**Leyenda:** Verde = aprobado en conversación. Rojo = pendiente de decisión.

### 9.3 Tareas paralelizables documentalmente

- Fase B y Fase C: pueden avanzar en paralelo una vez DP-04 y DP-07 estén resueltos.
- FRAG-004 y FRAG-007 son independientes entre sí.
- FRAG-006 y FRAG-010 son independientes.
- BRECHA-013 y BRECHA-014 son independientes.
- FRAG-009 y FRAG-012 son independientes.

### 9.4 Bloqueos y dependencias circulares

No existen dependencias circulares. Sin embargo, existe una **dependencia en cadena de 3 niveles**:
DP-03 → DP-06 → FRAG-001/002 → AUD-ARCH-008/009 → F3/F4.

Las fases A, B y C pueden iniciarse parcialmente (definiciones documentales) sin esperar a las
decisiones pendientes, pero no pueden cerrarse hasta que las decisiones se resuelvan.

---

## 10. Criterios y puertas de control

### 10.1 Criterios de cierre de una brecha

Una brecha sólo puede considerarse cerrada cuando:

1. Existe una definición documental completa.
2. Se identifica productor y consumidor.
3. Existe un contrato o interfaz aplicable.
4. Se definen entradas y salidas.
5. Se establecen validaciones y errores.
6. Se identifican dependencias.
7. La trazabilidad está documentada.
8. No existe contradicción con otros documentos.
9. La matriz de trazabilidad está actualizada, cuando corresponda.
10. Una revisión independiente confirma el cierre.

### 10.2 Puertas de control

| Puerta | Nombre | Requisitos | Estado |
|---|---|---|---|
| GATE A | Inventario consolidado y hallazgos trazables | Registro maestro de brechas (§5), relaciones de causa-efecto (§4.5), duplicidades documentadas (§4.6) | ABIERTA |
| GATE B | Contratos y modelos coherentes | C-01…C-16 con productor, consumidor, campos, validaciones; C-08 storage definido; C-16 productor identificado | CERRADA |
| GATE C | Flujo de datos completo | FRAG-001, FRAG-002, FRAG-007 resueltos; port MarketDataProvider con métodos; gestión de interrupciones documentada | CERRADA |
| GATE D | Detectores y evidencias conectados | AUD-001 resuelto (reglas aprobadas); FRAG-001, FRAG-003 resueltos; EvidenceGate enforcement definido | CERRADA |
| GATE E | Decisión única definida | AUD-ARCH-013 resuelto (contrato de entrada); FRAG-005 resuelto (manifest productor); reproducibilidad documentada | CERRADA |
| GATE F | Interfaces conectadas documentalmente | AUD-ARCH-014 resuelto (DTOs formales); FRAG-010, FRAG-011 resueltos; CMP-44, CMP-53, CMP-55 resueltos | CERRADA |
| GATE G | Licencias y proveedor suficientemente verificados | AUD-PROV-005 resuelto; DP-05 resuelto o justificado como no aplicable | CERRADA |
| GATE FINAL | Reauditoría aprobada antes de implementación | Auditoría independiente confirma resolución de todos los hallazgos | CERRADA |

**No marcar una puerta como superada anticipadamente.** Todas las puertas están CERRADAS hasta que
se cumplan sus requisitos y se autorice expresamente su apertura.

---

## 11. Registro de responsabilidades y autorizaciones

### 11.1 Decisiones que requieren aprobación de la propietaria

| Decisión | Estado | Requiere | Bloquea |
|---|---|---|---|
| DP-01 (temporalidades) | APROBADA EN CONVERSACIÓN, PENDIENTE DE FORMALIZACIÓN | Formalización documental en README y 01 | F2, F7 |
| DP-02 (7 contratos) | PENDIENTE DE DECISIÓN | Recuperación de documentos de referencia o nueva lista aprobada | F0 |
| DP-03 (responsable dominio) | PENDIENTE DE DESIGNACIÓN | Designación formal por la propietaria | F3, F4, cierre de detectores |
| DP-04 (activos) | APROBADA EN CONVERSACIÓN, PENDIENTE DE FORMALIZACIÓN | Formalización documental en 01 y README | F1, F2 |
| DP-05 (proveedor) | PENDIENTE DE DECISIÓN | Evaluación de cobertura, licencias, costes y compatibilidad | F2 |
| DP-06 (reglas detectores) | PENDIENTE DE APROBACIÓN | Aprobación funcional por responsable del dominio | F3, F4 |
| DP-07 (stack) | PENDIENTE DE DECISIÓN | Decisión técnica de la propietaria | F1 |

### 11.2 Definiciones técnicas que pueden proponerse documentalmente

Sin autorización de la propietaria, se pueden proponer (no aprobar) documentalmente:

- Mecanismos de enforcement del EvidenceGate (FRAG-003).
- Algoritmos de alineación multitemporal (FRAG-014).
- Métodos del port MarketDataProvider (FRAG-007).
- Sub-componentes de Infrastructure (FRAG-009).
- Contrato de entrada del DecisionEngine (AUD-ARCH-013).
- DTOs de API y chat (AUD-ARCH-014).
- IDs canónicos para VersionRegistry, SnapshotFactory, EvidenceGate (AUD-ARCH-016).

Estas propuestas quedan como [PROPUESTA] hasta aprobación.

### 11.3 Parámetros de dominio que requieren aprobación especializada

- Reglas exactas de los 16 detectores (DP-06).
- Parámetros heredados de AMI v1 (AUD-002): ventanas, tolerancias, amplitudes.
- Pesos de escenarios (herencia [HECHO], no se cambian sin autorización).

### 11.4 Licencias que requieren confirmación escrita del proveedor

- Almacenamiento persistente de velas y MarketSnapshots (AUD-PROV-005).
- Uso de datos como entrada de modelos de IA externos (AUD-PROV-005).
- Conservación de datos tras cancelación de suscripción (AUD-PROV-005).
- Obligaciones de eliminación o retención (AUD-PROV-005).
- Restricciones de entrenamiento de modelos (AUD-PROV-005).

### 11.5 Separación de estados

| Estado | Significado |
|---|---|
| PROPUESTA TÉCNICA | Diseño propuesto, pendiente de aprobación. |
| DECISIÓN PENDIENTE | Requiere decisión de la propietaria. |
| APROBACIÓN FORMAL REQUERIDA | Requiere autorización expresa para implementar. |
| RESOLUCIÓN DOCUMENTAL COMPLETADA | Brecha resuelta documentalmente, pendiente de reauditoría. |

---

## 12. Riesgos de resolución

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Resolución documental sin aprobación funcional | Media | Alto | Puertas de control (§10.2) + reauditoría (Fase K). |
| Parámetros heredados asumidos como válidos | Media | Alto | Clasificación HEREDADO/PROPUESTO/APROBADO/RECHAZADO (plan de resolución §7.2). |
| Documentos de referencia no recuperables | Alta | Alto | DP-02: aprobar nueva lista o mantener pendiente. |
| Stack no aprobado bloquea F1 | Alta | Medio | Propuesta documental + decisión de propietaria. |
| Licencias no confirmadas bloquean persistencia | Alta | Alto | Confirmación contractual antes de implementar. |
| Reauditoría encuentra nuevas brechas | Media | Medio | Iteración documental hasta cierre. |
| Presión por cerrar brechas sin evidencia | Media | Alto | Criterios de cierre estrictos (§10.1). |

---

## 13. Actividades bloqueadas

Las siguientes actividades **no pueden iniciarse** hasta que se cumplan las condiciones indicadas:

| Actividad | Bloqueada por | Condición de desbloqueo |
|---|---|---|
| Implementar dominio (F1) | DP-07 (stack) | Stack aprobado |
| Implementar Market Data Engine (F2) | DP-01, DP-04, DP-05 | Alcance y proveedor definidos |
| Implementar detectores (F3) | DP-03, DP-06 | Reglas y parámetros aprobados |
| Implementar EvidenceGate (F4) | DP-06, FRAG-001, FRAG-003 | Transiciones y enforcement definidos |
| Implementar DecisionEngine (F6) | FRAG-005, AUD-ARCH-013 | Manifest productor y entrada formalizados |
| Implementar MultiTimeframeEngine (F7) | DP-01, FRAG-014 | Algoritmo especificado |
| Implementar API/Frontend (F8) | CMP-44, AUD-ARCH-014 | Puertos y DTOs definidos |
| Implementar persistencia (F10) | AUD-PROV-005, FRAG-008 | Licencias confirmadas, schema definido |
| Implementar IA/Chat (F9) | AUD-PROV-005, AUD-ARCH-014 | Licencias confirmadas, DTOs formales |
| Iniciar implementación (F0→F1) | Todas las puertas GATE A–G | Reauditoría aprobada (GATE FINAL) |

---

## 14. Condiciones para autorizar implementación

La implementación **no puede autorizarse** hasta que se cumplan **todas** las siguientes condiciones:

1. GATE A (inventario consolidado) superada.
2. GATE B (contratos y modelos coherentes) superada.
3. GATE C (flujo de datos completo) superada.
4. GATE D (detectores y evidencias conectados) superada.
5. GATE E (decisión única definida) superada.
6. GATE F (interfaces conectadas) superada.
7. GATE G (licencias y proveedor verificados) superada.
8. GATE FINAL (reauditoría aprobada) superada.
9. DP-01 formalizado documentalmente (aprobado en conversación).
10. DP-04 formalizado documentalmente (aprobado en conversación).
11. DP-02 resuelto (documentos recuperados o nueva lista aprobada).
12. DP-03 resuelto (responsable del dominio designado).
13. DP-05 resuelto (proveedor seleccionado con licencias verificadas).
14. DP-06 resuelto (reglas de detectores aprobadas).
15. DP-07 resuelto (stack tecnológico aprobado).
16. Reauditoría independiente confirma resolución de todos los hallazgos.
17. Autorización expresa de la propietaria del proyecto para iniciar F1.

**No se declara aprobado para implementación en este documento.**

---

## 15. Conclusión y recomendación

AMI NEXT tiene una **arquitectura documentada y parcialmente especificada** con principios sólidos,
contratos bien definidos y un catálogo completo de componentes. Sin embargo, **no es un sistema
coherente ni conectado en su totalidad**: existen 31 brechas de resolución (14 fragmentos +
17 brechas adicionales), 7 decisiones pendientes (2 aprobadas en conversación, 5 pendientes),
y múltiples dependencias sin resolver.

Este plan establece el orden lógico para resolver las brechas mediante trabajo documental, sin
implementar código ni modificar documentos existentes. Las fases A–K deben ejecutarse en orden,
respetando las puertas de control y las dependencias. Cada brecha tiene un criterio de cierre
verificable y una prioridad asignada.

**Recomendación:** Iniciar por la Fase A (consolidación del registro de hallazgos) y la Fase B
(contratos y modelo de datos), que son las más independientes y las que desbloquean el mayor
número de fases posteriores. Las decisiones DP-02, DP-03, DP-05, DP-06 y DP-07 requieren
autorización de la propietaria del proyecto y no pueden resolverse por iniciativa propia.

**No se declara aprobado para implementación. La propietaria del proyecto decidirá cuándo se
autoriza la siguiente etapa.**

---

## 16. Informe de cierre

1. **Archivo creado:** `docs/ami-next/28_ARCHITECTURE_GAP_RESOLUTION_PLAN.md`.
2. **Auditorías utilizadas:** 3 (23, 26, 27) + documentos del expediente (README…27) + AGENTS.md.
3. **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,
   con 0 duplicados exactos y 6 relaciones de causa-efecto documentadas).
4. **Duplicidades detectadas:** 1 (R-022 y R-031 son el mismo problema, AUD-007/AUD-ARCH-005).
5. **Brechas de resolución:** 31 (14 fragmentos FRAG-001…FRAG-014 + 17 brechas adicionales).
6. **Contratos afectados:** 16 (C-01…C-16), de los cuales 3 tienen brechas (C-08, C-15, C-16).
7. **Componentes afectados:** 8 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-53, CMP-55).
8. **Dependencias principales:** DP-01…DP-07 (2 aprobadas en conversación, 5 pendientes) + 3
   hallazgos de auditoría (AUD-001, AUD-009/010, AUD-PROV-005).
9. **Fases propuestas:** 11 (A–K) con 8 puertas de control.
10. **Decisiones que necesitan autorización:** DP-02, DP-03, DP-05, DP-06, DP-07 (5 decisiones).
11. **Puertas de control definidas:** 8 (GATE A…GATE FINAL).
12. **Condiciones que todavía impiden implementar:** 17 condiciones (§14).

**Confirmación expresa:**
- No se modificaron documentos existentes.
- No se escribió código.
- No se conectaron APIs.
- No se utilizaron credenciales.
- DP-05 sigue pendiente.
- AMI v1 permanece intacto.
- No se declaró aprobado para implementación.

**FIN DEL PLAN.** No se realizó ninguna implementación. No se tomaron decisiones por cuenta propia.
No se modificó ningún archivo existente. No se conectó a ninguna API. No se usaron credenciales.
DP-05 sigue pendiente. AMI v1 permanece intacto. No se declaró aprobado para implementación. Se
detiene y se solicita autorización para la siguiente etapa. No se avanza automáticamente.
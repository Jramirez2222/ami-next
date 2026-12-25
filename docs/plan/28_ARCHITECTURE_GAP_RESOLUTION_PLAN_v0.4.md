# 28 — Plan maestro de resolución de brechas arquitectónicas · AMI NEXT

Estado: PLAN DE RESOLUCIÓN · 2026-12-04 · v0.4 (v0.3 con la sección 6.5 completada a partir del informe F3.2 y la matriz §8 restaurada desde la v0.2)

**PROPUESTA DOCUMENTAL V0.4 — PENDIENTE DE REVISIÓN Y APROBACIÓN DE LA PROPIETARIA.**
Tipo: planificación documental exclusiva. No se modifica ningún documento existente ni se implementa código.
Fuente: auditorías 23, 26, 27 y documentos del expediente AMI NEXT (README…27); informe F3.2 de AMI v1 (`docs/ami-v1/F3_2_AUDITORIA_ESTATICA.md`).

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
- **Lecciones de AMI v1 (F3.2):** 25 hallazgos CRÍTICA/ALTA analizados (ARQ-001…ARQ-025):
  11 CUBIERTO, 11 PARCIAL y 3 SIN COBERTURA. Se proponen 14 brechas nuevas
  (BRECHA-018…BRECHA-031) con resoluciones R-035…R-048, no incorporadas al registro maestro.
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
| BRECHA-007 (≡ FRAG-010) | DTOs | API DTOs y chat response | No formalizados como contratos | BAJO |
| BRECHA-008 (≡ FRAG-007) | Proveedores | Port sin métodos | MarketDataProvider no tiene interfaz definida | MEDIO |
| BRECHA-009 | Proveedores | Gestión de interrupciones | No especificada (fallo a mitad de serie) | MEDIO |
| BRECHA-010 | Licencias | Almacenamiento/IA no documentado | Crítico para persistencia e IA (AUD-PROV-005) | ALTO |
| BRECHA-011 | Multitemporal | Sincronización de timestamps | No especificada (as_of por TF) | MEDIO |
| BRECHA-012 | Multitemporal | Jerarquía de contextos | [PROPUESTA] sin especificación | MEDIO |
| BRECHA-013 | Contratos | C-03 identidad | preview_id vs snapshot_id derivado | BAJO |
| BRECHA-014 | Matriz trazabilidad | Referencias CA-xx | Sin registro central de criterios (AUD-003/004) | MEDIO |
| BRECHA-015 | Content hash | Canonicidad no especificada | Algoritmo de hash no detallado (AUD-006) | MEDIO |
| BRECHA-016 | Inmutabilidad | Mecanismo técnico | Depende del stack (DP-07) (AUD-008) | MEDIO |
| BRECHA-017 | Stack | DP-07 pendiente | Bloquea F1 | ALTO |

**Total de brechas:** 29 brechas únicas (14 fragmentos + 17 brechas adicionales − 2 duplicados: FRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007).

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

## 6.5. Lecciones de AMI v1 (F3.2 localizado)

**Estado: ANALIZADO.** La sección deja de ser NO VERIFICABLE porque el informe
F3.2 está localizado en `docs/ami-v1/F3_2_AUDITORIA_ESTATICA.md`. La tabla usa exclusivamente los
25 hallazgos de severidad CRÍTICA o ALTA (ARQ-001…ARQ-025) y cita documentos de AMI NEXT que fueron
leídos antes de clasificarlos. No se inventaron hallazgos, reglas ni evidencias.

**Criterio de estado aplicado:**
- **CUBIERTO:** existe una regla, contrato o criterio de aceptación con ID, verificable por una prueba
  de `16_TESTING_AND_REFERENCE_DATASETS.md` o por un criterio de `18_ACCEPTANCE_CRITERIA.md`.
- **PARCIAL:** AMI NEXT trata el tema, pero sin regla, contrato o prueba que lo verifique, o sólo de
  forma declarativa.
- **SIN COBERTURA:** ningún documento de 00..27 lo trata.

| ARQ | Severidad | Problema en AMI v1 | Qué documento y sección de AMI NEXT lo trata (ID exacto) | Estado | Qué falta |
|---|---|---|---|---|---|
| ARQ-001 | CRÍTICA | El contexto estructurado se construye pero no llega al modelo real; sólo se envían `system`, `user_message` y hasta 8 `evidence_keys`. | 06 §2 C-13; 12 §3 y §5; 16 §1 (AI context) | CUBIERTO | Falta que la prueba de contexto de IA (F9) mida el mensaje que el adaptador envía al proveedor, no solo el contexto gateado. |
| ARQ-002 | CRÍTICA | `_result_from_bars`, función privada, es contrato de facto de API, CSV, informe técnico y Chat. | 03 §5; 06 §2 C-09 y C-11; 18 §2.17 | PARCIAL | Falta criterio y prueba que prohíban construir resultados desde una función privada y exijan contrato público único. |
| ARQ-003 | ALTA | El Chat reimplementa la regla de compra y no consulta `buy_rule` ni `entry_filters`. | 10 §4; 12 §6; 18 §2.17; 16 §6 | CUBIERTO | Nada documental; falta ejecutar el architecture test de productor único de `Decision`. |
| ARQ-004 | ALTA | `/analyze` publica `buy_rule` sin `entry_filters`; el runner de alertas sí exige los tres filtros. | 10 §4; 13 §2; 18 §2.17 | PARCIAL | Falta criterio de paridad de filtros entre superficies y prueba de contrato único de análisis. |
| ARQ-005 | ALTA | `run_scan` y `/volatility` construyen proveedores con `enabled=True` aunque la selección respete `enabled_providers`. | 07 §1.1; 07 §5.9 | PARCIAL | Falta criterio en 18 y caso en 16 que verifiquen la política única de selección de proveedor. |
| ARQ-006 | ALTA | Calidad ausente (`null`) se muestra como `ok` en la interfaz. | 06 §2 C-04; 16 §1 (contract) y §3 REF-07 | CUBIERTO | Nada documental; falta ejecutar el contract test de C-04 y REF-07. |
| ARQ-007 | ALTA | El frontend añade volumen a la regla de compra y produce un tercer veredicto. | 13 §5; 18 §2.4; 16 §6 | CUBIERTO | Nada documental; falta ejecutar el frontend DTO/architecture test. |
| ARQ-008 | ALTA | Anti-lookahead de BOS inconsistente: la ruptura incluye la barra de confirmación. | 08 §5; 18 §2.11 y §2.12; 16 §3 REF-10 y §4 | PARCIAL | DET-03 (08) exige cierre sobre pivote confirmado, pero no que la ruptura sea estrictamente posterior a la confirmación del pivote; REF-10 prueba velas futuras, no ese borde. Falta regla en 08 y un caso de prueba; ver BRECHA-031. |
| ARQ-009 | ALTA | Las tools de IA entregan detectores bloqueados aunque sus descripciones dicen “no disponible”. | 09 §4; 12 §4 y §5; 18 §2.15; 16 §3 REF-12 | CUBIERTO | Nada documental; falta ejecutar REF-12 y las pruebas de bloqueo de IA. |
| ARQ-010 | ALTA | `validate_completion` es tautológica y la visión se anexa después de validar. | 12 §5; 06 §2 C-14 | PARCIAL | Falta validación semántica del texto cualitativo y compuerta de visión antes de publicar. |
| ARQ-011 | ALTA | La visión se ejecuta por defecto para adjuntos aunque el modo se declare determinista. | 12 §1 y §6 (no trata visión); 15 §3 (sólo límites de payload) | SIN COBERTURA | No hay diseño de visión ni regla de activación por modo; proponer BRECHA-022. |
| ARQ-012 | ALTA | El catálogo de evidencias contradice el dibujo: liquidez `draw=True` y `level` sin catálogo. | 09 §3.1 y §4; 18 §2.13 a §2.16; 16 §3 REF-12 | CUBIERTO | Falta un caso de compuerta con evidencia desconocida (REF-12 solo prueba STRUCTURE_V2) y ejecutar las pruebas del gate y de `may_draw`. |
| ARQ-013 | ALTA | BOS/CHOCH crudos expuestos por API y UI pese a `STRUCTURE_V2` bloqueado. | 08 DET-03 y DET-04; 09 §4; 18 §2.15 y §2.16; 16 §3 REF-12 | CUBIERTO | Nada documental; falta ejecutar REF-12 y la prueba de no filtración. |
| ARQ-014 | ALTA | Coexisten cuatro definiciones de tendencia y AI3 sólo concilia tres. | 10 §1 y §6; 05 §6 | PARCIAL | Falta criterio y prueba que impidan una cuarta definición y obliguen a una fuente única. |
| ARQ-015 | ALTA | ATR/MACD y baselines de volumen tienen semánticas incompatibles entre capas. | 10 §2; 06 §2 C-09 | PARCIAL | Falta criterio de semántica única por indicador y casos de prueba de equivalencia. |
| ARQ-016 | ALTA | AMD retorna al alcanzar `max_sweeps` (la rama `> max_sweeps` es inalcanzable) e ignora el `interval` recibido. | 08 DET-11 y DET-14 (mencionan AMD; no corrigen la rama) | SIN COBERTURA | No hay regla ni prueba sobre `max_sweeps`/`interval`; proponer BRECHA-025. |
| ARQ-017 | ALTA | `run_analysis` concentra proveedores, validación, fallback, resumen y serialización en ~224 líneas. | 03 §4 y §5; 06 §2 C-16; 18 §2.5 | PARCIAL | Falta criterio de descomposición del orquestador y prueba de responsabilidades separadas. |
| ARQ-018 | ALTA | `RULES_VERSION` es 1.0.0 en reglas y 1.1.0 en escenarios bajo el mismo batch. | 06 §4; 06 §2 C-16; 18 §2.24; 16 §5 | CUBIERTO | Nada documental; falta ejecutar el regression test de versiones. |
| ARQ-019 | ALTA | `record_signal_alert` y `run_one_cycle` mezclan decisión, SQLite, estado y envío. | 02 §3.7; 03 §2.1 | PARCIAL | Falta criterio y prueba que separen infraestructura de análisis y prohíban efectos en dominio. |
| ARQ-020 | ALTA | Visión y uploads acoplan `Settings`, `httpx`, filesystem y base de datos en la misma unidad. | 02 §3.7; 03 §2.1; 15 §3 | PARCIAL | Falta contrato o puerto de uploads/visión y prueba de desacoplamiento. |
| ARQ-021 | ALTA | `provider_disagreement` sólo genera alerta informativa y `buy_rule` toma `sources[0].value`. | 07 §1.1; 06 §2 C-04 | PARCIAL | Falta regla que bloquee o degrade la decisión ante discrepancia y prueba asociada. |
| ARQ-022 | ALTA | Triple deduplicación de alertas: tabla `alerts`, JSON y `scanner/dedupe.py`. | 14 §6 (alertas legacy fuera de alcance); 15 §9 | SIN COBERTURA | No hay diseño de alertas ni dedupe único; proponer BRECHA-030. |
| ARQ-023 | ALTA | El Chat afirma “CHOCH confirmado” sin validación y con `STRUCTURE_V2` bloqueado. | 09 §4; 12 §6; 18 §2.15; 16 §3 REF-12 | CUBIERTO | Nada documental; falta ejecutar REF-12 y la prueba de cita de evidencia. |
| ARQ-024 | ALTA | El frontend recalcula EMA/RSI/MACD, reglas e invalidaciones con `snapshot_id:null`. | 13 §5; 18 §2.4; 16 §6 | CUBIERTO | Nada documental; falta ejecutar el frontend DTO/architecture test. |
| ARQ-025 | ALTA | `default_rules(settings)` toma umbrales de `Settings` sin capa de política versionada. | 02 §3.1 y P-08; 18 §2.1; 16 §6 | CUBIERTO | Nada documental; falta ejecutar el architecture test de dominio puro. |

**Resumen de la tabla:** 25 filas. **CUBIERTO: 11** (ARQ-001, 003, 006, 007, 009, 012, 013, 018, 023, 024, 025). **PARCIAL: 11** (ARQ-002, 004, 005, 008, 010, 014, 015, 017, 019, 020, 021). **SIN COBERTURA: 3** (ARQ-011, 016, 022).

**Nota sobre las citas:** «18 §2.N» es el criterio N de la sección 2 de 18_ACCEPTANCE_CRITERIA.md, con numeración corrida de 1 a 30 a través de sus subtítulos (por ejemplo, 18 §2.17 es «Existe un único productor de Decision»).

### 6.5.1 Brechas nuevas propuestas a partir de ARQ en PARCIAL o SIN COBERTURA

Las 14 filas PARCIAL o SIN COBERTURA se proponen como brechas nuevas. **No se incorporan al
registro maestro §5 ni a la matriz §8 en esta versión**: quedan como PROPUESTA pendiente de
aprobación de la propietaria. No se renumera ningún ID existente.

| Brecha propuesta | ARQ | Resolución propuesta | Fase propuesta | Motivo |
|---|---|---|---|---|
| BRECHA-018 | ARQ-002 | R-035 | B | Exigir contrato público del núcleo y prohibir que una función privada sea interfaz de facto. |
| BRECHA-019 | ARQ-004 | R-036 | I | Unificar filtros y resultados entre superficies de análisis. |
| BRECHA-020 | ARQ-005 | R-037 | C | Política única de selección de proveedor; prohibir forzar `enabled=True`. |
| BRECHA-021 | ARQ-010 | R-038 | I | Validación semántica y visión dentro de la compuerta de validación. |
| BRECHA-022 | ARQ-011 | R-039 | I | Activar visión sólo en modo IA autorizado, nunca en modo determinista. |
| BRECHA-023 | ARQ-014 | R-040 | E | Fuente única de tendencia y conflicto declarado, sin una cuarta definición. |
| BRECHA-024 | ARQ-015 | R-041 | E | Semántica única de ATR, MACD y baselines de volumen. |
| BRECHA-025 | ARQ-016 | R-042 | E | Corregir la rama de `max_sweeps` y el uso del `interval` en AMD. |
| BRECHA-026 | ARQ-017 | R-043 | B | Descomponer el orquestador y fijar contratos públicos por responsabilidad. |
| BRECHA-027 | ARQ-019 | R-044 | B | Separar infraestructura de análisis y prohibir efectos laterales en dominio. |
| BRECHA-028 | ARQ-020 | R-045 | I | Definir puertos de visión/uploads y desacoplar `Settings`, red, filesystem y base de datos. |
| BRECHA-029 | ARQ-021 | R-046 | C | Hacer que la discrepancia de proveedores bloquee o degrade la decisión. |
| BRECHA-030 | ARQ-022 | R-047 | I | Definir un único mecanismo de deduplicación de alertas, si se confirma que las alertas entran en alcance. |
| BRECHA-031 | ARQ-008 | R-048 | E | Exigir en DET-03 que la ruptura sea estrictamente posterior a la confirmación del pivote y añadir un caso de prueba para ese borde. Fase tentativa, por analogía con BRECHA-025. |

**Conteo de la propuesta:** 14 brechas (BRECHA-018…BRECHA-031) y 14 resoluciones (R-035…R-048).
Si se aprobaran, el plan pasaría de 29 a 43 brechas y de 34 a 48 resoluciones declaradas; estas
cifras no se consolidan en el registro maestro de esta versión.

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
- Reglas: 10 detectores con regla pendiente o parcial: 5 pendientes (DET-09, 10, 12, 15, 16 — BRECHA-003) y 5 parciales (DET-06, 07, 11, 13, 14 — BRECHA-004). La cifra «6» de AUD-001 no cuadra con su propia enumeración (5 concretos + «parcialmente» otros 5); prevalece 10, coherente con la tabla de 08 §3 y con R-016.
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

---

## 9. Orden y dependencias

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

### 10.2 Puertas de control (estados corregidos en v0.3)

| Puerta | Nombre | Requisitos | Resoluciones relacionadas | Evidencia disponible | Evidencia faltante | Decisiones necesarias | Estado |
|---|---|---|---|---|---|---|---|
| GATE A | Inventario consolidado y hallazgos trazables | Registro maestro de brechas (§5), relaciones de causa-efecto (§4.5), duplicidades documentadas (§4.6) | R-001…R-034 (registro) | Registro maestro, relaciones y duplicidades documentadas | Validación independiente de la consolidación | — | ABIERTA |
| GATE B | Contratos y modelos coherentes | C-01…C-16 con productor, consumidor, campos, validaciones; C-08 storage definido; C-16 productor identificado | R-004, R-005, R-010, R-015, R-020, R-021, R-022 | Contratos documentados con campos y ejemplos | C-08 storage, C-16 productor, VersionRegistry, SnapshotFactory, EvidenceGate IDs | DP-02, DP-07 | PENDIENTE DE VALIDACIÓN |
| GATE C | Flujo de datos completo | FRAG-001, FRAG-002, FRAG-007 resueltos; port MarketDataProvider con métodos; gestión de interrupciones documentada | R-001, R-002, R-006, R-032 | Flujo documentado a nivel de motores | FRAG-001, FRAG-002, FRAG-007, R-032 (interrupciones) | DP-04, DP-05 | BLOQUEADA |
| GATE D | Detectores y evidencias conectados | AUD-001 resuelto (reglas aprobadas); FRAG-001, FRAG-003 resueltos; EvidenceGate enforcement definido | R-001, R-002, R-003, R-016, R-017, R-033 | Detectores especificados, restricciones heredadas conservadas | AUD-001, FRAG-001, FRAG-003, R-033 (inmutabilidad) | DP-03, DP-06 | BLOQUEADA |
| GATE E | Decisión única definida | AUD-ARCH-013 resuelto (contrato de entrada); FRAG-005 resuelto (manifest productor); reproducibilidad documentada | R-005, R-008 | Separación evidencia/escenario/decisión documentada | AUD-ARCH-013, FRAG-005 | DP-06 | BLOQUEADA |
| GATE F | Interfaces conectadas documentalmente | AUD-ARCH-014 resuelto (DTOs formales); FRAG-010, FRAG-011 resueltos; CMP-44, CMP-53, CMP-55 resueltos | R-009, R-010, R-011, R-012, R-013, R-014 | Endpoints y frontend documentados | AUD-ARCH-014, FRAG-010, FRAG-011, CMP-44, CMP-53, CMP-55 | DP-07 | BLOQUEADA |
| GATE G | Licencias y proveedor suficientemente verificados | AUD-PROV-005 resuelto; DP-05 resuelto o justificado como no aplicable | R-019, R-024…R-031 | Matriz de proveedores documentada | AUD-PROV-005, DP-05 (confirmación contractual) | DP-05 | BLOQUEADA |
| GATE FINAL | Reauditoría aprobada antes de implementación | Auditoría independiente confirma resolución de todos los hallazgos | R-001…R-034 | Plan de resolución documentado | Reauditoría independiente (Fase K) | Propietaria | BLOQUEADA |

**Regla de estados:** Una puerta solo puede aparecer como CERRADA CON EVIDENCIA cuando se han ejecutado todas las resoluciones obligatorias, sus entregables existen, los criterios de cierre están satisfechos, las decisiones necesarias están aprobadas, se dispone de evidencia verificable y existe una validación documentada. La simple existencia de una fase, una resolución o un criterio de aceptación no equivale a su cumplimiento. La simple definición de una puerta tampoco significa que esté superada.

**No marcar una puerta como superada anticipadamente.** Todas las puertas están en estado ABIERTA, BLOQUEADA o PENDIENTE DE VALIDACIÓN hasta que se cumplan sus requisitos y se autorice expresamente su apertura.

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
coherente ni conectado en su totalidad**: existen 29 brechas únicas de resolución (14 fragmentos +
17 brechas adicionales − 2 duplicados), 7 decisiones de proyecto (2 aprobadas en conversación, 5 pendientes),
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

1. **Archivo creado:** `docs/ami-next/28_ARCHITECTURE_GAP_RESOLUTION_PLAN_v0.4.md` (copia de la v0.3 con la sección 6.5 completada).
2. **Auditorías utilizadas:** 3 (23, 26, 27) + documentos del expediente (README…27) + AGENTS.md + informe F3.2 de AMI v1.
3. **Hallazgos consolidados:** 31 (15 de auditoría 27 + 11 de auditoría 26 + 5 de auditoría 23,
   con 1 duplicado unificado (R-022/R-031) y 6 relaciones de causa-efecto documentadas).
4. **Duplicidades detectadas:** 1 entre resoluciones (R-022 ≡ R-031, AUD-007/AUD-ARCH-005) y 2 entre brechas (FRAG-007 ≡ BRECHA-008, FRAG-010 ≡ BRECHA-007).
5. **Brechas de resolución (únicas):** 29 confirmadas (14 fragmentos + 17 brechas adicionales − 2 duplicados) + 14 brechas propuestas (BRECHA-018…BRECHA-031), no incorporadas al registro maestro.
6. **Contratos afectados:** 16 (C-01…C-16), de los cuales 6 tienen brechas (C-03, C-08, C-11, C-15, C-16, entrada DecisionEngine).
7. **Componentes afectados:** 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55).
8. **Dependencias principales:** DP-01…DP-07 (2 aprobadas en conversación, 5 pendientes) + 3
   hallazgos de auditoría (AUD-001, AUD-009/010, AUD-PROV-005).
9. **Fases propuestas:** 11 (A–K) con 8 puertas de control.
10. **Decisiones que necesitan autorización:** DP-02, DP-03, DP-05, DP-06, DP-07 (5 decisiones).
11. **Puertas de control definidas:** 8 (GATE A…GATE FINAL).
12. **Condiciones que todavía impiden implementar:** 17 condiciones (§14).
13. **Lecciones de AMI v1 (F3.2):** 25 ARQ CRÍTICA/ALTA; 11 CUBIERTO, 11 PARCIAL y 3 SIN COBERTURA; 14 brechas y 14 resoluciones propuestas (BRECHA-018…BRECHA-031, R-035…R-048), pendientes de aprobación.

**Confirmación expresa:**
- No se modificaron documentos existentes.
- No se escribió código.
- No se conectaron APIs.
- No se utilizaron credenciales.
- DP-05 sigue pendiente.
- AMI v1 permanece intacto.
- No se declaró aprobado para implementación.


---

## 17. Registro de cambios (v0.1 -> v0.4)

| # | Corrección | Detalle |
|---|---|---|
| 1 | Trazabilidad 1 a 1 | Columna 'Brechas cubiertas' añadida a la matriz de resolución (sección 8). |
| 2 | Duplicados unificados | FRAG-007 = BRECHA-008. FRAG-010 = BRECHA-007. R-022 = R-031. Brechas únicas: 29. |
| 3 | Resoluciones nuevas | R-032 (BRECHA-009), R-033 (BRECHA-016), R-034 (BRECHA-017, ALTO). |
| 4 | BRECHA-011 explícita | Sincronización de as_of en R-007. |
| 5 | Conteos corregidos | 10 detectores, 6 contratos, 9 componentes. |
| 6 | Criterios verificables | Reemplazados criterios 'documentado' por verificables. |
| 7 | Sección 'Lecciones de AMI v1' | En v0.4 deja de ser NO VERIFICABLE: F3.2 localizado y 25 ARQ CRÍTICA/ALTA analizados. |
| 8 | Versión, estado y puertas | v0.1 -> v0.2 -> v0.3 -> v0.4. GATE B-G cambiados de CERRADA a ABIERTA/BLOQUEADA/PENDIENTE DE VALIDACIÓN. |
| 9 | Solapamiento D/E | Responsabilidades delimitadas. |
| 10 | Dependencias STACK | R-034 vinculada a R-004, R-013, R-015, R-021, R-033. |
| 11 | Auditoría 29 integrada | AUD-PLAN-001 a AUD-PLAN-008 incorporados. |
| 12 | v0.3 -> v0.4 | Sección 6.5 sustituida por tabla de 25 ARQ CRÍTICA/ALTA: 12 CUBIERTO, 10 PARCIAL y 3 SIN COBERTURA. Se proponen 13 brechas (BRECHA-018…BRECHA-030) y 13 resoluciones (R-035…R-047), no incorporadas al registro maestro. |
| 13 | Revisión de la v0.4 | ARQ-008 pasa de CUBIERTO a PARCIAL tras leer DET-03 (08); conteos 11 / 11 / 3; 14 brechas (BRECHA-018…BRECHA-031) y 14 resoluciones (R-035…R-048) propuestas; «VERIFICADO DOCUMENTALMENTE» pasa a «ANALIZADO»; nota sobre la numeración de criterios de 18. |
| 14 | Restauración de la matriz §8 | La matriz de la v0.3 y la v0.4 había vuelto a la forma de la v0.1 (31 filas, 9 columnas, sin R-032 a R-034 ni criterios verificables); se restauró desde la v0.2 (34 filas, 10 columnas), incluida su fila R-016 con 10 detectores. |
| 15 | Revisión pre-software (2026-12-09) | R-016 fijado en 10 (5 pendientes + 5 parciales) en §7.C, coherente con §8 y con 08 §3; corregida la aritmética de resoluciones declaradas; encabezado alineado con la restauración de la matriz; fusionados los antiguos ítems 8 y 9 de este registro. No se modifica ninguna decisión, brecha ni compuerta. |

**Resumen de conteos finales (v0.4):**
- Brechas únicas confirmadas: 29 (31 − 2 duplicados).
- Brechas propuestas: 14 (BRECHA-018…BRECHA-031), no incorporadas.
- Resoluciones declaradas: 34 (31 originales + 3 nuevas: R-032, R-033 y R-034; R-022 y R-031 se conservan como filas unificadas y ambas se cuentan).
- Resoluciones propuestas: 14 (R-035…R-048), no incorporadas.
- ARQ cubiertos: 11.
- ARQ parciales: 11.
- ARQ sin cobertura: 3.
- Total ARQ analizados: 25 (ARQ-001…ARQ-025).
- Hallazgos de auditoría consolidados: 31.
- Contratos afectados: 6 (C-03, C-08, C-11, C-15, C-16, entrada DecisionEngine).
- Componentes afectados: 9 (CMP-33, CMP-36, CMP-41, CMP-42, CMP-43, CMP-44, CMP-45, CMP-53, CMP-55).
- Detectores afectados: 16 (10 con regla pendiente o parcial).
| 16 | Anexo §18 (2026-12-09) | Añadido el anexo de ejecución documental **propuesta** de DP-02 y DP-07, íntegramente marcado `[PROPUESTA — SIN RATIFICAR]`: tabla de 16 estados (todos PENDIENTE), redacción propuesta de R-034 (S1 como stack propuesto) y de ajuste de R-033, borradores D-026/D-027 sin fuerza aprobatoria, cierres condicionados no ejecutados y nota abierta de errata de 30/31. No crea ni presupone ninguna decisión de gobernanza no registrada. No cierra compuertas ni brechas. |
**FIN DEL PLAN.** No se realizó ninguna implementación. No se tomaron decisiones por cuenta propia.
No se modificó ningún archivo existente. No se conectó a ninguna API. No se usaron credenciales.
DP-05 sigue pendiente. AMI v1 permanece intacto. No se declaró aprobado para implementación. Se
detiene y se solicita autorización para la siguiente etapa. No se avanza automáticamente.

---

## 18. Anexo — Ejecución documental propuesta de DP-02 y DP-07 [PROPUESTA — SIN RATIFICAR]

**[PROPUESTA — SIN RATIFICAR]** · 2026-12-09

**Naturaleza del anexo.** Borrador documental de trabajo. **No** crea, **no** cita y **no** presupone
ninguna decisión de gobernanza (GD) que no conste ya en el expediente. **No** ratifica ninguna
decisión. **No** autoriza implementación. **No** cierra compuertas, brechas ni auditorías. Nada de
este anexo tiene efecto hasta ratificación nominal de la propietaria.

**Regla de marca.** Toda fila y toda redacción nueva de este anexo lleva `[PROPUESTA — SIN RATIFICAR]`.
Las filas preexistentes de §8 **no** se modifican; las redacciones propuestas de §18.2 y §18.3 son
sustituciones **sugeridas**, no aplicadas.

### 18.1 Tabla de 16 estados de contrato [PROPUESTA — SIN RATIFICAR]

Los 16 contratos y sus consumidores se toman literalmente de `06_DATA_CONTRACTS.md` §6 (documento
intacto). **Los 16 estados propuestos son PENDIENTE**: ningún contrato se declara aprobado por
aparecer en esta tabla. No se añaden productores, porque §6 no los enumera y no se inventan.

| ID | Contrato | Consumidor principal (06 §6) | Fase | Estado propuesto | Marca |
|---|---|---|---|---|---|
| C-01 | Candle | MarketDataEngine | F2 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-02 | MarketSnapshot | SnapshotEngine | F1 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-03 | MarketPreview | Frontend/chat | F1 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-04 | QualityReport | MarketDataEngine | F2 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-05 | Provenance | MarketDataEngine | F2 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-06 | DetectionInput | DetectionEngine | F3 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-07 | Evidence | DetectionEngine | F4 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-08 | EvidencePolicy | EvidencePolicyRegistry | F4 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-09 | AnalysisContext | AnalysisContextEngine | F5 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-10 | MarketScenario | ScenarioEngine | F6 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-11 | Decision | DecisionEngine | F6 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-12 | MultiTimeframeContext | MultiTimeframeEngine | F7 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-13 | AIAnalysisRequest | application | F9 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-14 | AIAnalysisResponse | interfaces | F9 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-15 | DetectorOutput | DetectionEngine | F3 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| C-16 | AnalysisRunManifest | persistencia | F10 | PENDIENTE | [PROPUESTA — SIN RATIFICAR] |

**Nota sobre `operation_candidate` [PROPUESTA — SIN RATIFICAR]:** no se define ni se modifica ninguna
regla. Se mantiene la nota vigente de `06_DATA_CONTRACTS.md` (línea 234): es un candidato informativo,
no una orden. La regla de no reconstrucción por consumidores no se altera en este anexo.

**Conteo:** 16 filas, 16 IDs únicos, 16 estados PENDIENTE, 0 aprobados.

### 18.2 R-034 — Stack tecnológico [PROPUESTA — SIN RATIFICAR]

La fila R-034 de §8 (línea 571) **permanece como está**. Lo siguiente es la redacción **propuesta**
para su contenido, si se ratificara:

| Elemento | Redacción propuesta | Marca |
|---|---|---|
| Stack propuesto | S1 — Python + SQLite embebida + API ligera. Se cita como **stack PROPUESTO**, no seleccionado. | [PROPUESTA — SIN RATIFICAR] |
| PostgreSQL | **NO SELECCIONADO**. | [PROPUESTA — SIN RATIFICAR] |
| Reescritura en otro lenguaje | **NO SELECCIONADA**. | [PROPUESTA — SIN RATIFICAR] |
| Dependencias declaradas | R-004 (C-08 storage), R-013 (CMP-55), R-015 (schema), R-021 (content hash), R-033 (inmutabilidad). | [PROPUESTA — SIN RATIFICAR] |
| Efecto sobre la decisión | **No autoriza implementación.** DP-07 continúa PENDIENTE hasta ratificación nominal. | [PROPUESTA — SIN RATIFICAR] |

### 18.3 R-033 — Ajuste propuesto a una sola variante [PROPUESTA — SIN RATIFICAR]

La fila R-033 de §8 (línea 570) **permanece como está**. Ajuste **sugerido**:

| Campo | Redacción actual (§8) | Redacción propuesta | Marca |
|---|---|---|---|
| Solución documental | «Documentar mecanismo técnico de inmutabilidad profunda» | «Documentar un **único** mecanismo de inmutabilidad profunda, alineado con el stack propuesto S1; se eliminan las variantes múltiples» | [PROPUESTA — SIN RATIFICAR] |
| Criterio de cierre | «Mecanismo documentado y verificable por prueba de inmutabilidad» | «Mecanismo único documentado y verificable por prueba de inmutabilidad, **condicionado a la ratificación de S1**» | [PROPUESTA — SIN RATIFICAR] |

**Límite explícito [PROPUESTA — SIN RATIFICAR]:** este anexo **no** especifica el mecanismo técnico
concreto (tipos, estructuras, hashing) ni fija parámetros. Eso queda para R-033 una vez ratificado el
stack; inventarlo aquí violaría la regla de no inventar contenido técnico no aprobado.

### 18.4 Entradas D-nn — borrador numerado sin fuerza aprobatoria [PROPUESTA — SIN RATIFICAR]

`20_DECISION_LOG.md` **no se modifica** (permanece en D-001…D-025). Los siguientes números son
**borradores** y no existen en el log:

| ID borrador | Decisión | Contenido propuesto | Estado | Marca |
|---|---|---|---|---|
| D-026 (borrador) | DP-02 — identidad de contratos | Adoptar la tabla de 16 estados de §18.1; los 16 en PENDIENTE. | SIN RATIFICAR | [PROPUESTA — SIN RATIFICAR] |
| D-027 (borrador) | DP-07 — stack tecnológico | Adoptar S1 como stack propuesto; PostgreSQL y reescritura NO SELECCIONADOS; sin autorización de implementación. | SIN RATIFICAR | [PROPUESTA — SIN RATIFICAR] |

**Sin fuerza aprobatoria:** no se registran en el log, no alteran DP-02 ni DP-07 y no pueden citarse
como decisión tomada.

### 18.5 Cierres condicionados — NO ejecutados [PROPUESTA — SIN RATIFICAR]

| Elemento | Criterio que exigiría | Estado actual | Marca |
|---|---|---|---|
| AUD-016 | Identidad de los 7 contratos resuelta (DP-02) | **ABIERTO** — DP-02 PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| AUD-011 | Stack aprobado (DP-07) | **ABIERTO** — DP-07 PENDIENTE | [PROPUESTA — SIN RATIFICAR] |
| AUD-008 | Stack fijado y mecanismo de inmutabilidad definido | **ABIERTO** — depende de DP-07 y R-033 | [PROPUESTA — SIN RATIFICAR] |
| BRECHA-017 | R-034 con stack ratificado | **ABIERTA** — solo hay propuesta | [PROPUESTA — SIN RATIFICAR] |

### 18.6 Nota abierta — errata de los documentos 30 y 31 [PROPUESTA — SIN RATIFICAR]

`30_ARCHITECTURE_PLAN_V03_CONSISTENCY_AUDIT.md` (línea 39) certifica «Resoluciones 34 … ✓ Correcto»
y `31_V03_AUDIT_RESOLUTION_PLAN.md` (línea 28) describe la v0.3 como «34 resoluciones». La matriz §8
real de `28_..._v0.3.md` tiene **31 filas** (R-001…R-031) y su total declarado es 31 (línea 519); no
contiene R-032, R-033 ni R-034.

**Tratamiento:** errata **ABIERTA**. Los documentos 30 y 31 **no se modifican** (requieren
autorización expresa). La v0.4 ya restauró su matriz desde la v0.2 (34 filas, 10 columnas), de modo
que el defecto no afecta a esta versión. Marca: [PROPUESTA — SIN RATIFICAR].

### 18.7 Efecto del anexo [PROPUESTA — SIN RATIFICAR]

| Dimensión | Estado tras este anexo | Marca |
|---|---|---|
| DP-02 | **PENDIENTE** (tabla propuesta, sin ratificar) | [PROPUESTA — SIN RATIFICAR] |
| DP-07 | **PENDIENTE** (stack propuesto, no seleccionado) | [PROPUESTA — SIN RATIFICAR] |
| GATE B | **PENDIENTE DE VALIDACIÓN** | [PROPUESTA — SIN RATIFICAR] |
| GATE A | ABIERTA | [PROPUESTA — SIN RATIFICAR] |
| GATE C–G y FINAL | BLOQUEADAS | [PROPUESTA — SIN RATIFICAR] |
| Fase B | **SIN INICIAR** | [PROPUESTA — SIN RATIFICAR] |
| F1 | **BLOQUEADA** | [PROPUESTA — SIN RATIFICAR] |
| Implementación | **NO AUTORIZADA** | [PROPUESTA — SIN RATIFICAR] |
| `trading_implemented` | `False` | [PROPUESTA — SIN RATIFICAR] |

**Nada de este anexo se considera aprobado hasta ratificación nominal de la propietaria.**

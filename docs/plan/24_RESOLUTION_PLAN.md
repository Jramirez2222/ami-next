# AMI NEXT
# PLAN DE RESOLUCIÓN DE OBSERVACIONES ARQUITECTÓNICAS

**Documento:** Plan de Resolución de Observaciones
**Versión:** 1.0
**Fecha:** 27 de noviembre de 2026
**Proyecto:** AMI NEXT — Artificial Market Intelligence
**Expediente:** `docs/ami-next/`
**Auditoría de origen:** `23_ARCHITECTURE_QUALITY_AUDIT.md`
**Resultado de auditoría:** B — Preparado con observaciones bloqueantes
**Puntuación de referencia:** 78/100
**Estado del plan:** PROPUESTA PARA APROBACIÓN
**Implementación:** NO AUTORIZADA

---

# 1. OBJETIVO

Resolver los cuatro hallazgos de severidad alta identificados en la auditoría arquitectónica de AMI NEXT:

- AUD-001 — Detectores con reglas pendientes de aprobación.
- AUD-002 — Parámetros heredados de AMI v1 no aprobados.
- AUD-009 — Conflicto entre línea base diaria y temporalidades intradía.
- AUD-010 — Bloqueo de las fases de datos y composición multitemporal por el conflicto de la línea base.

El propósito es llevar el expediente desde:

**RESULTADO B — PREPARADO CON OBSERVACIONES BLOQUEANTES**

hasta:

**RESULTADO C — LISTO PARA REVISIÓN ARQUITECTÓNICA FORMAL**

La resolución se realizará mediante decisiones documentadas, especificaciones funcionales, validación técnica y una nueva auditoría.

No se implementará todavía el sistema.

# 2. DIAGNÓSTICO GENERAL

Los cuatro hallazgos se agrupan en dos problemas principales.

| Grupo | Hallazgos | Causa raíz |
|---|---|---|
| Definición técnica de detectores | AUD-001 y AUD-002 | Reglas y parámetros de análisis sin aprobación para AMI NEXT |
| Alcance de mercado y temporalidades | AUD-009 y AUD-010 | Incompatibilidad entre la línea base diaria y el diseño intradía |

Esta agrupación evitará realizar correcciones duplicadas.

AUD-009 y AUD-010 deberán resolverse mediante una misma decisión de alcance, aunque cada hallazgo conservará su identificador y su criterio de cierre.

# 3. REGLAS OBLIGATORIAS DE RESOLUCIÓN

1. No se inventarán reglas de análisis técnico.
2. No se asumirán como válidos los parámetros de AMI v1.
3. No se elegirán mercados o temporalidades sin aprobación.
4. No se seleccionará un proveedor de datos intradía sin comprobar sus condiciones de licencia.
5. No se cerrará ningún detector sin aprobación funcional.
6. No se utilizarán datos sintéticos como sustituto de validación histórica real.
7. No se modificará el AMI v1.
8. No se crearán módulos funcionales ni se implementará código.
9. No se iniciarán F1–F11 automáticamente.
10. Toda decisión deberá quedar registrada y trazada.

# 4. FASE DE RESOLUCIÓN A — ALCANCE DEL MERCADO

**Hallazgos afectados:** AUD-009 y AUD-010.
**Pendientes relacionados:** DP-01, DP-04 y DP-05.
**Prioridad:** Máxima.

## 4.1 Problema

La línea base de `AGENTS.md`, sección 6, establece:

- Acciones y ETF de Estados Unidos.
- Datos gratuitos y diarios.
- Sin análisis intradía.
- Sin suscripciones de pago.
- Exclusión del mercado peruano.

Sin embargo, el diseño solicitado para AMI NEXT contempla:

- 15 minutos.
- 1 hora.
- 4 horas.
- 1 día.

Además, el ámbito de activos y la fuente de datos intradía permanecen pendientes.

No se puede cerrar la arquitectura de adquisición de datos y análisis multitemporal mientras esta contradicción continúe.

## 4.2 Decisión DP-01 — Temporalidades

Se deben evaluar dos alternativas.

**Alternativa A: mantener la línea base diaria.**

- AMI NEXT analizará únicamente velas diarias.
- Se retirarán 15m, 1h y 4h del alcance inicial.
- El diseño multitemporal intradía se aplazará.
- Los documentos de datos, visión y roadmap se ajustarán a esta decisión.

**Alternativa B: aprobar temporalidades intradía.**

- AMI NEXT podrá analizar 15m, 1h y 4h, además de 1D.
- Se actualizará formalmente la línea base.
- Será obligatorio identificar una fuente de datos gratuita y con licencia apropiada.
- Se deberán documentar disponibilidad histórica, límites, calidad y cobertura.

La Alternativa B no se considerará viable únicamente por encontrar una API gratuita.

También se deberá verificar que sus condiciones de uso permitan la utilización prevista y que sus datos cubran las temporalidades requeridas.

**Responsable de aprobación:** propietaria del proyecto.

## 4.3 Decisión DP-04 — Universo de activos

Debe establecerse el universo inicial que AMI NEXT podrá analizar.

Se deberán decidir expresamente:

- Acciones estadounidenses.
- ETF estadounidenses.
- Criptomonedas.
- Otros instrumentos, si fueran necesarios.

La línea base actual y el universo de AMI v1 no deben mezclarse automáticamente.

El hecho de que AMI v1 opere con criptomonedas y acciones no autoriza a incorporarlas al nuevo sistema.

**Criterio de aceptación:** existe una lista explícita de clases de activos y símbolos o criterios de inclusión, debidamente aprobada.

## 4.4 Decisión DP-05 — Fuente de datos

Esta decisión depende del resultado de DP-01 y DP-04.

Si se aprueba intradía, se realizará una evaluación comparativa de proveedores.

Cada proveedor deberá evaluarse según:

| Criterio | Verificación exigida |
|---|---|
| Licencia | Permite el uso previsto |
| Coste | Gratuito dentro del alcance autorizado |
| Temporalidades | Soporta las temporalidades aprobadas |
| Cobertura | Incluye el universo de activos elegido |
| Histórico | Proporciona histórico suficiente |
| Frecuencia | Permite obtener datos con la periodicidad requerida |
| Límites | Expone sus cuotas y restricciones |
| Calidad | Permite verificar integridad y timestamps |
| Continuidad | Riesgo de cambios o pérdida de disponibilidad |
| Términos | No contiene restricciones incompatibles con el proyecto |

No se elegirá un proveedor hasta disponer de evidencia documental suficiente.

## 4.5 Entregables de esta fase

- Decisión aprobada de temporalidades.
- Decisión aprobada del universo de activos.
- Evaluación de fuentes de datos.
- Fuente seleccionada o declaración de que la decisión sigue bloqueada.
- Línea base actualizada, si corresponde.
- Documentación coherente de la arquitectura multitemporal.

## 4.6 Documentos afectados

- `01_VISION_AND_SCOPE.md`
- `07_MARKET_DATA_AND_SNAPSHOTS.md`
- `11_MULTI_TIMEFRAME_DESIGN.md`
- `17_IMPLEMENTATION_ROADMAP.md`
- `20_DECISION_LOG.md`
- `README.md`

## 4.7 Criterios de cierre de AUD-009 y AUD-010

Ambos hallazgos podrán cerrarse cuando:

1. DP-01 esté aprobado.
2. DP-04 esté aprobado.
3. DP-05 esté aprobado cuando corresponda al alcance elegido.
4. La línea base no contradiga la visión.
5. Los documentos afectados reflejen la misma decisión.
6. Las fases bloqueadas tengan sus dependencias actualizadas.
7. El diseño multitemporal corresponda al alcance aprobado.

Si se mantiene solamente el análisis diario, se ajustará el alcance.

Si se aprueba intradía, se deberá identificar y validar la fuente apropiada.

# 5. FASE DE RESOLUCIÓN B — CIERRE DE LA BASE CONTRACTUAL

**Pendiente afectado:** DP-02.
**Prioridad:** Alta.
**Dependencia:** disponibilidad de los documentos de referencia.

## 5.1 Problema

La auditoría no pudo verificar los siete contratos aprobados inicialmente porque no encontró dentro del repositorio los documentos de referencia:

- AMI NEXT Architecture Master v1.0.
- Addendum de Corrección Arquitectónica v1.1.
- AMI NEXT — Decisiones de Arquitectura y Alcance v1.0.
- Informe F3.2.
- Evaluación técnica del Addendum.

Esto impide demostrar documentalmente cuáles son los siete contratos originalmente aprobados.

## 5.2 Actividades

1. Recuperar los documentos originales desde sus fuentes disponibles.
2. Comprobar sus versiones.
3. Extraer la lista exacta de los siete contratos.
4. Comparar esa lista con C-01 a C-16.
5. Identificar coincidencias y diferencias.
6. Registrar los siete contratos como un conjunto interno aprobado.
7. Mantener los contratos adicionales sujetos a su justificación arquitectónica.
8. Registrar la procedencia documental de cada decisión.

No se debe reconstruir la identidad de los siete contratos a partir de suposiciones o de nombres parecidos.

## 5.3 Clasificación contractual

El expediente deberá distinguir:

- Contratos mínimos inicialmente aprobados.
- Contratos adicionales de AMI NEXT.
- Contratos internos.
- Contratos públicos, si posteriormente se autorizan.
- Contratos legados de AMI v1, que permanecen congelados como referencia.

## 5.4 Entregables

- Inventario de los siete contratos originales.
- Matriz de correspondencia con C-01…C-16.
- Justificación de contratos adicionales.
- Registro de procedencia.
- Decisión DP-02 formalizada.

## 5.5 Criterio de cierre

DP-02 queda cerrado cuando los siete contratos hayan sido identificados mediante documentación verificable y la clasificación sea coherente con el expediente.

Si no se recuperan los documentos originales, la propietaria deberá decidir si aprueba expresamente una nueva lista, sin presentarla como si fuera la lista histórica original.

# 6. FASE DE RESOLUCIÓN C — REGLAS FUNCIONALES DE LOS DETECTORES

**Hallazgo afectado:** AUD-001.
**Pendiente relacionado:** DP-06.
**Dependencia:** DP-03.
**Prioridad:** Máxima.

## 6.1 Problema

La arquitectura identifica 16 detectores, pero no todos tienen reglas funcionales completas y aprobadas.

El informe señala como pendientes totales:

- DET-09 — Order Blocks.
- DET-10 — Imbalances.
- DET-12 — Retrocesos.
- DET-15 — Soportes y resistencias.
- DET-16 — Zonas de interés.

Y especificaciones parciales en:

- DET-06.
- DET-07.
- DET-11.
- DET-13.
- DET-14.

Los demás detectores también deberán pasar por una comprobación de completitud y aprobación.

## 6.2 Paso previo: resolver DP-03

Debe designarse una persona responsable del dominio que pueda aprobar las reglas funcionales y los resultados esperados.

Sus funciones serán:

- Aprobar definiciones funcionales.
- Resolver ambigüedades de los detectores.
- Aprobar parámetros.
- Revisar casos históricos.
- Aprobar resultados esperados.
- Autorizar el cierre funcional de cada detector.

El revisor técnico comprobará que las especificaciones sean implementables y verificables.

La revisión técnica no sustituye la aprobación funcional.

Mientras no exista designación formal, los detectores no podrán declararse cerrados.

## 6.3 Ficha obligatoria de cada detector

Cada uno de los 16 detectores tendrá una ficha independiente con:

| Campo | Contenido requerido |
|---|---|
| Identidad | ID y nombre |
| Objetivo | Qué comportamiento identifica |
| Definición | Qué significa el patrón |
| Entrada | Datos y contratos requeridos |
| Parámetros | Valores, unidades y rangos |
| Algoritmo | Reglas exactas de identificación |
| Confirmación | Condiciones que validan el patrón |
| Tiempo | Momento en que queda confirmado |
| Invalidación | Condiciones que lo invalidan |
| Exclusiones | Situaciones en las que no debe detectarse |
| Datos insuficientes | Comportamiento esperado |
| Evidencia | Resultado producido |
| Política | Estado y permisos |
| Temporalidad | Dónde es aplicable |
| Limitaciones | Restricciones conocidas |
| Pruebas | Casos positivos y negativos |
| Referencias | Casos históricos y sintéticos |
| Aprobación | Responsable funcional y revisor técnico |

## 6.4 Reglas de diseño obligatorias

Cada detector deberá:

1. Tener una sola ubicación lógica en `domain/`.
2. Recibir información temporalmente válida.
3. No utilizar información futura.
4. Distinguir detección de confirmación.
5. Distinguir confirmación de invalidación.
6. Producir evidencias identificables.
7. Respetar EvidencePolicyRegistry.
8. Contemplar resultados negativos.
9. Definir qué hacer con información insuficiente.
10. Tener pruebas reproducibles.

No se introducirán reglas nuevas sin aprobación del responsable del dominio.

## 6.5 Validación de casos

Se utilizarán:

- Fixtures sintéticos etiquetados con `is_simulated=True`.
- Datos históricos reales con procedencia identificada.

Los sintéticos podrán utilizarse para estudiar el comportamiento determinista.

Los datos reales servirán para contrastar los resultados frente a condiciones históricas de mercado.

Ambos conjuntos deberán mantenerse claramente diferenciados.

## 6.6 Entregables

- 16 fichas de detectores.
- Matriz de reglas.
- Matriz de parámetros.
- Casos positivos y negativos.
- Casos de referencia.
- Aprobaciones funcionales.
- Revisión técnica.
- Registro de limitaciones.

## 6.7 Criterio de cierre de AUD-001

Cada uno de los 16 detectores debe tener reglas completas y aprobadas.

No podrá permanecer una etiqueta como:

`REGLA PENDIENTE DE APROBACIÓN (DP-06)`

La aprobación deberá ser verificable.

AUD-001 no se cerrará por el simple hecho de haber rellenado las fichas.

# 7. FASE DE RESOLUCIÓN D — VALIDACIÓN DE PARÁMETROS HEREDADOS

**Hallazgo afectado:** AUD-002.
**Pendientes relacionados:** DP-03 y DP-06.
**Dependencia:** especificaciones funcionales de los detectores.

## 7.1 Problema

El expediente registra parámetros del AMI v1 como hechos observados, pero aún no han sido aprobados para AMI NEXT.

Ejemplos documentados:

| Parámetro heredado | Valor de referencia |
|---|---:|
| Ventana de pivote | 3 |
| Extremo estricto | 5 velas a cada lado |
| Amplitud mínima | 2.0 |
| Impulso ATR14 | 1.5 × ATR |
| Tolerancia de extremos iguales | Pendiente de validar |
| Separación mínima FVG | Pendiente de validar |

Estos valores describen referencias observadas en el sistema actual.

No deben tratarse como valores predeterminados oficiales de AMI NEXT.

## 7.2 Clasificación obligatoria

Cada parámetro deberá clasificarse como:

- HEREDADO: identificado en AMI v1.
- PROPUESTO: recomendado para AMI NEXT, sin aprobación.
- APROBADO: autorizado formalmente para AMI NEXT.
- RECHAZADO: descartado.
- PENDIENTE: requiere investigación o aprobación.

## 7.3 Procedimiento de validación

Para cada parámetro:

1. Identificar el detector al que pertenece.
2. Registrar su valor observado en AMI v1.
3. Identificar su unidad.
4. Comprobar su significado funcional.
5. Estudiar su efecto en los resultados.
6. Contrastar su comportamiento con datos históricos reales.
7. Analizar falsos positivos y falsos negativos.
8. Proponer alternativas cuando sea necesario.
9. Presentar resultados al responsable del dominio.
10. Registrar su aprobación o rechazo.

No se aprobará un parámetro solo porque produzca resultados visualmente atractivos.

Tampoco se modificará un parámetro únicamente para aumentar el número de detecciones.

## 7.4 Registro de parámetros

La matriz deberá contener:

| Campo | Descripción |
|---|---|
| ID | Identificador único |
| Detector | Detector propietario |
| Parámetro | Nombre |
| Valor heredado | Valor observado |
| Valor propuesto | Valor evaluado |
| Unidad | Unidad correspondiente |
| Rango permitido | Límites |
| Justificación | Razón técnica |
| Evidencia | Casos utilizados |
| Efecto | Consecuencia observada |
| Estado | HEREDADO / PROPUESTO / APROBADO / RECHAZADO |
| Aprobador | Responsable del dominio |
| Versión | Versión de regla asociada |

## 7.5 Criterio de cierre de AUD-002

Todos los parámetros que afecten el comportamiento de los detectores deberán tener:

- Valor definido.
- Unidad.
- Justificación.
- Condiciones de aplicación.
- Evidencia de validación.
- Caso de prueba.
- Versión.
- Aprobación.

No quedarán parámetros utilizados como valores oficiales únicamente por herencia de AMI v1.

# 8. FASE DE RESOLUCIÓN E — ACTUALIZACIÓN DOCUMENTAL

Una vez aprobadas las decisiones y las especificaciones, se actualizará el expediente de AMI NEXT.

La actualización será documental.

| Documento | Corrección necesaria |
|---|---|
| README.md | Actualizar decisiones y estados |
| 01_VISION_AND_SCOPE.md | Fijar activos y temporalidades |
| 07_MARKET_DATA_AND_SNAPSHOTS.md | Ajustar fuentes, datos y requisitos |
| 08_TECHNICAL_DETECTORS.md | Completar reglas y parámetros |
| 11_MULTI_TIMEFRAME_DESIGN.md | Reflejar el alcance temporal aprobado |
| 16_TESTING_AND_REFERENCE_DATASETS.md | Incorporar criterios y aprobaciones |
| 17_IMPLEMENTATION_ROADMAP.md | Actualizar dependencias y bloqueos |
| 18_ACCEPTANCE_CRITERIA.md | Ajustar criterios verificables |
| 19_RISK_REGISTER.md | Actualizar riesgos resueltos y abiertos |
| 20_DECISION_LOG.md | Registrar las decisiones aprobadas |
| 22_TRACEABILITY_MATRIX.md | Actualizar relaciones y evidencias |

El resto de los documentos se modificará únicamente cuando exista una dependencia demostrada.

No se harán cambios cosméticos ni reescrituras generales innecesarias.

# 9. FASE DE RESOLUCIÓN F — SEGUNDA AUDITORÍA

Después de actualizar la documentación se realizará una segunda auditoría independiente.

La auditoría deberá verificar los cuatro hallazgos originales.

| Hallazgo | Condición de cierre |
|---|---|
| AUD-001 | 16 detectores con especificaciones completas y aprobadas |
| AUD-002 | Parámetros con valores, justificaciones y aprobaciones |
| AUD-009 | Universo de activos y temporalidades aprobados |
| AUD-010 | Diseño multitemporal coherente con la línea base |

También se deberán comprobar:

- DP-01.
- DP-02.
- DP-03.
- DP-04.
- DP-05.
- DP-06.
- DP-07.

La auditoría deberá conservar los identificadores originales para permitir comparar el resultado anterior con el nuevo.

No se considerará cerrado un hallazgo por haber editado el documento correspondiente.

Debe existir evidencia suficiente de que el problema ha sido resuelto.

# 10. SECUENCIA Y DEPENDENCIAS

La resolución se realizará en el siguiente orden:

**Paso 1. Recuperación de fuentes documentales**

Necesaria para DP-02 y para establecer la trazabilidad de las decisiones.

**Paso 2. Decisión sobre el universo de mercado y temporalidades**

Resolver DP-01, DP-04 y DP-05.

Cerrar conjuntamente AUD-009 y AUD-010.

**Paso 3. Designación del responsable del dominio**

Resolver DP-03.

**Paso 4. Especificación de los 16 detectores**

Resolver DP-06.

**Paso 5. Validación de parámetros**

Resolver AUD-001 y AUD-002.

**Paso 6. Cierre del stack tecnológico**

Resolver DP-07 una vez fijados los requisitos de mercado y arquitectura.

**Paso 7. Actualización documental**

Corregir exclusivamente los documentos afectados.

**Paso 8. Segunda auditoría**

Comprobar cada criterio de cierre.

**Paso 9. Revisión arquitectónica formal**

Solicitar aprobación de la propietaria del proyecto.

# 11. PUERTAS DE APROBACIÓN

## GATE 1 — Alcance aprobado

Requisitos:

- Activos definidos.
- Temporalidades definidas.
- Fuente de datos identificada cuando corresponda.
- Línea base coherente.

Sin este gate no podrá cerrarse el diseño de datos intradía ni el diseño multitemporal que dependa de él.

## GATE 2 — Dominio aprobado

Requisitos:

- Responsable del dominio designado.
- Reglas de los detectores aprobadas.
- Parámetros aprobados.
- Condiciones de confirmación e invalidación documentadas.

Sin este gate ningún detector podrá declararse cerrado.

## GATE 3 — Expediente actualizado

Requisitos:

- Documentación corregida.
- Contratos trazables.
- Riesgos actualizados.
- Decisiones registradas.
- Matriz de trazabilidad coherente.

## GATE 4 — Auditoría superada

Requisitos:

- AUD-001 cerrado.
- AUD-002 cerrado.
- AUD-009 cerrado.
- AUD-010 cerrado.
- Pendientes bloqueantes resueltos.
- Sin contradicciones críticas abiertas.

## GATE 5 — Aprobación formal

La propietaria del proyecto revisará el expediente y decidirá si se encuentra listo para la siguiente etapa.

La aprobación de este gate no autoriza automáticamente la implementación.

La implementación requerirá una autorización posterior, expresa y delimitada por fase.

# 12. CRITERIOS DE ÉXITO

El plan se considerará completado cuando:

1. Los cuatro hallazgos altos estén resueltos con evidencia.
2. Los siete pendientes estén resueltos o formalmente clasificados según corresponda.
3. Las reglas de los 16 detectores estén completas.
4. Los parámetros estén documentados y aprobados.
5. Los activos y temporalidades estén definidos.
6. La fuente de datos sea compatible con el alcance aprobado.
7. Los contratos tengan procedencia comprobable.
8. Los documentos afectados sean coherentes.
9. La segunda auditoría confirme la resolución.
10. La propietaria pueda aprobar conscientemente el expediente.

# 13. ACTIVIDADES EXPRESAMENTE FUERA DEL PLAN

No están incluidas en este plan:

- Programar detectores.
- Construir el Market Data Engine.
- Crear SnapshotFactory.
- Crear EvidenceGate en código.
- Crear contratos Python.
- Crear el backend.
- Crear el frontend.
- Integrar proveedores.
- Conectar APIs.
- Ejecutar pruebas funcionales.
- Crear bases de datos.
- Migrar módulos.
- Modificar AMI v1.
- Activar señales.
- Ejecutar trading.

Todas esas actividades requerirán fases y autorizaciones posteriores.

# 14. ESTADO FINAL ESPERADO

| Elemento | Estado inicial | Estado esperado |
|---|---|---|
| AUD-001 | ALTO | CERRADO |
| AUD-002 | ALTO | CERRADO |
| AUD-009 | ALTO | CERRADO |
| AUD-010 | ALTO | CERRADO |
| DP-01 | PENDIENTE | RESUELTO |
| DP-02 | PENDIENTE | RESUELTO |
| DP-03 | PENDIENTE | DESIGNADO |
| DP-04 | PENDIENTE | RESUELTO |
| DP-05 | PENDIENTE | RESUELTO O NO APLICABLE JUSTIFICADO |
| DP-06 | PENDIENTE | APROBADO |
| DP-07 | PENDIENTE | RESUELTO |

**Estado objetivo del expediente: LISTO PARA REVISIÓN ARQUITECTÓNICA FORMAL.**

No se declara aprobado para implementación.

# 15. DECLARACIÓN DE CONTROL

Este documento establece el procedimiento propuesto para resolver las observaciones arquitectónicas.

No modifica las decisiones de arquitectura previamente aprobadas.

No autoriza cambios de código ni intervenciones en AMI v1.

No autoriza la ejecución de F1–F11.

La propietaria del proyecto conserva la autoridad para aprobar el alcance, las reglas funcionales, los parámetros y las fases de implementación.

**Principio rector: primero resolver las decisiones, después validar la arquitectura y finalmente autorizar la construcción.**

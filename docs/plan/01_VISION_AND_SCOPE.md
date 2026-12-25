# 01 — Visión y alcance · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Visión de producto

AMI NEXT es un **analista estructural de mercado**, no un chatbot que comenta gráficos ni un
generador de señales por indicadores aislados. Su propósito es interpretar la estructura del
precio, identificar liquidez, detectar patrones técnicos, analizar temporalidades y construir
**escenarios explicables** con trazabilidad completa y reproducibilidad histórica.

Principio rector (flujo único, D-001..D-024):

```
DATOS → MARKET SNAPSHOT → CONTEXTO COMPARTIDO → DETECTORES
      → VALIDACIÓN DE EVIDENCIAS → ESCENARIOS → DECISIÓN ANALÍTICA
      → INTERFACES Y EXPLICACIÓN
```

Cada paso es un componente con contrato versionado; ningún paso se salta ni se duplica.

## 2. Objetivos

1. Interpretar la estructura del precio de forma determinista y reproducible.
2. Identificar liquidez y patrones técnicos con evidencias trazables por snapshot.
3. Analizar múltiples temporalidades sin mezclar velas.
4. Construir escenarios (ALCISTA/BAJISTA/NEUTRAL) con evidencias a favor y en contra.
5. Producir una única `Decision` analítica explicada.
6. Permitir a la IA explicar y responder **sobre contexto validado**, sin decidir.
7. Mantener trazabilidad completa: `analysis_id`, `snapshot_id`, `context_id`, evidencias citadas,
   versiones y `as_of`.
8. Coexistir con AMI v1 sin modificarlo (D-001).

## 3. No-alcance (lo que AMI NEXT no hace)

- Trading real, órdenes, conexión a brókers, automatización de ejecución (D-022).
- Modificación de AMI v1: endpoints, contratos, módulos, tests, base de datos, configuración (D-001).
- Migración del catálogo AUDIT-AI3 ejecutada (sólo se diseña, D-004).
- Eliminación de reglas duplicadas del frontend (deuda técnica prioritaria, fuera de Fase 0, D-009).
- Microservicios, colas de mensajes, complejidad distribuida sin justificación (D-021).
- Suscripciones de pago ni intradía no autorizado (DP-01, pendiente).
- Declaración de detectores cerrados sin aprobación humana (D-011, DP-03).

## 4. Atributos de calidad

| Atributo | Exigencia |
|---|---|
| Trazabilidad | Toda conclusión declara sus fuentes y versiones. |
| Reproducibilidad | Mismo snapshot + mismas versiones ⇒ mismo resultado (P-06). |
| Determinismo | Sin aleatoriedad; reloj inyectable. |
| Explicabilidad | Escenarios y decisiones con evidencias a favor/en contra. |
| Separación de estados de evidencia | CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED siempre distinguibles. |
| Aislamiento de AMI v1 | Cero imports cruzados. |
| Testeabilidad sin externos | Sin proveedores de mercado, servicios ni red (P-09). |

## 5. Ámbito de activos y temporalidades `[PENDIENTE]`

| Tema | Estado |
|---|---|
| Activos | Línea base aprobada: acciones y ETF de EE. UU., excluyendo mercado peruano (AGENTS.md §6). AMI v1 opera 17 cripto + acciones. AMI NEXT no declara su ámbito en el encargo → **DP-04**. |
| Temporalidades | Encargo exige 15m / 1h / 4h / 1d. Línea base exige datos diarios gratuitos sin intradía → **DP-01**. |
| Moneda | USD por defecto, conservando moneda y valores originales (línea base). |
| Frecuencia | Diario al cierre por defecto; intradía sujeto a DP-01/DP-05. |

Estos conflictos se elevan a la propietaria del proyecto y **no se resuelven en este expediente**.

## 6. Usuarios y modo de uso

- Uso local, investigación y simulación exclusivamente (línea base §6).
- Sin ejecución automática de operaciones financieras (D-022).
- Audiencia principal: analista del dominio que revisa estructura, liquidez y escenarios.
- El responsable de aprobar resultados esperados de detectores es una persona del dominio
  **pendiente de designación (DP-03)**; sin ella ningún detector cierra (D-011).

## 7. Relación con AMI v1

| Aspecto | Herencia conceptual | Migración |
|---|---|---|
| Catálogo AUDIT-AI3 (evidencias) | Sí: se diseña su migración al nuevo esquema (D-004). | Sólo diseño, no ejecución. |
| Principios de calidad (P2, `quality_status="ok"`) | Sí, como referencia. | No se migra código. |
| Independencia temporal (1H/1D) | Sí, como principio (P-14). | No se migra código. |
| Contratos heredados (Snapshot, Diagnosis, StrategyResult, SignalEvent, Alert) | Congelados, sólo referencia. | No se migran en bloque (D-003). |
| Endpoints de AMI v1 | No se tocan. | Nuevos endpoints bajo `/ami-next/v1/`. |
| Código de detectores de AMI v1 | Se evalúa por detector (REUSE/REWRITE/ISOLATE/REJECT). | Sin traslado en esta etapa (D-013). |

## 8. Dependencias con decisiones pendientes

| ID | Pendiente | Efecto en el alcance |
|---|---|---|
| DP-01 | Ampliación a 15m/1h/4h. | Bloquea F0, F2. |
| DP-02 | Identidad de los siete contratos aprobados. | Bloquea F0. |
| DP-03 | Designación del aprobador funcional. | Bloquea cierre de detectores. |
| DP-04 | Ámbito de activos. | Bloquea F1, F2. |
| DP-05 | Fuente de datos gratuita y con licencia para intradía. | Bloquea F2. |
| DP-06 | Reglas exactas de los 16 detectores. | Bloquea F3, F4. |
| DP-07 | Stack tecnológico concreto. | Bloquea F1. |

## 9. Definición de éxito

AMI NEXT se considera exitoso cuando:
1. El expediente está revisado y aprobado (APROBADO PARA IMPLEMENTACIÓN).
2. Existe un `MarketSnapshot` inmutable por (símbolo, temporalidad, instante) con hash canónico.
3. El `AnalysisContext` es único y compartido.
4. La `EvidenceGate` es obligatoria y auditable.
5. Existe un único productor de `Decision`.
6. La IA no puede crear evidencias ni decisiones.
7. No existe mezcla de velas entre temporalidades.
8. Los detectores se cierran sólo con datos reales y aprobación humana.
9. AMI v1 permanece intacto.

## 10. Criterios de aceptación del documento

1. La visión distingue claramente AMI NEXT de un chatbot o generador de señales.
2. El no-alcance excluye trading real, migración de AMI v1 e intradía no autorizado.
3. Los conflictos con la línea base (DP-01, DP-04) quedan elevados, no resueltos en silencio.
4. Ninguna decisión pendiente aparece como aprobada.

## 11. Riesgos de alcance

| Riesgo | Mitigación |
|---|---|
| Alcance inflado por el encargo (23 documentos) | Fases con puertas de aprobación; no avance automático. |
| Conflicto no resuelto con la línea base | DP-01/DP-04 elevados a la propietaria; no se asume. |
| Presión por cerrar detectores sin datos reales | Regla D-010/D-011 y DP-03. |

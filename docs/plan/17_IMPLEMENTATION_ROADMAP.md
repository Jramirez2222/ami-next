# 17 — Plan de construcción · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Principio

No se avanza automáticamente de una fase a otra. Cada fase exige **autorización expresa** de la
propietaria del proyecto (AGENTS.md §5). Una solicitud de auditoría, investigación, diseño o
documentación **no** constituye autorización para programar.

## 2. Diagrama de fases (Mermaid)

```mermaid
flowchart TB
  F0["F0 Cierre documental<br/>(contratos, arquitectura, diseño)"] --> G0{"¿Autorización<br/>humana?"}
  G0 -- sí --> F1["F1 Núcleo de dominio<br/>modelos inmutables, snapshots"]
  G0 -- no --> STOP0["DETENER"]
  F1 --> G1{"¿Autorización?"}
  G1 -- sí --> F2["F2 Datos de mercado<br/>calidad y procedencia"]
  G1 -- no --> STOP1["DETENER"]
  F2 --> F3["F3 Estructura del precio"]
  F3 --> F4["F4 Liquidez y evidencias"]
  F4 --> F5["F5 Indicadores y contexto"]
  F5 --> F6["F6 Escenarios y decisión"]
  F6 --> F7["F7 Composición multitemporal"]
  F7 --> F8["F8 API, interfaces y gráficos"]
  F8 --> F9["F9 IA y Chat AMI"]
  F9 --> F10["F10 Persistencia, auditoría, observabilidad"]
  F10 --> F11["F11 Validación integral, endurecimiento, entrega"]
  F11 --> DONE["Entrega"]
  style STOP0 fill:#ffcdd2
  style STOP1 fill:#ffcdd2
```

## 3. Fases (F0–F11)

Para cada fase: objetivo, alcance, dependencias, actividades, entregables, pruebas, riesgos,
criterios de aceptación, condiciones de rechazo, autorización requerida.

### F0 — Cierre documental, contratos, arquitectura y aceptación de diseño
- Objetivo: cerrar el diseño antes de construir.
- Alcance: este expediente; resolver DP-01..DP-07.
- Dependencias: ninguna.
- Actividades: revisión formal, aprobación de decisiones pendientes.
- Entregables: expediente aprobado, VersionRegistry, catálogo de políticas inicial.
- Pruebas: revisión documental.
- Riesgos: decisiones sin resolver, alcance inflado.
- CA: expediente clasificado LISTO PARA REVISIÓN.
- Condiciones de rechazo: DP sin resolver, incoherencias.
- Autorización: propietaria del proyecto + responsable del dominio (DP-03).

### F1 — Núcleo de dominio, modelos inmutables y snapshots
- Objetivo: dominio puro + snapshot inmutable.
- Alcance: `domain/`, `SnapshotFactory`, inmutabilidad, architecture tests.
- Dependencias: F0.
- Actividades: implementar value objects, agregados, snapshot/preview.
- Entregables: `domain/` con tests, `SnapshotEngine`.
- Pruebas: unit, immutability, anti-lookahead básico.
- Riesgos: sobrediseño, inmutabilidad rota.
- CA: snapshot inmutable, factory única, tests verdes.
- Condiciones de rechazo: importaciones cruzadas, mutabilidad.
- Autorización: propietaria.

### F2 — Datos de mercado, calidad y procedencia
- Objetivo: `MarketDataEngine` con calidad y procedencia.
- Alcance: proveedores, normalización, cache, recuperación.
- Dependencias: F1.
- Actividades: adaptadores outbound, calidad P2, cache.
- Entregables: `MarketDataEngine`, adaptadores.
- Pruebas: unit, integration (fake providers), offline.
- Riesgos: rate-limit, licencias (DP-05).
- CA: calidad bloquea análisis, sin fallback silencioso.
- Condiciones de rechazo: proveedores controlan lógica.
- Autorización: propietaria.

### F3 — Estructura del precio
- Objetivo: detectores de estructura (DET-01..DET-04, DET-11, DET-13, DET-14, DET-15) con reglas aprobadas.
- Alcance: detectores en `domain/structure`, anti-lookahead.
- Dependencias: F2.
- Actividades: implementar reglas aprobadas (DP-06), tests de prefijo.
- Entregables: detectores + tests REF.
- Pruebas: unit, anti-lookahead, REF-01/02/03/10/11.
- Riesgos: reglas no aprobadas, repainting.
- CA: tests verdes + datos reales.
- Condiciones de rechazo: reglas inventadas.
- Autorización: responsable del dominio (DP-03).

### F4 — Liquidez y evidencias
- Objetivo: detectores de liquidez (DET-05..DET-10, DET-16) + gobernanza de evidencias.
- Alcance: `EvidencePolicyRegistry`, `EvidenceGate`, migración diseñada.
- Dependencias: F3.
- Actividades: políticas, gate, auditoría.
- Entregables: gobernanza + tests gate.
- Pruebas: gate tests, REF-04/05/06/12.
- Riesgos: gate restrictivo, evidencia bloqueada usada.
- CA: gate obligatorio, BLOCKED irrompible.
- Condiciones de rechazo: gate saltable.
- Autorización: propietaria + responsable del dominio.

### F5 — Indicadores y contexto compartido
- Objetivo: `IndicatorsEngine` + `AnalysisContextEngine`.
- Alcance: indicadores, contexto único.
- Dependencias: F2, F4.
- Actividades: fórmulas, contexto.
- Entregables: engines + tests.
- Pruebas: unit, immutability.
- Riesgos: indicadores deciden estructura.
- CA: contexto único, indicadores auxiliares.
- Condiciones de rechazo: reconstrucción independiente.
- Autorización: propietaria.

### F6 — Escenarios y motor de decisión
- Objetivo: `ScenarioEngine` + `DecisionEngine` (único productor).
- Alcance: escenarios, decisión, candidato de operación.
- Dependencias: F5.
- Actividades: reglas de escenario, decisión.
- Entregables: engines + tests.
- Pruebas: unit, uniqueness, REF.
- Riesgos: score como probabilidad, doble productor.
- CA: único productor, explicación.
- Condiciones de rechazo: decisiones paralelas.
- Autorización: propietaria.

### F7 — Composición multitemporal
- Objetivo: `MultiTimeframeEngine`.
- Alcance: contextos por TF, compositor.
- Dependencias: F6.
- Actividades: composición, detecciones.
- Entregables: engine + tests MTF.
- Pruebas: MTF-01..MTF-07.
- Riesgos: mezcla de velas.
- CA: sin mezcla, conflictos registrados.
- Condiciones de rechazo: mezcla accidental.
- Autorización: propietaria.

### F8 — API, interfaces y gráficos
- Objetivo: endpoints nuevos + frontend consumidor de DTOs.
- Alcance: API, DTOs, gráfico con evidencias diferenciadas.
- Dependencias: F7.
- Actividades: rutas, frontend.
- Entregables: API + SPA.
- Pruebas: API tests, DTO tests.
- Riesgos: frontend con lógica, drift.
- CA: frontend sin reglas, evidencias diferenciadas.
- Condiciones de rechazo: lógica en frontend.
- Autorización: propietaria (deuda D-009 en fase posterior).

### F9 — Inteligencia artificial y Chat AMI
- Objetivo: capa IA subordinada + Chat AMI.
- Alcance: adaptadores, chat, validación.
- Dependencias: F8.
- Actividades: adaptadores, chat.
- Entregables: IA + chat.
- Pruebas: AI context tests.
- Riesgos: alucinación, decisiones paralelas.
- CA: IA no decide, citas válidas.
- Condiciones de rechazo: evidencia bloqueada filtrada.
- Autorización: propietaria.

### F10 — Persistencia, auditoría y observabilidad
- Objetivo: persistencia oficial + auditoría + salud.
- Alcance: repositorios, auditoría, métricas.
- Dependencias: F9.
- Actividades: persistencia, observabilidad.
- Entregables: repositorios + auditoría.
- Pruebas: regression, inmutabilidad.
- Riesgos: duplicación de verdad.
- CA: una fuente de verdad, auditoría append-only.
- Condiciones de rechazo: migración de AMI v1.
- Autorización: propietaria.

### F11 — Validación integral, endurecimiento y entrega
- Objetivo: validación end-to-end y entrega.
- Alcance: soak, endurecimiento, documentación final.
- Dependencias: F10.
- Actividades: validación, endurecimiento.
- Entregables: sistema validado.
- Pruebas: integral, soak 24h.
- Riesgos: cierre sin aprobación.
- CA: todos los criterios de `18_ACCEPTANCE_CRITERIA.md`.
- Condiciones de rechazo: criterios no cumplidos.
- Autorización: propietaria + revisión formal.

## 4. Tabla maestra resumen

| Fase | Dependencias | Entregable clave | Puerta | Bloqueos |
|---|---|---|---|---|
| F0 | — | Expediente aprobado | propietaria | DP-01..DP-07 |
| F1 | F0 | Dominio + snapshot | propietaria | DP-07 |
| F2 | F1 | Market Data Engine | propietaria | DP-05 |
| F3 | F2 | Estructura | responsable dominio | DP-06 |
| F4 | F3 | Liquidez + evidencias | propietaria + responsable | DP-03 |
| F5 | F2, F4 | Contexto + indicadores | propietaria | — |
| F6 | F5 | Escenarios + decisión | propietaria | — |
| F7 | F6 | Multitemporal | propietaria | DP-01 |
| F8 | F7 | API + frontend | propietaria | D-009 |
| F9 | F8 | IA + chat | propietaria | — |
| F10 | F9 | Persistencia + auditoría | propietaria | D-003 |
| F11 | F10 | Validación y entrega | propietaria + revisión | DP-03 |

## 5. Hitos y entrega

- Entregable aceptado: cumple los criterios de `18_ACCEPTANCE_CRITERIA.md` y la revisión formal.
- Deuda D-009: fase posterior, no bloquea F0.
- Regla de no migración (D-003) respetada en todas las fases.

## 6. Criterios de aceptación del plan

1. Las 12 fases están definidas con todos los campos.
2. Cada fase tiene puerta de aprobación explícita.
3. No hay avance automático.
4. Las dependencias están declaradas.
5. Las condiciones de rechazo están definidas.
6. Los bloqueos DP-nn están mapeados.
7. El diagrama de fases está incluido.
8. La deuda D-009 está registrada.
9. La regla de no migración está respetada.
10. La clasificación del expediente sigue siendo BORRADOR.

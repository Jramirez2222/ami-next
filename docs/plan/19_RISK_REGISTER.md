# 19 — Registro de riesgos · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Formato

Cada riesgo: ID (R-nn), descripción, probabilidad, impacto, mitigación, dueño, fase en la que se
materializa. Dueño provisional: "propietaria del proyecto" hasta que se designe responsable.

## 2. Registro

| ID | Riesgo | Prob. | Impacto | Mitigación | Fase |
|---|---|---|---|---|---|
| R-01 | Reglas de detectores inventadas por presión. | Media | Alto | Marca DP-06; revisión humana; no cerrar sin aprobación. | F3 |
| R-02 | Evidencia bloqueada usada como válida. | Baja | Alto | EvidenceGate irrompible; prefijos prohibidos; tests. | F4 |
| R-03 | Doble productor de Decision. | Baja | Alto | Architecture test de productor único. | F6 |
| R-04 | Mezcla de velas entre temporalidades. | Media | Alto | Invariantes de dominio; tests de aislamiento. | F7 |
| R-05 | IA alucina precios. | Media | Medio | `unbacked_number`; tolerancia 2 dec.; validación. | F9 |
| R-06 | Decisiones paralelas por IA/chat. | Baja | Alto | Sin canal de escritura; architecture test. | F9 |
| R-07 | Stack no aprobado bloquea F1. | Alta | Medio | Propuesta DP-07; Python como punto de partida. | F1 |
| R-08 | Alcance inflado (23 docs). | Media | Medio | Fases con puertas; no avance automático. | F0 |
| R-09 | Conflicto no resuelto con línea base (intradía). | Alta | Alto | DP-01/DP-05 elevados; no se asume. | F0/F2 |
| R-10 | Presión por cerrar detectores sin datos reales. | Media | Alto | D-010/D-011; DP-03. | F3/F4 |
| R-11 | Catálogo de evidencias migrado incorrectamente. | Baja | Medio | Migración sólo diseñada (D-004); revisión. | F4 |
| R-12 | Repainting por vela abierta. | Media | Alto | Sólo velas cerradas; tests. | F3 |
| R-13 | Lookahead accidental. | Media | Alto | DetectionInput + tests de prefijo. | F3 |
| R-14 | Frontend duplica lógica (deuda). | Alta | Medio | D-009; fuera de Fase 0; documentado. | F8 |
| R-15 | Persistencia duplica verdad. | Baja | Alto | Una fuente de verdad; architecture tests. | F10 |
| R-16 | Secretos expuestos. | Baja | Alto | Sólo por nombre; logs sin secretos; revisión. | F15 |
| R-17 | Endpoints sin auth en red local. | Media | Medio | Auth por rol; rate limit. | F8/F15 |
| R-18 | Cobertura no medida. | Alta | Bajo | Instalar pytest-cov (pendiente de autorización). | F11 |
| R-19 | Documentación desactualizada respecto al código. | Media | Medio | Revisión en cada fase; discreencias registradas. | Todas |
| R-20 | Clasificación prematura del expediente. | Baja | Alto | Escalado documentado (18 §6). | F0 |

## 3. Riesgos de deuda técnica (D-009)

La eliminación de reglas duplicadas del frontend queda fuera de Fase 0 y se documenta como deuda
técnica prioritaria. Riesgo R-14. Mitigación: trabajo en fase posterior con su propia autorización.

## 4. Riesgos de convivencia con AMI v1

- Importación accidental de código de AMI v1.
- Confusión entre contratos heredados y nuevos.
- Migración accidental de base de datos.
Mitigación: aislamiento D-001, contratos congelados D-003, sin migración F0–F11.

## 5. Criterios de aceptación del registro

1. Cada riesgo tiene ID, descripción, probabilidad, impacto, mitigación, dueño, fase.
2. Los riesgos de deuda (D-009) y convivencia (D-001/D-003) están incluidos.
3. Los bloqueos DP-nn están reflejados.
4. El registro se revisa en cada fase.

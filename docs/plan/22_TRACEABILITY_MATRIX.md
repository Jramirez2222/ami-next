# 22 — Matriz de trazabilidad · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Formato

Cada fila relaciona: **DECISIÓN → COMPONENTE → CONTRATO → FLUJO → PRUEBA → CRITERIO DE
ACEPTACIÓN**. Esta matriz permite verificar que ninguna decisión queda sin componente, contrato,
flujo, prueba y criterio.

## 2. Matriz

| Decisión | Componente (CMP) | Contrato (C) | Flujo | Prueba | Criterio de aceptación |
|---|---|---|---|---|---|
| D-001 Convivencia | CMP-46, CMP-47, CMP-49 | — | aislamiento | architecture | CA-01 (02 §7) |
| D-003 Contratos nuevos | CMP-51 | C-01..C-16 | contratos | contract | CA-02 (06 §8) |
| D-004 Migración AUDIT-AI3 | CMP-41, CMP-43 | C-07, C-08 | evidencias | gate | CA-03 (09 §11) |
| D-005 Estados evidencia | CMP-07, CMP-41 | C-07, C-08 | evidencias | gate | CA-04 (09 §11) |
| D-006 Permisos | CMP-07, CMP-41 | C-07, C-08 | evidencias | gate | CA-05 (09 §11) |
| D-007 Gate obligatorio | CMP-41 | C-07, C-08 | evidencias | gate | CA-06 (09 §11) |
| D-008 Restricciones heredadas | CMP-17..CMP-31 | C-07 | evidencias | gate | CA-07 (09 §11) |
| D-009 Deuda frontend | CMP-54 | DTOs | frontend | DTO tests | CA-08 (13 §7) |
| D-010 Fixtures insuficientes | CMP-33 | C-01, C-04 | datos | reference | CA-09 (16 §9) |
| D-011 Aprobador pendiente | CMP-41, CMP-43 | C-08 | gobernanza | — | CA-10 (18 §4) |
| D-012 Domain puro | CMP-17..CMP-32 | C-06, C-15 | detectores | architecture | CA-11 (02 §7) |
| D-013 Evaluación detectores | CMP-17..CMP-31 | C-15 | detectores | unit | CA-12 (08 §9) |
| D-014 Snapshot/Preview | CMP-02, CMP-03, CMP-34 | C-02, C-03 | snapshot | immutability | CA-13 (07 §5) |
| D-015 AnalysisContext único | CMP-09, CMP-35 | C-09 | contexto | unit | CA-14 (10 §7) |
| D-016 Único productor Decision | CMP-39 | C-11 | decisión | uniqueness | CA-15 (10 §7) |
| D-017 IA subordinada | CMP-48, CMP-52 | C-13, C-14 | IA | AI context | CA-16 (12 §9) |
| D-018 MTF sin mezcla | CMP-12, CMP-40 | C-12 | MTF | MTF | CA-17 (11 §10) |
| D-019 Anti-lookahead | CMP-06, CMP-33, CMP-34 | C-06 | datos/detectores | anti-lookahead | CA-18 (08 §9) |
| D-020 Versionado | CMP-16, CMP-49 | C-16 | persistencia | regression | CA-19 (06 §8) |
| D-021 Sin microservicios | CMP-55 | — | despliegue | — | CA-20 (03 §8) |
| D-022 Sin trading real | CMP-51, CMP-54 | C-11 | interfaces | — | CA-21 (15 §10) |
| D-023 SQLite | CMP-49 | — | persistencia | integration | CA-22 (14 §8) |
| D-024 Código en ami-next/ | — | — | estructura | — | CA-23 (03 §8) |
| D-025 Monolito modular | CMP-55 | — | despliegue | — | CA-24 (03 §8) |

## 3. Cobertura de flujos

| Flujo | Documento | Diagrama Mermaid |
|---|---|---|
| Arquitectura general | 03 | sí |
| Componentes | 03 | sí |
| Dependencias hexagonales | 03 | sí |
| Flujo de datos | 07 | sí |
| Construcción de snapshot | 07 | sí |
| Flujo de evidencias | 09 | sí |
| Decisión analítica | 10 | sí |
| Multi-timeframe | 11 | sí |
| Integración de IA | 12 | sí |
| Despliegue lógico | 03 | sí |
| Fases del proyecto | 17 | sí |

## 4. Cobertura de pruebas

| Tipo de prueba | Documento | Casos |
|---|---|---|
| Unit | 16 | por detector |
| Contract | 16 | C-01..C-16 |
| Architecture | 16 | dependencias, productor único, duplicación |
| Integration | 16 | motores + puertos |
| Regression | 16 | reproducibilidad |
| Deep immutability | 16 | snapshots/contextos |
| EvidenceGate | 16 | 15 casos |
| Anti-lookahead | 16 | REF-10 |
| Deterministic reproducibility | 16 | prefijo |
| Multi-timeframe | 16 | MTF-01..07 |
| API | 16 | endpoints |
| AI context | 16 | citas, bloqueos |
| Frontend DTO | 16 | DTOs |
| Historical reference | 16 | REF-01..REF-12 |

## 5. Criterios de aceptación de la matriz

1. Toda decisión D-nnn aparece en la matriz.
2. Todo componente crítico está vinculado a una decisión.
3. Todo contrato C-nn está vinculado a un componente y una prueba.
4. Todo flujo tiene su diagrama Mermaid.
5. Toda prueba está vinculada a un criterio de aceptación.
6. No hay decisiones huérfanas (sin componente/contrato/prueba/criterio).
7. La matriz se actualiza en cada fase.
8. La matriz permite auditoría externa.

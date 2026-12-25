# 16 — Pruebas y datasets de referencia · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Estrategia global

Tipos de prueba obligatorios (§11 del encargo):

| Tipo | Objetivo | Dónde vive | Garantía |
|---|---|---|---|
| Unit | Fórmulas, reglas puras, invariantes. | `tests/unit/` | Lógica de dominio. |
| Contract | Esquemas C-01..C-16. | `tests/contract/` | Interoperabilidad. |
| Architecture | Reglas de dependencia §2.2, productor único, sin duplicación. | `tests/architecture/` | Cumplimiento de capas. |
| Integration | Motores + puertos con adaptadores fake. | `tests/integration/` | Orquestación. |
| Regression | Reproducibilidad histórica. | `tests/regression/` | P-06. |
| Deep immutability | Snapshots/contextos inmutables. | `tests/unit/` | D-014. |
| EvidenceGate | Compuerta obligatoria y bloqueos. | `tests/gate/` | P-03. |
| Anti-lookahead | Prefijo de velas. | `tests/anti_lookahead/` | D-019. |
| Deterministic reproducibility | Mismo snapshot ⇒ misma salida. | `tests/regression/` | P-06. |
| Multi-timeframe | Aislamiento y composición. | `tests/mtf/` | D-018. |
| API | Endpoints nuevos. | `tests/api/` | Contratos. |
| AI context | Contexto gateado, citas, no-decisión. | `tests/ai/` | D-017. |
| Frontend DTO | Consumo de DTOs, sin lógica. | `tests/frontend/` | §6.M. |
| Historical reference | Casos REF-01..REF-12. | `tests/reference/` | Aprobación funcional. |

Ejecución sin red ni proveedores externos (P-09): adaptadores fake, relojes congelados, datos
históricos o sintéticos.

## 2. Reglas de fixtures

- `is_simulated=True` identifica datos sintéticos (`datasets/synthetic/`).
- Permitidos para pruebas internas.
- **Insuficientes** para declarar un detector cerrado (D-010).
- Datos reales en `datasets/historical/` con procedencia y licencia (D-005).
- Herencia [HECHO]: `tests/conftest.py`, `tests/fake_provider.py`, `tests/chat_helpers.py`,
  relojes congelados (`app.engine.analyzer._utcnow`, `app.api.routes.utcnow`, `now_fn`).

## 3. Plan de 12 casos de referencia

| ID | Nombre | Detector(es) | Entrada | Resultado esperado | Fase |
|---|---|---|---|---|---|
| REF-01 | BOS confirmado | DET-03, DET-01 | Serie con ruptura por cierre | BOS confirmado; tendencia actualizada | F3 |
| REF-02 | BOS no confirmado | DET-03 | Ruptura sólo por mecha | Sin BOS; tendencia sin cambio | F3 |
| REF-03 | CHOCH | DET-04 | Serie con cambio de carácter | CHOCH detectado; conflictos registrados | F3 |
| REF-04 | Liquidity sweep | DET-05 | Barrido de liquidez | Sweep clasificado swept/broken | F4 |
| REF-05 | Equal highs/lows | DET-06, DET-07 | Extremos iguales dentro de tolerancia | Equal highs/lows detectados | F4 |
| REF-06 | Falsa ruptura | DET-14 | Mecha fuera + cierre dentro | Fakeout detectado | F3 |
| REF-07 | Datos insuficientes | (varios) | Serie corta | `quality_status="insufficient"`; sin dirección | F2 |
| REF-08 | Vela abierta | (varios) | Serie con vela en curso | Snapshot rechaza; sólo Preview | F1 |
| REF-09 | Conflicto entre temporalidades | MTF | 1h vs 1d opuestos | `conflict`; sin dirección | F7 |
| REF-10 | Anti-lookahead | (varios) | Prefijo de velas | Resultado del instante invariante | F3 |
| REF-11 | Ausencia de confirmación | (varios) | Evento sin cierre confirmador | Sin evento confirmado | F3 |
| REF-12 | Evidencia bloqueada | EvidenceGate | Evidencia STRUCTURE_V2 | `deny` siempre | F4 |

Cada caso: resultado esperado marcado `PENDIENTE DE APROBACIÓN DEL RESPONSABLE DEL DOMINIO (DP-03)`.
Las fixtures sintéticas no bastan para cerrar un detector (D-010).

## 4. Caso anti-lookahead (REF-10) en detalle

Diseño del test de prefijo:
1. Tomar una serie de N velas cerradas y un instante `as_of` en la posición k.
2. Calcular el resultado del detector con las primeras k velas.
3. Recalcular con las primeras k+1, k+2, ..., N velas, manteniendo `as_of` en k.
4. Verificar que el resultado del instante k es idéntico en todos los casos.
5. Repetir para los 5 timestamps (apertura, cierre, disponibilidad, confirmación, análisis).

Criterio de paso: igualdad exacta (o dentro de la tolerancia numérica documentada).

## 5. Reproducibilidad determinista

- Mismo snapshot + mismas versiones ⇒ misma salida.
- Semillas fijas; reloj inyectable.
- Tolerancias numéricas explícitas (idealmente cero).
- `AnalysisRunManifest` (C-16) registra las versiones.

## 6. Suite de architecture tests

- Reglas de dependencia de `02_ARCHITECTURE_PRINCIPLES.md` §2.2 (prohibiciones).
- Detección de duplicación de detectores en `engines/`.
- Productor único de `Decision`.
- `domain/` sin imports externos.
- `frontend/` sin lógica de negocio.

## 7. Aprobación de resultados esperados (DP-03)

- Flujo: el equipo propone resultados esperados; la persona responsable del dominio los aprueba.
- Mientras no exista esa designación, ningún detector se declara cerrado (D-011).
- Las fixtures sintéticas no bastan (D-010).

## 8. Métricas y CI conceptual

- Comando previsto (herencia del estilo de AMI v1 [HECHO]): `pytest -m "not network"` desde
  `backend/` (o `ami-next/` en el futuro).
- CI: ejecución offline, sin proveedores reales, con verificación de hash de datasets.
- "Tests verdes ≠ estrategia validada" (herencia [HECHO] docs\TEST_STRATEGY.md).

## 9. Criterios de aceptación

1. Los 4 tipos de prueba obligatorios del encargo están cubiertos.
2. Los 12 casos REF-01..REF-12 están definidos con entradas y resultados esperados (pendientes
   de aprobación).
3. El caso anti-lookahead (REF-10) está detallado.
4. La reproducibilidad determinista está definida.
5. La suite de architecture tests está especificada.
6. Las reglas de fixtures están documentadas.
7. El flujo de aprobación está definido.
8. Las métricas y el CI conceptual están descritos.
9. Ningún detector se declara cerrado.
10. Las fixtures sintéticas no bastan.
11. Los tests se ejecutan sin red ni proveedores.
12. Los resultados esperados requieren aprobación humana.

## 10. Riesgos

| Riesgo | Mitigación |
|---|---|
| Resultados esperados no aprobados | DP-03; no cerrar detectores. |
| Tests verdes sin validez | "Tests verdes ≠ estrategia validada". |
| Datasets reales no disponibles | D-005, DP-05. |
| Flakiness por tiempo | Reloj inyectable. |
| Cobertura no medida | Instalar pytest-cov (pendiente de autorización). |

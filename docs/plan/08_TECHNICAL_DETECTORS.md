# 08 — Detectores técnicos · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Principios de la capa de detectores

- Lógica pura en `domain/` (D-012): un detector = un módulo con un único propósito.
- Entrada siempre vía `DetectionInput` (C-06); salida vía `DetectorOutput` (C-15 [PROPUESTA]).
- Los indicadores son evidencia auxiliar; **no deciden** la estructura por sí solos (§6.E).
- Reglas exactas: si no están verificadas en código ni aprobadas, se marca
  **`REGLA PENDIENTE DE APROBACIÓN (DP-06)`**. El encargo prohíbe inventarlas.
- `engines/detection/` orquesta y aplica políticas; **no** contiene segundas implementaciones.

## 2. Tabla estándar de especificación

Cada detector se especifica con: Objetivo · Datos requeridos · Contrato de entrada (C-06) ·
Contrato de salida (C-15) · Parámetros · Reglas · Confirmación · Invalidación · Estado de evidencia
heredado · Permisos · Limitaciones · Riesgo de repainting · Riesgo de lookahead · Casos de prueba.

## 3. Especificación de los 16 detectores

### DET-01 Tendencia

- Objetivo: determinar la tendencia estructural (HH/HL/LH/LL).
- Datos requeridos: velas cerradas, pivotes.
- Entrada/Salida: C-06 / C-15.
- Parámetros: ventana de pivote (herencia [HECHO] `structure.py` window=3).
- Reglas: `determine_trend` → HH/HL/LH/LL o `"insufficient"` [HECHO]; mesetas no participan
  en tendencia; BOS por cierre sobre el último pivote confirmado.
- Confirmación: cierre de la vela que rompe el pivote.
- Invalidación: CHOCH en dirección contraria.
- Estado de evidencia heredado: ninguno directo (estructura V1/V2 cubren).
- Permisos: contexto (V1) / bloqueado (V2).
- Limitaciones: requiere pivotes confirmados; no aplica en series cortas.
- Repainting: bajo si sólo velas cerradas.
- Lookahead: medio si se usan pivotes no confirmados.
- Casos de prueba: REF-02, REF-03, REF-10.

### DET-02 Swing High / Swing Low

- Objetivo: identificar extremos locales.
- Datos requeridos: velas cerradas.
- Parámetros: extremo estricto de 5 velas a cada lado (herencia [HECHO] `chat/swings.py`);
  amplitud mínima `min_amplitude_ratio × ATR14`; confirmación `window` velas después.
- Reglas: extremo estricto con `window` velas a cada lado; `FIRST_*` y `EQUAL_*` no participan
  en tendencia [HECHO].
- Confirmación: cierre de la vela `i+window`.
- Invalidación: nuevo extremo que invalida el anterior.
- Estado heredado: ninguno directo.
- Permisos: contexto.
- Limitaciones: depende de ATR para amplitud.
- Repainting: bajo con velas cerradas.
- Lookahead: bajo si se respeta la confirmación.
- Casos de prueba: REF-01, REF-02, REF-05.

### DET-03 BOS (Break of Structure)

- Objetivo: detectar ruptura de estructura por cierre.
- Datos requeridos: velas cerradas, pivotes confirmados.
- Parámetros: window=3 [HECHO].
- Reglas: BOS por cierre sobre el último pivote máximo/mínimo confirmado [HECHO]; igualdad y
  mechas no generan evento.
- Confirmación: cierre de la vela rompedora.
- Invalidación: cierre que recupera el nivel.
- Estado heredado: `STRUCTURE_V2` → `BLOCKED` (D-008, [HECHO]).
- Permisos: **ninguno** (bloqueado).
- Limitaciones: no se usa como evidencia mientras esté bloqueado.
- Repainting: alto si se permite vela abierta.
- Lookahead: alto si no se respeta la confirmación.
- Casos de prueba: REF-01, REF-02, REF-04, REF-10.

### DET-04 CHOCH (Change of Character)

- Objetivo: detectar el primer cambio de carácter.
- Datos requeridos: velas cerradas, pivotes.
- Reglas: primer CHOCH de la serie; dedupe por tipo+dirección+barrera en `_dedupe_events` [HECHO].
- Confirmación: cierre de la vela que rompe.
- Invalidación: nuevo CHOCH en dirección contraria.
- Estado heredado: `STRUCTURE_V2` → `BLOCKED`.
- Permisos: ninguno.
- Limitaciones: sólo el primero de la serie.
- Repainting: alto.
- Lookahead: alto.
- Casos de prueba: REF-03, REF-10.

### DET-05 Liquidity Sweep

- Objetivo: detectar barrido de liquidez (mecha fuera + cierre dentro).
- Datos requeridos: velas cerradas, extremos.
- Parámetros: herencia [HECHO] `chat/swings.py` classify_sweep → unswept/touched/swept/broken;
  `sweep_all`, `min_amplitude_ratio`, `equal_extremes(tolerance)`.
- Reglas: sweep = mecha alcanza + cierre del otro lado; cierre cruzando = `broken` [HECHO].
- Confirmación: cierre de la vela barradora.
- Invalidación: cierre fuera en la dirección del barrido (AMD) o nuevo extremo.
- Estado heredado: `LIQUIDITY` → `IMPLEMENTED_NOT_VALIDATED`, `CONTEXT_ONLY`, `draw=True`.
- Permisos: **DRAW** (chat/análisis NO).
- Limitaciones: no habilitado en chat ni análisis.
- Repainting: medio.
- Lookahead: medio.
- Casos de prueba: REF-04, REF-05, REF-11.

### DET-06 Equal Highs

- Objetivo: detectar máximos iguales dentro de tolerancia.
- Datos requeridos: velas cerradas, extremos.
- Parámetros: tolerancia (herencia [HECHO] `equal_extremes`, p. ej. 0.001 = 0,1 %).
- Reglas: agrupación de extremos dentro de tolerancia.
- Confirmación: cierre de la vela que confirma el segundo extremo.
- Invalidación: ruptura del nivel.
- Estado heredado: ninguno directo (parte de estructura).
- Permisos: contexto (vía Structure V1).
- Limitaciones: sensibilidad a la tolerancia.
- Repainting: bajo.
- Lookahead: bajo.
- Casos de prueba: REF-05, REF-06.

### DET-07 Equal Lows

- Igual que DET-06 para mínimos. Mismos parámetros y reglas simétricas.

### DET-08 FVG (Fair Value Gap)

- Objetivo: detectar gaps de valor (bullish `high[i] < low[i-2]`, bearish simétrico).
- Datos requeridos: velas cerradas.
- Parámetros: `min_gap_bps` (herencia [HECHO] `chat/liquidity.py::find_fvgs`).
- Reglas: bullish `high[i] < low[i-2]`; bearish simétrico; `closed_through`.
- Confirmación: cierre de la vela que cierra el gap.
- Invalidación: cierre que cubre el gap.
- Estado heredado: `FVG` → `IMPLEMENTED_NOT_VALIDATED`, uso `NONE` (D-008: sin uso autorizado hasta nueva aprobación).
- Permisos: **ninguno** (bloqueado hasta aprobación).
- Limitaciones: no se usa como evidencia.
- Repainting: medio.
- Lookahead: medio.
- Casos de prueba: REF-06, REF-11.

### DET-09 Order Blocks

- Objetivo: detectar bloques de órdenes (zonas proxy supply/demand).
- Datos requeridos: velas cerradas, impulsos.
- Parámetros: `min_amplitude_ratio=2.0` (herencia [HECHO] `chat/liquidity.py::find_supply_demand`).
- Reglas: **REGLA PENDIENTE DE APROBACIÓN (DP-06)** para la definición exacta de un order block (el
  código actual ofrece zonas proxy, no validadas).
- Confirmación: cierre que valida la zona.
- Invalidación: cierre que atraviesa la zona.
- Estado heredado: `SUPPLY_DEMAND` → `IMPLEMENTED_NOT_VALIDATED`, uso `NONE`.
- Permisos: ninguno.
- Limitaciones: proxy, no validado.
- Repainting: alto.
- Lookahead: medio.
- Casos de prueba: REF-04, REF-06.

### DET-10 Imbalances

- Objetivo: detectar desequilibrios de precio.
- Datos requeridos: velas cerradas.
- Reglas: **REGLA PENDIENTE DE APROBACIÓN (DP-06)** (no existe regla verificada independiente en
  el código actual; se agrupa con FVG/liquidez).
- Estado heredado: ninguno directo.
- Permisos: pendiente de política.
- Casos de prueba: REF-06.

### DET-11 Impulsos

- Objetivo: detectar desplazamientos fuertes.
- Datos requeridos: velas cerradas, ATR.
- Parámetros: `impulse_atr` (herencia [HECHO] AMD: 1.5 × ATR14).
- Reglas: desplazamiento `≥ impulse_atr × ATR14` + BOS/CHOCH (herencia [HECHO] `amd.py`).
- Confirmación: cierre de la vela impulsiva.
- Invalidación: retroceso que anula el impulso.
- Estado heredado: ninguno directo.
- Permisos: pendiente de política.
- Casos de prueba: REF-01, REF-07.

### DET-12 Retrocesos

- Objetivo: detectar correcciones tras un impulso.
- Datos requeridos: velas cerradas, impulsos.
- Reglas: **REGLA PENDIENTE DE APROBACIÓN (DP-06)** (pullback, Fibonacci, etc. no validados;
  Módulo 5 Fib+RSI está DISEÑADO/ausente en AMI v1).
- Estado heredado: ninguno directo (fibonacci `research_not_validated`).
- Permisos: pendiente de política.
- Casos de prueba: REF-07, REF-08.

### DET-13 Breakouts

- Objetivo: detectar rupturas confirmadas de niveles.
- Datos requeridos: velas cerradas, niveles.
- Reglas: ruptura por cierre fuera del nivel con confirmación; distinto de BOS (estructura).
- Confirmación: cierre fuera del nivel.
- Invalidación: cierre de vuelta dentro del nivel.
- Estado heredado: ninguno directo.
- Permisos: pendiente de política.
- Casos de prueba: REF-01, REF-11.

### DET-14 Falsas rupturas

- Objetivo: detectar rupturas fallidas (fakeouts).
- Datos requeridos: velas cerradas, niveles.
- Reglas: mecha fuera + cierre dentro (herencia [HECHO] `amd.py`: manipulación = barrido de
  liquidez con mecha fuera + cierre dentro).
- Confirmación: cierre dentro del rango.
- Invalidación: cierre fuera sostenido.
- Estado heredado: ninguno directo.
- Permisos: pendiente de política.
- Casos de prueba: REF-06, REF-11.

### DET-15 Soportes y resistencias

- Objetivo: identificar niveles clave de soporte/resistencia.
- Datos requeridos: velas cerradas, extremos.
- Reglas: **REGLA PENDIENTE DE APROBACIÓN (DP-06)** (no existe regla única verificada; pivotes y
  equal highs/lows son la base).
- Estado heredado: Structure V1 → contexto exclusivamente (niveles no valen como evidencia).
- Permisos: contexto (no como evidencia).
- Casos de prueba: REF-02, REF-05, REF-06.

### DET-16 Zonas de interés

- Objetivo: zonas de interés (order blocks / supply-demand / FVG combinados).
- Datos requeridos: velas cerradas, estructura, liquidez.
- Reglas: **REGLA PENDIENTE DE APROBACIÓN (DP-06)**.
- Estado heredado: `SUPPLY_DEMAND` → uso `NONE`.
- Permisos: ninguno (hasta aprobación).
- Casos de prueba: REF-04, REF-06.

## 4. Matriz de evaluación heredada (D-013)

Evaluación propuesta [PROPUESTA] de los detectores existentes en AMI v1 (sin trasladar código en esta
etapa):

| Detector AMI v1 | Ubicación [HECHO] | Evaluación propuesta | Justificación |
|---|---|---|---|
| Tendencia V1.1 (structure.py) | `engine/patterns/structure.py` | REWRITE | Anti-lookahead bueno; necesita contratos e inmutabilidad. |
| BOS/CHOCH V2 | `engine/patterns/structure.py` | ISOLATE | Bloqueado hasta V1 fijo (D-008). |
| Swings | `chat/swings.py` | REWRITE | Experimental; necesita reglas aprobadas. |
| Liquidity (sweeps, FVG, supply/demand) | `chat/liquidity.py` | ISOLATE | Sólo DRAW para liquidity; resto bloqueado. |
| AMD | `engine/patterns/amd.py` | ISOLATE | research_not_validated; fuera del consenso. |
| Triple patterns | `engine/patterns/triple_patterns.py` | ISOLATE | research_not_validated. |
| Stop Loss | `engine/stop_loss.py` | ISOLATE | research_not_validated; informativo. |
| Trend conflict (3 fuentes) | `engine/trend_conflict.py` | REUSE (concepto) | Lógica clara y auditable. |
| EMA gap | (derivado de indicadores) | REUSE (concepto) | Única evidencia analizable hoy. |
| Scenarios | `engine/scenarios.py` | REWRITE | Score no es probabilidad; pesos fijos. |

## 5. Anti-lookahead (D-019)

Campos de `DetectionInput` (C-06): `snapshot_id`, `symbol`, `interval`, `as_of`, `available_bars`,
`contract_version`, `rule_version`, `parameters`.

Taxonomía de timestamps:
- **Apertura**: inicio de la vela.
- **Cierre**: fin de la vela (cuándo se conoce su OHLC completo).
- **Disponibilidad**: cuándo el proveedor la entrega.
- **Confirmación**: cuándo el evento (pivote, BOS) queda confirmado por `window` velas.
- **Análisis**: instante `as_of` del snapshot.

Regla de prefijo: incorporar velas posteriores a `as_of` no puede modificar el resultado histórico del
instante. Se demuestra con tests de prefijo (REF-10): recalcular con más velas no cambia el
resultado del instante.

Violaciones típicas e impedimentos:
- Usar `high/low` de la vela en curso → impedido por `SnapshotFactory` (rechazo `SnapshotNotClosed`).
- Usar pivotes no confirmados → impedido por `select_usable_bars` (herencia [HECHO]).
- Usar `timestamp` (apertura) como si fuera cierre → impedido por `bar_close_time` que usa
  `close_time_utc` [HECHO].

## 6. Repainting

- Política: sólo velas cerradas; los detectores no se recalculan sobre vela abierta.
- Detectores de mayor riesgo de repainting: BOS/CHOCH (si se permite vela abierta), Order Blocks,
  zonas de interés, FVG.
- Marcado de revisión de datos del proveedor: si una vela histórica se revisa, el snapshot
  afectado se invalida y se registra en auditoría.

## 7. Conflictos entre detectores

- Los conflictos se **registran en el `AnalysisContext`**, nunca se resuelven en silencio
  (herencia [HECHO] `engine/trend_conflict.py`: 3 fuentes, 2/3 → `partial_conflict` nunca `aligned`,
  supresión de dirección).
- La IA y el chat deben exponer los conflictos, no ocultarlos.

## 8. Tabla maestra resumen

| Detector | Estado evidencia heredado | Permisos heredados | Regla exacta verificada | Fase | REF |
|---|---|---|---|---|---|
| DET-01 Tendencia | (contexto) | contexto | Sí (parcial) | F3 | REF-02/03/10 |
| DET-02 Swing H/L | (contexto) | contexto | Sí | F3 | REF-01/02/05 |
| DET-03 BOS | STRUCTURE_V2 BLOCKED | ninguno | Sí | F3 | REF-01/02/04/10 |
| DET-04 CHOCH | STRUCTURE_V2 BLOCKED | ninguno | Sí | F3 | REF-03/10 |
| DET-05 Liquidity Sweep | LIQUIDITY context_only | DRAW | Sí | F4 | REF-04/05/11 |
| DET-06 Equal Highs | (contexto) | contexto | Parcial | F4 | REF-05/06 |
| DET-07 Equal Lows | (contexto) | contexto | Parcial | F4 | REF-05/06 |
| DET-08 FVG | FVG none | ninguno | Sí | F4 | REF-06/11 |
| DET-09 Order Blocks | SUPPLY_DEMAND none | ninguno | No (DP-06) | F4 | REF-04/06 |
| DET-10 Imbalances | (ninguno) | pendiente | No (DP-06) | F4 | REF-06 |
| DET-11 Impulsos | (ninguno) | pendiente | Parcial | F3 | REF-01/07 |
| DET-12 Retrocesos | (ninguno) | pendiente | No (DP-06) | F3 | REF-07/08 |
| DET-13 Breakouts | (ninguno) | pendiente | Parcial | F3 | REF-01/11 |
| DET-14 Falsas rupturas | (ninguno) | pendiente | Parcial | F3 | REF-06/11 |
| DET-15 Soportes/Resistencias | Structure V1 contexto | contexto | No (DP-06) | F3 | REF-02/05/06 |
| DET-16 Zonas de interés | SUPPLY_DEMAND none | ninguno | No (DP-06) | F4 | REF-04/06 |

## 9. Criterios de aceptación de la capa

1. Los 16 detectores tienen especificación con la tabla estándar.
2. Las reglas no aprobadas figuran como `REGLA PENDIENTE DE APROBACIÓN (DP-06)`.
3. La matriz de evaluación heredada está completa (REUSE/REWRITE/ISOLATE/REJECT).
4. La protección anti-lookahead está documentada (campos, timestamps, prefijo).
5. El repainting está documentado por detector.
6. Los conflictos se registran, no se resuelven en silencio.
7. `engines/` no contiene segundas implementaciones (D-012).
8. Ningún detector está declarado cerrado (DP-03).
9. Los casos de prueba referencian REF-01..REF-12.
10. Las restricciones heredadas D-008 se conservan.

## 10. Riesgos

| Riesgo | Mitigación |
|---|---|
| Reglas inventadas por presión | Marca explícita DP-06; revisión humana. |
| Repainting por vela abierta | Política de sólo velas cerradas + tests. |
| Lookahead accidental | Tests de prefijo (REF-10). |
| Sobredetección / falsos positivos | Casos de referencia con datos reales. |
| Detectores bloqueados usados como evidencia | EvidenceGate irrompible + architecture tests. |
| Dependencia de ATR para amplitud | Documentado; parámetro versionado. |

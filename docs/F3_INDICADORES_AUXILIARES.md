# Indicadores técnicos auxiliares en la UI local (`feat/f3-indicadores`)

Documento de entrega de la tarea encargada por el propietario: visualizar en la
interfaz local de `ami-next` **EMA20, EMA50, SMA20, RSI14, MACD (12, 26, 9)** y
**volatilidad 20 días anualizada**, calculados en el backend Python y mostrados
como **evidencia auxiliar** (CMP-32, contrato C-09 auxiliar; doc `10` §2), nunca
como detectores ni como señales de compra/venta.

Este documento es independiente y **no modifica `docs/plan/*`**. Las desviaciones
respecto al roadmap y a las decisiones de gobernanza se declaran explícitamente en
la sección 8.

---

## 1. Alcance y reglas cumplidas

- **Rama y base**: `feat/f3-indicadores`, creada desde `feat/f2-binance-ui`
  (`dd58443`). Sin `push`, sin `merge`, un único commit de entrega.
- **Aislamiento de proyectos**: todos los cambios están en
  `C:\workspace\ami-next`. El proyecto de referencia AMI v1
  (`C:\workspace\AQM-ERP\ai-market-intelligence`) se consultó **únicamente en
  lectura** en `backend/app/engine/indicators.py` y `analyzer.py`
  (`_periods_per_year`). Nunca se importó, ejecutó ni modificó código de `AQM-ERP`,
  ni se leyó `.env` alguno.
- **Solo velas cerradas del snapshot**: `build_indicators_payload` recibe
  exclusivamente `MarketSnapshot | None` y lee `snapshot.bars` (cierres
  `bar.close`). Nunca recibe `EngineResult`, `MarketPreview` ni `open_bar`.
  `MarketDataEngine` ya excluye la vela abierta de `snapshot.bars` y la deposita en
  `preview.open_bar` (D-014).
- **Datos insuficientes**: cuando un indicador no alcanza su mínimo de cierres (o
  no hay snapshot), su texto en pantalla es exactamente **`no disponible`**, con
  `value = null` en el DTO y un `reason` explicativo en backend. Nunca se fabrican
  valores ni se interpolan huecos.
- **Sin señales de compra/venta**: no se emiten recomendaciones, órdenes,
  `trading_implemented` ni lógica de decisión. Los niveles 30/50/70 del RSI se
  dibujan únicamente como referencia visual y así se indica en la UI.
- **Sin dependencias nuevas ni CDN**: solo biblioteca estándar (`decimal`, `typing`,
  `dataclasses`) y SVG/DOM nativos ya presentes en la UI local.
- **Sin cambios en hash ni en snapshot**: `canonical.py`, `Snapshot`,
  `SnapshotFactory` y `snapshot.py` están intactos. `content_hash` sigue teniendo
  formato `sha256:<64 hex>` (71 caracteres) y `snapshot_id` prefijo `snap-`.
  Los indicadores son un bloque derivado adicional en la respuesta JSON
  (`payload["indicators"]`) y **no** entran en el payload canónico del snapshot.

---

## 2. Ubicación en la arquitectura

| Capa | Archivo | Responsabilidad |
| --- | --- | --- |
| Dominio (puro) | `src/ami_next/domain/indicators/technical.py` | Fórmulas puras sobre `Sequence[Decimal]` con `localcontext()` a 28 dígitos significativos. Sin I/O, sin reloj, sin floats, sin efectos laterales (T-27, T-31). |
| Dominio (puro) | `src/ami_next/domain/indicators/auxiliary.py` | Dataclasses `@dataclass(frozen=True, slots=True)` (`IndicatorValue`, `AuxiliaryIndicators`) y `compute_auxiliary_indicators` (T-30). |
| Aplicación | `src/ami_next/application/services/indicators_service.py` | Orquestación sobre `snapshot.bars`, regla `periods_per_year`, conversión a DTO JSON-serializable y cadenas `display` ya formateadas. |
| Interfaces (HTTP) | `src/ami_next/interfaces/web.py` | Añade la clave `"indicators"` en `_serialize_result` llamando a `build_indicators_payload(snapshot, ...)`. |
| Interfaces (estáticos) | `src/ami_next/interfaces/static/{index.html,app.js,app.css}` | Navegación «Indicadores» activa, toggles de overlays, tarjetas, paneles RSI/MACD, tabla de fórmulas en pantalla y consumo puro del DTO. |

**Frontend consumidor (D-009 / ARQ-024)**: `app.js` no contiene fórmulas de
indicadores (no hay `Math.sqrt`, medias de ganancias/pérdidas, recurrencias EMA ni
desviaciones típicas). Para las coordenadas SVG convierte a número los textos
decimales que ya envía el backend (`Number(v)`) y posiciona puntos/barras; los
valores mostrados en tarjetas, etiquetas y tooltip proceden de `display` y
`*_display` ya formateados por Python. Un test de interfaz verifica la ausencia de
tokens de cálculo de indicadores en `app.js`.

---

## 3. Fórmulas, inicialización y umbrales exactos

Sea `C_0, C_1, ..., C_{n-1}` la secuencia de cierres de `snapshot.bars` en orden
cronológico (ya validada y ordenada por `SnapshotFactory`). Toda la aritmética se
realiza en `Decimal` dentro de `with localcontext() as ctx: ctx.prec = 28`.

### 3.1 SMA20 (`sma`, `sma_series`)

- **Fórmula**: media aritmética de la ventana móvil de `w = 20` cierres:
  `SMA_i = (sum(C_{i-19} ... C_i)) / 20` para `i >= 19`.
- **Inicialización**: no es recursiva; no requiere semilla. Se calcula directamente
  sobre la ventana de 20 cierres terminada en `i`.
- **Mínimo de cierres**: `20`. Con `n < 20` el escalar es `None` («no disponible»).
- **Serie**: longitud `n`; `None` para `i < 19`; en `i >= 19` la media de la
  ventana terminada en `i`.

### 3.2 EMA20 y EMA50 (`ema`, `ema_series`)

- **Fórmula**: `alpha = Decimal(2) / Decimal(span + 1)` con `span = 20` (`alpha = 2/21`)
  o `span = 50` (`alpha = 2/51`).
  Recurrencia: `EMA_0 = C_0`, `EMA_i = alpha * C_i + (1 - alpha) * EMA_{i-1}`.
- **Inicialización / semilla**: **primer cierre del snapshot (`EMA_0 = C_0`)**,
  idéntica a la función `ema_series` de AMI v1. No se usa SMA inicial de `span`
  elementos (eso alteraría los valores).
- **Mínimo de cierres (valor escalar)**: `n >= span` (`20` para EMA20, `50` para
  EMA50), igual que `compute_indicators` de v1. Con `n < span`, escalar `None`.
- **Serie para gráficos**: longitud `n`; `None` para `i < span - 1` (índices
  `0..18` en EMA20, `0..48` en EMA50, ocultando el tramo de calentamiento visual).
  **Importante**: el primer punto dibujado en `i = span - 1` no es una media simple
  reiniciada, sino el valor exacto de la recurrencia continua desde `EMA_0 = C_0`.

### 3.3 RSI14 — suavizado de Wilder (`rsi_series`)

- **Fórmula**: con `period = 14` y deltas `d_j = C_j - C_{j-1}`:
  - Ganancia `g_j = max(d_j, 0)`, pérdida `l_j = max(-d_j, 0)`.
  - Semilla en la vela `i = 14` (15.º cierre), tras 14 deltas (`j = 1..14`):
    `avg_gain_14 = (sum g_1..g_14) / 14`, `avg_loss_14 = (sum l_1..l_14) / 14`
    (media simple inicial).
  - Para `i > 14` (delta `d_i = C_i - C_{i-1}`):
    `avg_gain_i = (avg_gain_{i-1} * 13 + g_i) / 14`,
    `avg_loss_i = (avg_loss_{i-1} * 13 + l_i) / 14`.
  - `RS = avg_gain / avg_loss`, `RSI = 100 - 100 / (1 + RS)`.
- **Casos límite**: si `avg_loss == 0` y `avg_gain == 0` (serie plana) → `50`;
  si `avg_loss == 0` y `avg_gain > 0` (solo subidas) → `100`; si `avg_gain == 0` y
  `avg_loss > 0` → `0` (resultado natural de la fórmula).
- **Mínimo de cierres**: `15` (`period + 1`).
- **Serie**: longitud `n`; `None` para `i < 14`; valores RSI en `i >= 14`.

### 3.4 MACD (12, 26, 9) con histograma real (`macd_series`)

- **Fórmula**:
  - `EMA12` y `EMA26` calculadas sobre los cierres con las mismas semillas de 3.2
    (`EMA_0 = C_0`, `alpha_12 = 2/13`, `alpha_26 = 2/27`).
  - Línea MACD: `line_i = EMA12_i - EMA26_i` a partir del índice `slow - 1 = 25`
    (vela 26), donde ambas EMA ya acumulan 26 cierres desde la semilla `C_0`.
  - Señal: EMA de periodo `signal = 9` (`alpha_sig = 2/10`) de la línea MACD, con
    **semilla en el primer valor de la línea**:
    `sig_25 = line_25` (no media simple inicial), y para `i > 25`:
    `sig_i = alpha_sig * line_i + (1 - alpha_sig) * sig_{i-1}`.
  - **Histograma real**: `hist_i = line_i - sig_i` (en `i = 25` vale exactamente
    `0`). Es el histograma definido en doc `10` §2 y v1, no un indicador distinto.
- **Mínimo de cierres**: `slow + signal - 1 = 26 + 9 - 1 = 34` cierres (igual que
  v1 `macd_series` y doc `10` §2). Con `n < 34`, **las tres series completas son
  `None`** y los tres valores escalares (línea, señal, histograma) son «no disponible».
- **Serie** (cuando `n >= 34`): longitud `n`; `None` para `i < 25`; valores válidos
  en `i = 25 .. n-1`.
- **Tarjeta**: el valor principal (`value` / `display`) es la **línea MACD** (como
  la clave `macd` de v1 `compute_indicators`), acompañado de campos `signal`,
  `signal_display`, `histogram` y `histogram_display` también visibles en la
  tarjeta y en la cabecera del panel MACD.

### 3.5 Volatilidad 20d anualizada (`volatility_20d`, `simple_returns`, `sample_std`)

- **Retornos simples**: `r_k = C_k / C_{k-1} - 1` para `k >= 1` (si algún `C_{k-1}`
  fuese `0` se omite ese retorno por defensa; `Candle` ya exige precios positivos).
- **Fórmula**: sobre los **últimos 20 retornos** (`r` de longitud 20):
  - media `m = sum(r) / 20`;
  - varianza muestral con divisor `N - 1` (`ddof = 1`): `var = sum((x - m)^2) / 19`;
  - desviación típica `s = var.sqrt()` (raíz cuadrada `Decimal`);
  - `vol_anual = s * Decimal(periods_per_year).sqrt()`.
- **Unidad**: ratio adimensional (`0.45` = 45 % anualizado). `value` y `series` en
  el DTO llevan el ratio; `display` lo presenta en porcentaje (`"XX.XX %"`, p. ej.
  `0.4532` → `"45.32 %"`).
- **Mínimo de cierres**: **21** cierres (que producen 20 retornos simples). Con
  `n = 20` hay solo 19 retornos → «no disponible».

### 3.6 Annualización: 365 frente a 252 (`resolve_periods_per_year`)

Replica la convención de `analyzer._periods_per_year` de v1 en el ámbito diario:

- **`365`** (cripto spot 24/7, 365 días de calendario) cuando `interval == "1d"` y
  (`source == "binance"` o el símbolo en mayúsculas termina en `USDT` o `USDC`).
- **`252`** (convención de sesiones de renta variable) en cualquier otro caso
  (p. ej. CSV de acciones `AAPL`, o intervalos no diarios).
- El servicio admite `periods_per_year` explícito opcional (entero `>= 1`) para
  pruebas; en la ruta web se resuelve con la regla anterior. En la UI se muestra el
  factor aplicado (`anualizacion vol: 365/ano` o `252/ano`).

### 3.7 Convención de alineación de series y precisión

- **Alineación a velas**: todas las series devueltas por dominio y DTO tienen
  exactamente longitud `len(snapshot.bars)` (`n`), con `null` JSON (`None` en
  Python) en posiciones de calentamiento. Así el índice `i` de cualquier serie
  corresponde a la vela `i` del gráfico de precio, sin desplazamientos en JS.
- **Corte visual de EMA**: en v1 `ema_series` devuelve valores desde `i = 0` porque
  la semilla es `C_0`. Aquí mantenemos la **misma recurrencia y semilla**, pero la
  serie gráfica publica `None` en `i < span - 1` para no pintar como «EMA20» los
  primeros 19 puntos aún sin ventana completa. Para cada `i >= span - 1`, el valor
  coincide con `ema_series_v1(closes, span)[i]`.
- **MACD por debajo de 34 cierres**: aunque `line_25` matemáticamente existiría con
  26 cierres, la convención de v1 (y doc `10` §2) descarta el MACD completo cuando
  `n < 34` para no presentar una señal EMA9 sin ventana mínima; por eso se anulan
  también las posiciones `25..n-1` cuando `n < 34`.
- **Precisión**: cálculo en `Decimal` base 10 con `prec = 28` dígitos significativos
  (no binario flotante). En el DTO, `value` y las series numéricas viajan como
  strings exactos en notación fija (`format(d, "f")`) o `null`. Los campos `display`
  usan redondeo `ROUND_HALF_UP` en contexto de 50 dígitos:
  - RSI14: 2 decimales.
  - Volatilidad: porcentaje con 2 decimales y sufijo ` %`.
  - EMA/SMA/MACD: 2 decimales si `|x| >= 1000`, 4 si `|x| >= 1`, 6 si `|x| < 1` (con
    ampliación a 10 decimales si un valor no nulo redondeara a `0.000000`).

---

## 4. Contrato del DTO (`payload["indicators"]`)

Construido por `build_indicators_payload` en
`src/ami_next/application/services/indicators_service.py`:

- Campos raíz: `available` (`bool`), `snapshot_id`, `last_closed_day` (fecha de
  apertura UTC de la última vela cerrada, `YYYY-MM-DD`), `n_bars`, `interval`,
  `periods_per_year`, `precision` (`"decimal"`), `unavailable_label`
  (`"no disponible"`).
- `cards`: lista ordenada de 6 tarjetas (`ema20`, `ema50`, `sma20`, `rsi14`, `macd`,
  `volatility_20d`), cada una con `key`, `label`, `value` (string decimal o `null`),
  `display` (string listo para pintar, `"no disponible"` si falta dato), `available`,
  `n_bars`, `required_bars`, `reason`, `unit`. La tarjeta `macd` añade `signal`,
  `signal_display`, `histogram`, `histogram_display`.
- `overlays`: diccionario `ema20`, `ema50`, `sma20` con `label`, `available`,
  `display`, `reason`, `required_bars`, `color` y `series` / `series_display`
  (listas de longitud `n` con `None`/`"no disponible"` en calentamiento; listas
  vacías si no hay snapshot).
- `rsi`: `label`, `available`, `value`, `display`, `n_bars`, `required_bars`,
  `reason`, `series`, `series_display`.
- `macd`: `label`, `available`, `value`, `display`, `signal`, `signal_display`,
  `histogram`, `histogram_display`, `n_bars`, `required_bars`, `reason`,
  `line_series`, `signal_series`, `histogram_series` y sus equivalentes
  `*_series_display`.

**Sin snapshot (`snapshot is None`)**: por ejemplo cuando la calidad es `error` o
`unknown`, o hay error de validación procesado como informe sin snapshot,
`available` es `False`, `n_bars` es `0`, todas las series son `[]` y las 6 tarjetas
muestran `"no disponible"` con motivo `"sin snapshot de velas cerradas"`.
**Snapshot presente pero corto** (incluso con calidad `stale` o `insufficient`, que
sí generan snapshot): cada indicador se evalúa individualmente frente a su
`required_bars` y muestra su motivo concreto con plantilla literal
`"{label} requiere >= {required} cierres (hay {n})"` (por ejemplo
`"EMA 50 requiere >= 50 cierres (hay 20)"`).

---

## 5. Interfaz de usuario

1. **Barra lateral**: el elemento «Indicadores» es ahora un enlace activo
   (`<a id="nav-indicators" href="#indicadores">`), sin clase `soon`, sin etiqueta
   `pronto` y sin `aria-disabled`. «Analisis» apunta a `#top`. Al hacer clic o
   cambiar el hash se sincroniza la clase `active` y `aria-current`. Las demás
   entradas bloqueadas («Estructura», «Liquidez», etc.) siguen intactas como `pronto`.
2. **Toggles sobre el gráfico de precio**: dentro de `#chart-wrap` hay tres casillas
   marcadas por defecto (`#toggle-ema20`, `#toggle-ema50`, `#toggle-sma20`).
   Al marcar/desmarcar se redibuja localmente el SVG con las series del último DTO
   **sin volver a llamar a `/api/report` ni recalcular indicadores**. El rango
   vertical del gráfico incluye las líneas activas. Si una casilla está marcada
   pero el indicador no está disponible (p. ej. EMA50 con 20 velas), no se dibuja su
   línea y se muestra una nota explicativa con «no disponible» (`#overlay-status`).
3. **Sección `#indicadores`**: seis tarjetas con valor, motivo cuando falta dato,
   mínimo requerido y cierres disponibles; en MACD también señal e histograma.
4. **Panel RSI (14)**: SVG con escala fija `0–100`, líneas de referencia en
   `0, 30, 50, 70, 100` y polilínea de la serie `rsi14` (`null` omitidos). Cuando no
   está disponible se oculta el SVG y se muestra el bloque `no disponible` con el
   motivo. Nota visible: los niveles 30/50/70 no son reglas de compra o venta.
5. **Panel MACD (12, 26, 9)**: SVG con escala simétrica alrededor de cero, línea
   cero, barras del histograma real (`data-series="macd-histogram"`), polilínea de
   línea MACD (`macd-line`) y de señal (`macd-signal`), leyenda y valores actuales
   formateados por backend. Si no está disponible (`n < 34` o sin snapshot), se
   muestra `no disponible` con motivo y el SVG queda oculto (`[hidden]` protegido en
   CSS con `display: none !important`).
6. **Tooltip de detalle**: al pasar el cursor sobre precio, volumen, RSI o MACD se
   muestran los valores de EMA20/EMA50/SMA20 (o «oculta» si el toggle está
   desactivado), RSI14 y MACD línea/señal/histograma en esa misma vela `i`, tomados
   de `*_display` del DTO.
7. **Documentación en la propia UI**: bloque `<details open class="formula-docs">`
   con tabla de fórmulas, semillas/inicialización, mínimos de cierres, regla 365/252,
   convención de calentamiento `null` y precisión `Decimal` de 28 dígitos.

---

## 6. Comparación con AMI v1 y diferencias encontradas

### 6.1 Método (sin ejecutar ni importar v1)

Por la restricción de aislamiento, los tests **nunca** importan ni ejecutan código
de `AQM-ERP`. En `tests/unit/domain/test_indicators_v1_equivalence.py` se
reimplementaron de forma independiente en `float` (IEEE-754 binario64) las
ecuaciones leídas en modo solo lectura de
`backend/app/engine/indicators.py` (`sma`, `ema_series`, `rsi_series`,
`macd_series`, `pct_changes`, `sample_std` y el bloque escalar de
`compute_indicators`) y la regla `analyzer._periods_per_year`.

### 6.2 Qué coincide exactamente (semántica y disponibilidad)

- Misma **semilla EMA** (`C_0`), mismo `alpha = 2/(span+1)` y misma recurrencia.
- Mismo **umbral escalar de EMA** (`n >= span` para EMA20/EMA50).
- Mismo **RSI Wilder**: semilla por media simple de 14 deltas, suavizado posterior
  `(avg*(period-1) + x)/period`, reglas `50` (plano) y `100` (`avg_loss == 0`).
- Mismo **MACD**: mínimo `34` (`slow + signal - 1`), línea desde `i = 25` como
  `EMA12 - EMA26` (ambas sembradas en `C_0`), señal sembrada en `line[25]`
  (`sig[25] = line[25]`), histograma = `linea - senal`.
- Misma **volatilidad 20d**: retornos simples `cur/prev - 1`, últimos 20 retornos,
  `ddof = 1`, `sqrt(ppy)`, mínimo `21` cierres.
- Misma **convención 365/252** para `1d` cripto vs resto.
- **Paridad de disponibilidad 100 %**: para los 6 indicadores, en todas las formas de
  serie y longitudes probadas, `available` en `ami-next` coincide exactamente con
  `(valor_ref is not None)` de la referencia v1.

### 6.3 Diferencias explícitas y justificadas

1. **Base numérica (`Decimal` frente a `float`)**: `ami-next` opera en `Decimal`
   base 10 con 28 dígitos significativos y `Decimal.sqrt()`; v1 opera en `float`
   binario64 y `math.sqrt`. Por ello no son idénticos bit a bit, pero coinciden
   dentro del error de redondeo binario (órdenes de magnitud `1e-16` a `1e-15`
   relativos en precios y RSI, acumulado en recurrencias). En el **histograma MACD
   cuando cruza cero** (`line ≈ signal`), el valor absoluto es minúsculo y el
   *error relativo* entre dos representaciones puede ser grande (`~1e-6` en casos
   muy próximos a cero) aunque el **error absoluto** sea despreciable
   (`<= 2.8e-11` en el corpus medido). Por eso los tests usan tolerancia conjunta
   `abs(a-b) <= abs_tol + rel_tol*abs(b)` (y en RSI series `1e-11`).
2. **Formato/alineación de las series**:
   - `ami-next` devuelve series de longitud `n` con `None` en calentamiento;
     v1 `rsi_series` y `macd_series` devuelven listas **cortas** (de longitudes
     `n - 14` y `n - 25` respectivamente, cuando superan el mínimo). El punto `i`
     de `ami-next` (`i >= 14` para RSI, `i >= 25` para MACD con `n >= 34`) coincide
     con el elemento `i - 14` / `i - 25` de la lista corta de v1.
   - En EMA, v1 `ema_series` expone valores desde `i = 0` mientras `ami-next` pone
     `None` en `i < span - 1` (calentamiento gráfico) y coincide punto a punto con
     v1 para todo `i >= span - 1`. Para `sma` v1 solo expone función escalar;
     `ami-next` expone además `sma_series` con la media móvil en cada `i >= 19`.
   - En MACD con `n < 34` ambos dejan de ofrecer el indicador (v1 listas vacías y
     escalar `None`; `ami-next` escalares `None` y series completas de `None`).
3. **Alcance de indicadores**: v1 `compute_indicators` calcula además
   `trend_position`, medias adicionales (`MA7/25/99`, `EMA200` según ventana),
   bandas de Bollinger, ATR, drawdown, VaR/ES, Sharpe, etc. Aquí se implementan
   **únicamente los 6 indicadores solicitados** más la señal e histograma del MACD
   necesarios para su panel. No se implementan ATR ni baselines de volumen (ver §8).
4. **Sin reordenación interna**: las funciones puras de `domain/indicators`
   consumen la secuencia recibida tal cual (no ordenan ni deduplican cierres).
   La ordenación temporal, ausencia de solapamientos y carácter cerrado de las
   velas las garantiza `SnapshotFactory` antes de construir el snapshot. Las
   funciones de v1 tampoco reordenan `closes`.

### 6.4 Resultados medidos de concordancia

- Suite de equivalencia automatizada: 7 formas de serie (tendencia alcista,
  tendencia bajista, oscilatoria, plana, escala BTC ~95 000, precios pequeños
  ~0.5, mixta) × 14 longitudes en los bordes (`1, 14, 15, 19, 20, 21, 33, 34, 35,
  49, 50, 51, 80, 120`) × `periods_per_year ∈ {365, 252}`, comparando los 6
  escalares + señal e histograma MACD y todas las posiciones válidas de las 7
  series (`EMA20`, `SMA20`, `RSI14`, `MACD línea/señal/histograma`), más
  equivalencia con `ema_series` desde `i=19` y verificación de `None` en
  calentamiento.
- Medición adicional sobre un corpus denso de **95 longitudes distintas entre 1 y
  260** (incluyendo todos los umbrales exactos) × **7 formas de serie** × **2 factores
  de anualización (365 y 252)** (1 330 combinaciones serie/longitud/factor):

| Magnitud | Máx. diferencia absoluta (`Decimal` vs `float` v1) | Máx. diferencia relativa |
| --- | --- | --- |
| SMA20 (escalar y serie) | `2.910e-11` (precios ~`95000`) | `4.387e-16` |
| EMA20 (escalar y serie) | `2.910e-11` | `6.582e-16` |
| EMA50 (escalar) | `8.731e-11` | `1.315e-15` |
| RSI14 (escalar y serie) | `5.258e-13` (en escala 0–100) | `9.004e-15` |
| MACD línea (escalar y serie) | `4.732e-11` | `2.994e-11` (serie) / `3.481e-12` (escalar) |
| MACD señal (escalar y serie) | `3.170e-11` | `8.023e-11` |
| MACD histograma real (escalar y serie) | `2.781e-11` | `4.563e-06` solo en cruces casi exactos por cero (abs < `3e-11`) |
| Volatilidad 20d anualizada (escalar) | `1.190e-15` (ratio) | `1.642e-12` |

Todas las comparaciones pasan holgadamente con `abs_tol = 1e-9` y `rel_tol = 1e-11`
(`1e-11` en RSI).

---

## 7. Pruebas añadidas y ejecución

Se añadieron 4 archivos de prueba nuevos (sin modificar ningún archivo de prueba
existente):

1. `tests/unit/domain/test_indicators.py`:
   - Valores calculados a mano exactos: SMA (`1..20` → `10.5`, ventana `(19*2+42)/20 = 4`),
     EMA con `span=3` y `alpha=0.5` (`13.75`, `16.375` en `i=2,3` comprobando que la
     serie desde `span-1` conserva la semilla `C_0`), EMA20 con 19 cierres en 100 y
     último en 120, cadena RSI Wilder exacta con `period=2` sobre `[10,16,14,12,11]`
     → `75, 50, 37.5`, RSI `100/0/50` y recurrencia posterior `650/7`, MACD con
     `fast=3, slow=7, signal=3` calculado término a término (línea `1.481689453125`,
     señal sembrada igual a línea en `i=6`, histograma `0` en semilla y
     `0.062835693359375` en el siguiente paso), volatilidad con `window=3` sobre
     retornos exactos `0.1, 0.2, 0.3` → `1` con `ppy=100` y `2` con `ppy=400`.
   - Fronteras exactas de cierres (`14/15` RSI, `19/20` SMA y EMA20, `20/21`
     volatilidad, `33/34` MACD, `49/50` EMA50).
   - Propiedad de prefijo / anti-lookahead: para prefijos de longitudes
     `5, 15, 20, 21, 34, 50, 80` de una serie de 120, cada serie del prefijo es
     exactamente el prefijo de la serie completa y cada escalar disponible iguala
     el punto `n-1` de la serie completa.
   - Inmutabilidad de dataclasses (`FrozenInstanceError`), rechazo de `float`,
     `int`, `str`, `NaN`, `Infinity`, parámetros inválidos y finitud de salidas
     extremas (`1e-12` frente a `1e12`).
2. `tests/unit/domain/test_indicators_v1_equivalence.py`: equivalencia
   independiente con fórmulas v1 en `float` descrita en §6 (sin importar `AQM-ERP`).
3. `tests/unit/application/test_indicators_service.py`:
   - Snapshots reales construidos con `SnapshotFactory`.
   - Estructura y serialización JSON estricta (`allow_nan=False`) del DTO.
   - `snapshot=None` → las 6 tarjetas `"no disponible"` y series vacías.
   - Tabla exhaustiva de umbrales para `n ∈ {0,3,14,15,19,20,21,33,34,49,50}`.
   - Invariancia de `snapshot_id`, `content_hash`, `recomputed_hash` y `payload()`
     tras calcular indicadores; `derive_identity(snap.payload())` sin cambios.
   - Regla `resolve_periods_per_year` (365 vs 252) y proporcionalidad `sqrt(ppy)`.
   - **Prueba end-to-end anti-vela abierta**: CSV con 40 velas cerradas + 1 vela
     abierta cuyo cierre cambia de `131` a `99999`. La respuesta de
     `build_report_payload` produce `indicators`, `snapshot_id` y `content_hash`
     **idénticos** en ambos casos (`n_bars = 40`, última vela cerrada correcta).
4. `tests/unit/interfaces/test_web_indicators.py`:
   - Formato de hash (`sha256:[0-9a-f]{64}`, longitud 71) y `snapshot_id` (`snap-`)
     intactos en la respuesta enriquecida.
   - Servidor HTTP local real (`POST /api/report`) con `bars=20` sobre CSV de 100
     filas: `n_bars=20`, EMA20/SMA20/RSI14 disponibles y EMA50/MACD/Vol20d
     exactamente `"no disponible"`.
   - Umbrales en respuesta web para `n ∈ {20, 21, 33, 34, 50}` y respuesta de error
     422 sin indicadores inventados.
   - Análisis del DOM estático de `index.html` (enlace `nav-indicators` activo sin
     `soon`/`pronto`/`aria-disabled`, checkboxes marcados, 6 tarjetas iniciales con
     texto exacto `"no disponible"`, SVGs y documentación de fórmulas), CSS
     `[hidden]` sin CDN, y `app.js` sin fórmulas de indicadores.

**Resultado de la ejecución completa** (con `-p no:cacheprovider` y `--basetemp`
externo para no escribir en `.pytest_cache` del repositorio):

- Tests de arquitectura: **118 passed** (0 violaciones T-01..T-34).
- Suite completa: **1090 passed**, 0 fallos (línea base previa en `dd58443`: 1006).

---

## 8. Desviaciones de gobernanza, roadmap y alcance (declaración explícita)

Estas desviaciones se asumen únicamente porque el propietario autorizó de forma
expresa esta tarea concreta en `ami-next`. No se modifica `docs/plan/*` ni se
declaran cerradas decisiones o puertas que sigan abiertas:

1. **Nombre de la rama frente a «F3» del roadmap**: la rama se llama
   `feat/f3-indicadores` por etiqueta de tarea indicada por el propietario, **no**
   por la fase F3 del roadmap (`17_IMPLEMENTATION_ROADMAP.md` §3 F3 = *Estructura
   del precio*, puerta `responsable dominio` y bloqueo `DP-06`). Esta entrega **no
   implementa ni toca detectores, estructura de precio ni reglas DP-06/DP-03**.
2. **Relación con la fase F5 del roadmap**: en `17` §3 (líneas 102–112) y §4
   (línea 195), F5 es «Indicadores y contexto compartido» con entregables
   `IndicatorsEngine + AnalysisContextEngine`, dependencias `F2, F4`, puerta
   `propietaria` y bloqueos `—`. Esta tarea entrega **solo un subconjunto parcial
   de indicadores auxiliares** (6 indicadores puros en `domain/indicators` + DTO +
   UI local) y **no** implementa `IndicatorsEngine` como motor de fase, ni
   `AnalysisContextEngine`, ni `AnalysisContext` («contexto único»). **No se declara
   completada F5** ni se adelanta F4/F6/F7/F8 en el plan documental.
3. **F0 formalmente abierto y puertas `DP-*`**: en `17` §4 la puerta de F0 exige
   «Expediente aprobado» con bloqueos `DP-01..DP-07`, y en `20_DECISION_LOG.md`
   `DP-03` y `DP-06` siguen `[PENDIENTE]`. Esta tarea se ejecuta por **autorización
   expresa directa del propietario** sobre la rama indicada, sin cerrar F0 ni ningún
   `DP-*`.
4. **ARQ-015 / BRECHA-024 / R-041 (ATR, MACD y baselines de volumen)**: en
   `28_ARCHITECTURE_GAP_RESOLUTION_PLAN_v0.4.md` (líneas 365 y 395) `ARQ-015` es de
   severidad ALTA y estado `PARCIAL`, por semánticas incompatibles entre capas para
   ATR, MACD y baselines de volumen. El catálogo `04_COMPONENT_CATALOG.md` (CMP-32)
   menciona «EMA, RSI, MACD, ATR, volumen».
   - Para **MACD** se aplica la fórmula estándar ya alineada en doc `10` §2 y en v1
     (`EMA12 - EMA26`, señal EMA9 con semilla en el primer punto de línea,
     histograma real, mínimo 34, precisión decimal), quedando documentada aquí de
     forma unívoca.
   - **ATR y baselines de volumen no se implementan** en esta entrega: no estaban
     entre los 6 indicadores autorizados y anticipar su semántica invadiría la
     decisión pendiente de `ARQ-015`/`BRECHA-024`/`R-041`. Por tanto `ARQ-015` **no
     se cierra** con este trabajo.
5. **D-009 / ARQ-024 (frontend consumidor de DTO)**:
   - `D-009` («Reglas duplicadas del frontend fuera de Fase 0») sigue registrada
     como deuda `[APROBADO]` en `20_DECISION_LOG.md` y asociada a F8 en `17` §4.
   - `ARQ-024` aparece `CUBIERTO` en documentación (`28` línea 374) con la nota
     «falta ejecutar el frontend DTO/architecture test».
   - En esta entrega la sección de indicadores y los overlays **cumplen desde el
     diseño** D-009/ARQ-024 (cero fórmulas de indicadores en `app.js`, DTO ya
     formateado desde Python) y se añaden tests que lo verifican para esta vista,
     pero **no** se refactoriza ni cierra la deuda global del resto de la SPA, ni
     se modifica el estado de `ARQ-024` o `D-009` en `docs/plan`.
6. **Sin reclasificación de evidencia**: los valores calculados son evidencia
   técnica auxiliar derivada (`provenance` implícita de cálculo sobre snapshot) y
   no elevan la calidad de datos del snapshot ni sustituyen las limitaciones
   (`limitations`) del proveedor/origen.

---

## 9. Fuera de alcance y aspectos no verificados

- **No implementado**: ATR, baselines de volumen, bandas de Bollinger, VaR/ES,
  Sharpe, drawdown, `trend_position`, `MA7/25/99`/`EMA200`, `IndicatorsEngine`,
  `AnalysisContextEngine`, `AnalysisContext`, detectores de estructura/liquidez,
  escenarios, motor de decisión y cualquier señal u orden de compra/venta.
- **Sin trading real ni brókeres**: la aplicación sigue siendo exclusivamente de
  investigación y simulación local.
- **Verificación con red externa**: las pruebas automatizadas y la verificación en
  navegador se realizan con CSV locales deterministas (sin depender de red externa
  ni de disponibilidad de Binance). La ruta de Binance comparte exactamente la
  misma función `_serialize_result` y el mismo `snapshot.bars`, por lo que recibe
  el mismo DTO de indicadores, pero no se realizó una llamada en vivo a la API de
  Binance en esta entrega.

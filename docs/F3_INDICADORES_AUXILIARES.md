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
  `C:\workspace\ami-next`. Las fórmulas aquí documentadas son **autónomas**; no
  importan ni ejecutan código de ninguna versión anterior ni ejecuten c�digo de ninguna versi�n anterior.
  Cada indicador se define por sí mismo con precisión `Decimal` (28 dígitos).
- **Solo velas cerradas del snapshot**: `build_indicators_payload` recibe
  exclusivamente `MarketSnapshot | None` y lee `snapshot.bars` (cierres
  `bar.close`). Nunca recibe `EngineResult`, `MarketPreview` ni `open_bar`.
  `MarketDataEngine` ya excluye la vela abierta de `snapshot.bars` y la deposita en
  `preview.open_bar`.
- **Datos insuficientes**: cuando un indicador no alcanza su mínimo de cierres (o
  no hay snapshot), su texto en pantalla es exactamente **`no disponible`**, con
  `value = null` en el DTO y un `reason` explicativo en backend. Nunca se fabrican
  valores ni se interpolan huecos.
- **Sin señales de compra/venta**: no se emiten recomendaciones, órdenes, ni
  lógica de decisión. Los niveles 30/50/70 del RSI se dibujan únicamente como
  referencia visual y así se indica en la UI.
- **Sin dependencias nuevas ni CDN**: solo biblioteca estándar (`decimal`,
  `typing`, `dataclasses`) y SVG/DOM nativos ya presentes en la UI local.
- **Sin cambios en hash ni en snapshot**: `canonical.py`, `Snapshot`,
  `SnapshotFactory` y `snapshot.py` están intactos. `content_hash` sigue teniendo
  formato `sha256:<64 hex>` (71 caracteres) y `snapshot_id` prefijo `snap-`.
  Los indicadores son un bloque derivado adicional en la respuesta JSON
  (`payload["indicators"]`) y **no** entran en el payload canónico del snapshot.

---

## 2. Ubicación en la arquitectura

| Capa | Archivo | Responsabilidad |
| --- | --- | --- |
| Dominio (puro) | `src/ami_next/domain/indicators/technical.py` | Fórmulas puras sobre `Sequence[Decimal]` con `localcontext()` a 28 dígitos significativos. Sin I/O, sin reloj, sin floats, sin efectos laterales. |
| Dominio (puro) | `src/ami_next/domain/indicators/auxiliary.py` | Dataclasses `@dataclass(frozen=True, slots=True)` (`IndicatorValue`, `AuxiliaryIndicators`) y `compute_auxiliary_indicators`. |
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
- **Inicialización / semilla**: **primer cierre del snapshot (`EMA_0 = C_0`)**.
  La recurrencia incorpora toda la historia desde `C_0`; no se usa SMA inicial
  de `span` elementos (eso alteraría los valores).
- **Mínimo de cierres (valor escalar)**: `n >= span` (`20` para EMA20, `50` para
  EMA50). Con `n < span`, escalar `None`.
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
  - `EMA12` y `EMA26` calculadas sobre los cierres con `EMA_0 = C_0`,
    `alpha_12 = 2/13`, `alpha_26 = 2/27`.
  - Línea MACD: `line_i = EMA12_i - EMA26_i` a partir del índice `slow - 1 = 25`
    (vela 26), donde ambas EMA ya acumulan 26 cierres desde la semilla `C_0`.
  - Señal: EMA de periodo `signal = 9` (`alpha_sig = 2/10`) de la línea MACD, con
    **semilla en el primer valor de la línea**:
    `sig_25 = line_25` (no media simple inicial), y para `i > 25`:
    `sig_i = alpha_sig * line_i + (1 - alpha_sig) * sig_{i-1}`.
  - **Histograma real**: `hist_i = line_i - sig_i` (en `i = 25` vale exactamente
    `0`). Es el histograma definido en la documentación oficial, no un
    indicador distinto.
- **Mínimo de cierres**: `slow + signal - 1 = 26 + 9 - 1 = 34` cierres. Con
  `n < 34`, **las tres series completas son `None`** y los tres valores escalares
  (línea, señal, histograma) son «no disponible».
- **Serie** (cuando `n >= 34`): longitud `n`; `None` para `i < 25`; valores válidos
  en `i = 25 .. n-1`.
- **Tarjeta**: el valor principal (`value` / `display`) es la **línea MACD**,
  acompañado de campos `signal`, `signal_display`, `histogram` y
  `histogram_display` también visibles en la tarjeta y en la cabecera del panel MACD.

### 3.5 Volatilidad 20d anualizada (`volatility_20d`, `simple_returns`, `sample_std`)

- **Retornos simples**: `r_k = C_k / C_{k-1} - 1` para `k >= 1` (si algún
  `C_{k-1}` fuese `0` se omite ese retorno por defensa; `Candle` ya exige precios
  positivos).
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

## 8. Desviaciones de gobernanza, roadmap y alcance (declaración explícita)

Estas desviaciones se asumen únicamente porque el propietario autorizó de forma
expresa esta tarea concreta en `ami-next`. No se modifica `docs/plan/*` ni se
declaran cerradas decisiones o puertas que sigan abiertas:

1. **Nombre de la rama frente a fases del roadmap**: la rama se llama
   `feat/f3-indicadores` por etiqueta de tarea indicada por el propietario, **no**
   por una fase numérica del roadmap. Esta entrega **no** implementa detectores,
   estructura de precio ni reglas de decisión.
2. **Sin motor de indicadores ni contexto compartido**: no se implementa
   `IndicatorsEngine` ni `AnalysisContextEngine`; solo un subconjunto parcial de
   6 indicadores auxiliares en `domain/indicators` + DTO + UI local.
3. **F0 y puertas `DP-*`**: F0 sigue abierto; `DP-03` y `DP-06` pendientes. Esta
   tarea se ejecuta por **autorización expresa directa del propietario** sobre la
   rama indicada, sin cerrar F0 ni ningún `DP-*`.
4. **ARQ-015 / BRECHA-024 / R-041 (ATR, MACD y baselines de volumen)**: no se
   implementan ATR ni baselines de volumen en esta entrega; estaban fuera del
   alcance de los 6 indicadores autorizados. `ARQ-015` **no se cierra** con este
   trabajo.
5. **D-009 / ARQ-024 (frontend consumidor de DTO)**: la sección de indicadores y
   los overlays **cumplen desde el diseño** D-009/ARQ-024 (cero fórmulas de
   indicadores en `app.js`, DTO ya formateado desde Python) y se añaden tests que
   lo verifican para esta vista, pero **no** se refactoriza ni cierra la deuda
   global del resto de la SPA, ni se modifica el estado de `ARQ-024` o `D-009`
   en `docs/plan`.
6. **Sin reclasificación de evidencia**: los valores calculados son evidencia
   técnica auxiliar derivada y no elevan la calidad de datos del snapshot ni
   sustituyen las limitaciones (`limitations`) del proveedor/origen.

---

## 9. Fuera de alcance y aspectos no verificados

- **No implementado**: ATR, baselines de volumen, bandas de Bollinger, VaR/ES,
  Sharpe, drawdown, `trend_position`, `MA7/25/99`/`EMA200`, `IndicatorsEngine`,
  `AnalysisContextEngine`, `AnalysisContext`, detectores de estructura/liquidez,
  escenarios, motor de decisión y cualquier señal u orden de compra/venta.
- **Sin trading real ni brókeres**: la aplicación sigue siendo exclusivamente de
  investigación y simulación local.
- **Verificación con datos locales**: las pruebas automatizadas y la verificación
  en navegador se realizan con CSV locales deterministas (sin depender de red
  externa ni de disponibilidad de Binance).

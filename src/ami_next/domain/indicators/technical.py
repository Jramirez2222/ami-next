"""Formulas puras de indicadores tecnicos auxiliares (CMP-32, doc 10 par. 2).

Reglas transversales:
- Precision decimal (``Decimal`` con contexto local de 28 digitos significativos).
- Solo aritmetica sobre la serie de cierres recibida; el llamador decide que
  velas pasar (en la UI se pasan exclusivamente ``snapshot.bars`` cerrados).
- Sin look-ahead: el valor en el indice ``i`` solo depende de ``closes[0..i]``.
- Datos insuficientes: se devuelve ``None`` (nunca se inventan valores).
- Convencion de alineacion para graficos: todas las series devueltas tienen
  longitud ``len(closes)`` y ``None`` en las posiciones de calentamiento.

Detalle por formula (documentado tambien en docs/F3_INDICADORES_AUXILIARES.md):
- SMA(w): media aritmetica ``sum(C[i-w+1..i]) / w``; ``None`` si ``i < w - 1``
  (exige ``w`` cierres para el ultimo valor).
- EMA(s): ``alpha = 2/(s+1)``, semilla ``EMA_0 = C_0`` (primer cierre), recurrencia
  ``EMA_i = alpha*C_i + (1-alpha)*EMA_{i-1}``. La serie grafica devuelve ``None``
  en ``i < s - 1`` (calentamiento no dibujado) pero cada elemento no nulo en ``i``
  es la EMA recursiva exacta desde la semilla ``C_0``. El valor escalar exige
  ``n >= s`` cierres.
- RSI(period): Wilder (``alpha = 1/period``). Exige ``period + 1`` cierres
  (15 para period=14). Con 14 deltas iniciales (velas 1..14), la media inicial
  de ganancias/perdidas es la media simple ``sum/period`` y el primer RSI
  corresponde al indice ``i = period`` (vela 15). Para ``i > period`` se suaviza
  ``avg = (avg*(period-1) + x) / period``. Si ``avg_gain == 0`` y
  ``avg_loss == 0`` devuelve 50; si ``avg_loss == 0`` devuelve 100; en otro caso
  ``100 - 100 / (1 + avg_gain/avg_loss)``.
- MACD(fast=12, slow=26, signal=9): exige ``slow + signal - 1`` cierres (34 por
  defecto, mismo umbral que doc 10 par. 2). Linea =
  ``EMA_fast - EMA_slow`` desde el indice ``slow - 1`` (vela 26, indice 25), con
  ambas EMA sembradas en ``C_0``. Senal = EMA(signal) de la linea MACD con
  semilla en el primer valor de linea (``sig[slow-1] = line[slow-1]``, no media
  simple inicial). Histograma real = ``linea - senal`` (en el primer punto vale
  0). Por debajo del minimo las tres series son todas ``None``.
- Volatilidad 20d anualizada: retornos simples ``r_k = C_k/C_{k-1} - 1`` (omite
  denominadores 0 por defensa, aunque Candle exige precio > 0). Sobre los
  ultimos 20 retornos (exige ``21`` cierres) calcula desviacion tipica muestral
  (``ddof = 1``, divisor ``n - 1``) multiplicada por ``sqrt(periods_per_year)``
  (``365`` para cripto 1d 24/7; ``252`` convencion de sesiones). El resultado es
  un ratio (0.45 equivale al 45 % anualizado).
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from typing import Sequence

from ami_next.domain.errors import ValidationError

_DECIMAL_PRECISION = 28
_ZERO = Decimal(0)
_ONE = Decimal(1)
_TWO = Decimal(2)
_FIFTY = Decimal(50)
_HUNDRED = Decimal(100)


def _require_positive_int(value: int, name: str, minimum: int = 1) -> None:
    if type(value) is not int or value < minimum:
        raise ValidationError(f"{name}: se exige entero >= {minimum}")


def _validate_closes(closes: Sequence[Decimal]) -> tuple[Decimal, ...]:
    if isinstance(closes, (str, bytes)) or not isinstance(closes, Sequence):
        raise ValidationError("closes: se exige una secuencia de Decimal")
    out: list[Decimal] = []
    for index, value in enumerate(closes):
        if type(value) is not Decimal or not value.is_finite():
            raise ValidationError(f"closes[{index}]: se exige Decimal finito")
        out.append(value)
    return tuple(out)


def sma(closes: Sequence[Decimal], window: int) -> Decimal | None:
    """SMA de la ventana final: ``sum(ultimos w) / w``; ``None`` si ``len < w``."""
    series = sma_series(closes, window)
    return series[-1] if series else None


def sma_series(closes: Sequence[Decimal], window: int) -> tuple[Decimal | None, ...]:
    """Serie SMA alineada a ``closes`` con ``None`` en ``i < window - 1``."""
    _require_positive_int(window, "window")
    values = _validate_closes(closes)
    n = len(values)
    out: list[Decimal | None] = [None] * n
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        for i in range(window - 1, n):
            chunk = values[i - window + 1 : i + 1]
            out[i] = sum(chunk, _ZERO) / Decimal(window)
    return tuple(out)


def ema_series(closes: Sequence[Decimal], span: int) -> tuple[Decimal | None, ...]:
    """Serie EMA con alpha=2/(span+1) y semilla ``closes[0]``.

    Devuelve longitud ``len(closes)`` con ``None`` en ``i < span - 1``; el valor
    de cada ``i >= span - 1`` incluye la recurrencia completa desde el indice 0.
    """
    _require_positive_int(span, "span")
    values = _validate_closes(closes)
    n = len(values)
    out: list[Decimal | None] = [None] * n
    if n == 0:
        return tuple(out)
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        alpha = _TWO / Decimal(span + 1)
        one_minus = _ONE - alpha
        prev = values[0]
        if span - 1 == 0:
            out[0] = prev
        for i in range(1, n):
            prev = alpha * values[i] + one_minus * prev
            if i >= span - 1:
                out[i] = prev
    return tuple(out)


def ema(closes: Sequence[Decimal], span: int) -> Decimal | None:
    """Ultimo valor EMA; ``None`` si faltan cierres (``len < span``)."""
    series = ema_series(closes, span)
    return series[-1] if series else None


def _rsi_from_averages(avg_gain: Decimal, avg_loss: Decimal) -> Decimal:
    if avg_gain == _ZERO and avg_loss == _ZERO:
        return _FIFTY
    if avg_loss == _ZERO:
        return _HUNDRED
    rs = avg_gain / avg_loss
    return _HUNDRED - _HUNDRED / (_ONE + rs)


def rsi_series(closes: Sequence[Decimal], period: int = 14) -> tuple[Decimal | None, ...]:
    """Serie RSI de Wilder alineada a ``closes`` (``None`` en ``i < period``)."""
    _require_positive_int(period, "period")
    values = _validate_closes(closes)
    n = len(values)
    out: list[Decimal | None] = [None] * n
    if n < period + 1:
        return tuple(out)
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        gains: list[Decimal] = []
        losses: list[Decimal] = []
        for i in range(1, n):
            delta = values[i] - values[i - 1]
            gains.append(delta if delta > _ZERO else _ZERO)
            losses.append(-delta if delta < _ZERO else _ZERO)
        dec_period = Decimal(period)
        avg_gain = sum(gains[:period], _ZERO) / dec_period
        avg_loss = sum(losses[:period], _ZERO) / dec_period
        for i in range(period, n):
            if i > period:
                delta_index = i - 1
                avg_gain = (avg_gain * (period - 1) + gains[delta_index]) / dec_period
                avg_loss = (avg_loss * (period - 1) + losses[delta_index]) / dec_period
            out[i] = _rsi_from_averages(avg_gain, avg_loss)
    return tuple(out)


def _ema_raw(values: Sequence[Decimal], span: int) -> list[Decimal]:
    """EMA recursiva completa desde indice 0 (uso interno dentro de localcontext)."""
    alpha = _TWO / Decimal(span + 1)
    one_minus = _ONE - alpha
    out: list[Decimal] = [values[0]]
    for i in range(1, len(values)):
        out.append(alpha * values[i] + one_minus * out[-1])
    return out


def macd_series(
    closes: Sequence[Decimal],
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[tuple[Decimal | None, ...], tuple[Decimal | None, ...], tuple[Decimal | None, ...]]:
    """MACD (linea, senal, histograma) alineado a ``closes``.

    Exige ``slow + signal - 1`` cierres (34 por defecto). Cada serie tiene
    longitud ``n`` con ``None`` en ``i < slow - 1`` y valores reales a partir de
    ``i = slow - 1`` (indice 25). Histograma = linea - senal (histograma real).
    """
    _require_positive_int(fast, "fast")
    _require_positive_int(slow, "slow")
    _require_positive_int(signal, "signal")
    values = _validate_closes(closes)
    n = len(values)
    required = slow + signal - 1
    empty: tuple[Decimal | None, ...] = tuple([None] * n)
    if n < required:
        return empty, empty, empty

    start = slow - 1
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        ema_fast = _ema_raw(values, fast)
        ema_slow = _ema_raw(values, slow)
        line: list[Decimal | None] = list(empty)
        signal_line: list[Decimal | None] = list(empty)
        histogram: list[Decimal | None] = list(empty)
        alpha_sig = _TWO / Decimal(signal + 1)
        one_minus_sig = _ONE - alpha_sig

        prev_sig = ema_fast[start] - ema_slow[start]
        line[start] = prev_sig
        signal_line[start] = prev_sig
        histogram[start] = _ZERO

        for i in range(start + 1, n):
            current_line = ema_fast[i] - ema_slow[i]
            prev_sig = alpha_sig * current_line + one_minus_sig * prev_sig
            line[i] = current_line
            signal_line[i] = prev_sig
            histogram[i] = current_line - prev_sig

    return tuple(line), tuple(signal_line), tuple(histogram)


def simple_returns(closes: Sequence[Decimal]) -> tuple[Decimal, ...]:
    """Retornos simples ``C_k / C_{k-1} - 1`` (omite ``C_{k-1} == 0`` por defensa)."""
    values = _validate_closes(closes)
    out: list[Decimal] = []
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        for i in range(1, len(values)):
            prev = values[i - 1]
            if prev == _ZERO:
                continue
            out.append(values[i] / prev - _ONE)
    return tuple(out)


def sample_std(values: Sequence[Decimal]) -> Decimal | None:
    """Desviacion tipica muestral (``ddof=1``); ``None`` si hay menos de 2 datos."""
    checked = _validate_closes(values)
    n = len(checked)
    if n <= 1:
        return None
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        mean = sum(checked, _ZERO) / Decimal(n)
        variance = sum(((v - mean) ** 2 for v in checked), _ZERO) / Decimal(n - 1)
        return variance.sqrt()


def volatility_20d(
    closes: Sequence[Decimal],
    window: int = 20,
    periods_per_year: int = 365,
) -> Decimal | None:
    """Volatilidad anualizada sobre los ultimos ``window`` retornos simples.

    Formula: ``std_muestral(retornos[-window:], ddof=1) * sqrt(periods_per_year)``.
    Requiere ``window + 1`` cierres (21 cierres para window=20); ``None`` si no.
    Devuelve un ratio (0.45 = 45 %).
    """
    _require_positive_int(window, "window", minimum=2)
    _require_positive_int(periods_per_year, "periods_per_year")
    returns = simple_returns(closes)
    window_returns = returns[-window:]
    if len(window_returns) < window:
        return None
    std = sample_std(window_returns)
    if std is None:
        return None
    with localcontext() as ctx:
        ctx.prec = _DECIMAL_PRECISION
        return std * Decimal(periods_per_year).sqrt()


# --- Swing High / Swing Low (DET-02) -------------------------------------------

def _swing_high_low(closes: Sequence[Decimal], highs: Sequence[Decimal], lows: Sequence[Decimal]) -> tuple[tuple[int, Decimal, str, str], ...]:
    """Detecta Swing High y Swing Low según la regla DET-02.

    - Swing high: high[i] estrictamente mayor que los high de las 5 velas
      anteriores y de las 5 posteriores. Los empates no cuentan.
    - Swing low: low[i] estrictamente menor que los low de las 5 anteriores y
      de las 5 posteriores.
    - Solo velas cerradas. Índice i creciente: 0 es la vela más antigua.
    - Confirmación al cierre de la vela i+5. Sin esas 5 velas no se muestra.
    - Sin filtro ATR. Un punto confirmado no se borra por extremos posteriores.
    - Con menos de 11 velas: "no disponible" (no hay suficientes para 5+5+1).

    Retorna tuplas de (indice, precio, tipo, fecha_confirmacion_idx).
    El índice es relativo al inicio de la serie. La fecha de confirmación
    se deriva del cierre de la vela i+5.
    """
    n = len(closes)
    result: list[tuple[int, Decimal, str, str]] = []

    # Menos de 11 velas: no hay suficientes para 5 anteriores + el punto + 5 posteriores
    if n < 11:
        return tuple(result)

    # Para cada índice i que tenga 5 velas anteriores y 5 posteriores
    # i debe cumplir: 5 <= i <= n - 6 (para tener i+5 como último índice válido)
    for i in range(5, n - 5):
        # Verificar swing high: high[i] > high[j] para todos j en [i-5, i+5], j != i
        is_high = True
        for j in range(i - 5, i + 6):
            if j == i:
                continue
            if highs[j] >= highs[i]:
                is_high = False
                break

        # Verificar swing low: low[i] < low[j] para todos j en [i-5, i+5], j != i
        is_low = True
        for j in range(i - 5, i + 6):
            if j == i:
                continue
            if lows[j] <= lows[i]:
                is_low = False
                break

        if is_high:
            # Confirmación al cierre de la vela i+5
            # Fecha de confirmación: índice i+5 de la serie
            result.append((i, highs[i], "HIGH", str(i + 5)))
        elif is_low:
            result.append((i, lows[i], "LOW", str(i + 5)))

    return tuple(result)


# End of Swing High / Swing Low (DET-02)


# --- Equal Highs / Equal Lows (DET-06 / DET-07) --------------------------------


def _equal_highs_lows(
    swings: Sequence[tuple[int, Decimal, str, str]],
    closes: Sequence[Decimal],
    tol: Decimal = Decimal("0.001"),
) -> tuple[dict[str, object], ...]:
    """Detecta Equal Highs/Lows (DET-06/DET-07) sobre swings confirmados de DET-02.

    Reglas (autorizadas por propietario, 2027-01-01 (D-027)):
    - Entrada: swings confirmados de DET-02, solo velas cerradas.
    - Nivel: la referencia es el primer swing (no se recalcula). Otro swing
      se une si abs(p - ref) <= ref * tol, con tol = 0.001 configurable.
    - Se muestra desde que se confirma el segundo swing.
    - Roto: un cierre posterior al primer swing por encima de ref*(1+tol)
      en máximos, o por debajo de ref*(1-tol) en mínimos. Un nivel roto
      no admite más swings; si ya tenía dos, se conserva como "roto".
    - Si un swing encaja en varios niveles activos, usa el más antiguo.
    - Limitación: no detecta máximos o mínimos iguales que DET-02 descarta
      por cercanía.

    Retorna dicts con: type, ref_price, ref_idx, swing_indices, confirmed_idx,
    status ("active"/"broken"), broken_idx (int|None).
    """
    if not isinstance(tol, Decimal) or not tol.is_finite() or tol < _ZERO:
        raise ValidationError("tol: se exige Decimal finito >= 0")
    # Validar cierres (reutiliza validacion de dominio)
    close_values = _validate_closes(closes)
    # Normalizar/validar swings minimos
    normalized: list[tuple[int, Decimal, str, int]] = []
    for item in swings:
        if not isinstance(item, tuple) or len(item) != 4:
            raise ValidationError("swing: se exige tupla (idx, price, type, confirm_idx)")
        idx, price, kind, confirm_idx_raw = item
        _require_positive_int(idx, "swing.idx", minimum=0)
        if not isinstance(price, Decimal) or not price.is_finite():
            raise ValidationError("swing.price: se exige Decimal finito")
        if kind not in ("HIGH", "LOW"):
            raise ValidationError("swing.type: se exige 'HIGH' o 'LOW'")
        confirm_idx = int(confirm_idx_raw) if not isinstance(confirm_idx_raw, int) else confirm_idx_raw
        _require_positive_int(confirm_idx, "swing.confirm_idx", minimum=0)
        if idx >= len(close_values) or confirm_idx >= len(close_values):
            # Swing fuera de rango respecto a los cierres provistos: ignorar de forma segura.
            continue
        normalized.append((idx, price, kind, confirm_idx))
    normalized.sort(key=lambda s: (s[0], s[3]))

    levels: list[dict[str, object]] = []

    def _matches(level: dict[str, object], price: Decimal) -> bool:
        ref = level["ref_price"]
        assert isinstance(ref, Decimal)
        # abs(p - ref) <= ref * tol  (ref es el primer swing, no se recalcula)
        return abs(price - ref) <= ref * tol

    def _is_broken(level: dict[str, object], close_price: Decimal) -> bool:
        ref = level["ref_price"]
        assert isinstance(ref, Decimal)
        if level["type"] == "HIGH":
            return close_price > ref * (_ONE + tol)
        return close_price < ref * (_ONE - tol)

    # Evaluar en orden cronologico. Para cada swing, primero aplicar cierres
    # entre el ultimo evento y este swing (para detectar rupturas antes de unir),
    # luego incorporar el swing.
    last_close_idx = -1
    for idx, price, kind, confirm_idx in normalized:
        # aplicar cierres posteriores al ref de cada nivel activo hasta idx (inclusive)
        # pero solo cierres > ref_idx y > last_close_idx procesado por nivel; simplificamos
        # revisando desde last_close_idx+1 hasta idx.
        for c_idx in range(last_close_idx + 1, min(idx, len(close_values) - 1) + 1):
            c_price = close_values[c_idx]
            for level in levels:
                if level["status"] != "active":
                    continue
                ref_idx = level["ref_idx"]
                assert isinstance(ref_idx, int)
                if c_idx <= ref_idx:
                    continue
                if _is_broken(level, c_price):
                    level["status"] = "broken"
                    level["broken_idx"] = c_idx
        last_close_idx = max(last_close_idx, idx)

        # intentar unir a nivel activo existente (mas antiguo primero)
        joined = False
        for level in levels:
            if level["status"] != "active":
                continue
            if level["type"] != kind:
                continue
            if _matches(level, price):
                swing_indices = level["swing_indices"]
                assert isinstance(swing_indices, list)
                swing_indices.append(idx)
                if len(swing_indices) == 2:
                    level["confirmed_idx"] = confirm_idx
                joined = True
                break
        if not joined:
            levels.append(
                {
                    "type": kind,
                    "ref_price": price,
                    "ref_idx": idx,
                    "swing_indices": [idx],
                    "confirmed_idx": None,
                    "status": "active",
                    "broken_idx": None,
                }
            )

    # aplicar cierres restantes despues del ultimo swing
    for c_idx in range(last_close_idx + 1, len(close_values)):
        c_price = close_values[c_idx]
        for level in levels:
            if level["status"] != "active":
                continue
            ref_idx = level["ref_idx"]
            assert isinstance(ref_idx, int)
            if c_idx <= ref_idx:
                continue
            if _is_broken(level, c_price):
                level["status"] = "broken"
                level["broken_idx"] = c_idx

    out: list[dict[str, object]] = []
    for level in levels:
        swing_indices = level["swing_indices"]
        assert isinstance(swing_indices, list)
        if len(swing_indices) < 2:
            continue
        confirmed_idx = level["confirmed_idx"]
        if not isinstance(confirmed_idx, int):
            continue
        out.append(
            {
                "type": level["type"],
                "ref_price": level["ref_price"],
                "ref_idx": level["ref_idx"],
                "swing_indices": tuple(swing_indices),
                "confirmed_idx": confirmed_idx,
                "status": level["status"],
                "broken_idx": level["broken_idx"],
            }
        )
    return tuple(out)


# End of Equal Highs / Equal Lows (DET-06 / DET-07)


# --- Fakeouts / Falsas rupturas (DET-14) --------------------------------------


def _fakeout_events(
    equal_levels: Sequence[dict[str, object]],
    highs: Sequence[Decimal],
    lows: Sequence[Decimal],
    closes: Sequence[Decimal],
    tol: Decimal = Decimal("0.001"),
) -> tuple[dict[str, object], ...]:
    """Detecta falsas rupturas (DET-14) sobre niveles confirmados de DET-06/07.

    Reglas (autorizadas por propietario, 2027-01-01 (D-028)):
    - Solo se evalúan velas con j > confirmed_idx del nivel.
    - Entrada: niveles DET-06/07 confirmados, velas cerradas (OHLC).
    - Fakeout alcista sobre HIGH: high_j > upper y close_j <= upper (upper = ref*(1+tol)).
    - Fakeout bajista sobre LOW:  low_j < lower y close_j >= lower (lower = ref*(1-tol)).
    - Confirmación: cierre de la vela j.
    - Invalidación: un cierre fuera de la banda, en la misma dirección, en las 3 velas
      siguientes (j+1 a j+3). Después ya no cambia.
    - No se emite otra falsa ruptura del mismo nivel entre j+1 y j+3.
    - No se emite sobre nivel ya roto (broken_idx <= j).
    - Empates en borde: mecha usa comparación estricta (> upper / < lower); cierre usa
      inclusión (<= upper / >= lower), por lo que igualdad en borde no cuenta como ruptura.
    """
    if not isinstance(tol, Decimal) or not tol.is_finite() or tol < _ZERO:
        raise ValidationError("tol: se exige Decimal finito >= 0")
    hvals = _validate_closes(highs)
    lvals = _validate_closes(lows)
    cvals = _validate_closes(closes)
    n = len(cvals)
    if not (len(hvals) == n and len(lvals) == n):
        raise ValidationError("highs/lows/closes: deben tener la misma longitud")
    if n == 0:
        return ()

    out: list[dict[str, object]] = []
    for level in equal_levels:
        kind = level.get("type")
        ref = level.get("ref_price")
        confirmed_idx = level.get("confirmed_idx")
        broken_idx = level.get("broken_idx")
        status = level.get("status")
        if kind not in ("HIGH", "LOW"):
            continue
        if not isinstance(ref, Decimal) or not ref.is_finite():
            continue
        if not isinstance(confirmed_idx, int):
            continue
        # Solo niveles confirmados.
        if confirmed_idx < 0 or confirmed_idx >= n:
            continue
        upper = ref * (_ONE + tol)
        lower = ref * (_ONE - tol)
        j = confirmed_idx + 1
        while j < n:
            # nivel ya roto en o antes de j
            if isinstance(broken_idx, int) and broken_idx <= j:
                break
            if status == "broken" and isinstance(broken_idx, int) and broken_idx <= j:
                break

            is_fakeout = False
            direction = ""
            wick_extreme: Decimal | None = None
            if kind == "HIGH":
                # ruptura alcista fallida: mecha arriba de upper, cierre vuelve <= upper
                if hvals[j] > upper and cvals[j] <= upper:
                    is_fakeout = True
                    direction = "up"
                    wick_extreme = hvals[j]
            else:
                # ruptura bajista fallida: mecha abajo de lower, cierre vuelve >= lower
                if lvals[j] < lower and cvals[j] >= lower:
                    is_fakeout = True
                    direction = "down"
                    wick_extreme = lvals[j]

            if not is_fakeout:
                j += 1
                continue

            invalidated_idx: int | None = None
            # invalidación solo en j+1..j+3
            for k in range(j + 1, min(j + 4, n)):
                if isinstance(broken_idx, int) and broken_idx <= k:
                    break
                if kind == "HIGH":
                    if cvals[k] > upper:
                        invalidated_idx = k
                        break
                else:
                    if cvals[k] < lower:
                        invalidated_idx = k
                        break

            out.append(
                {
                    "level_type": kind,
                    "ref_price": ref,
                    "level_confirmed_idx": confirmed_idx,
                    "idx": j,
                    "direction": direction,
                    "wick_extreme": wick_extreme,
                    "close": cvals[j],
                    "status": "invalidated" if invalidated_idx is not None else "confirmed",
                    "invalidated_idx": invalidated_idx,
                }
            )
            # no emitir otra falsa ruptura del mismo nivel entre j+1 y j+3
            j = j + 4

    return tuple(out)


# End of Fakeouts / Falsas rupturas (DET-14)

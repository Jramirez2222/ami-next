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
  ``n >= s`` cierres (mismo umbral que AMI v1 ``compute_indicators``).
- RSI(period): Wilder (``alpha = 1/period``). Exige ``period + 1`` cierres
  (15 para period=14). Con 14 deltas iniciales (velas 1..14), la media inicial
  de ganancias/perdidas es la media simple ``sum/period`` y el primer RSI
  corresponde al indice ``i = period`` (vela 15). Para ``i > period`` se suaviza
  ``avg = (avg*(period-1) + x) / period``. Si ``avg_gain == 0`` y
  ``avg_loss == 0`` devuelve 50; si ``avg_loss == 0`` devuelve 100; en otro caso
  ``100 - 100 / (1 + avg_gain/avg_loss)``.
- MACD(fast=12, slow=26, signal=9): exige ``slow + signal - 1`` cierres (34 por
  defecto, mismo umbral que doc 10 par. 2 y AMI v1 ``macd_series``). Linea =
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

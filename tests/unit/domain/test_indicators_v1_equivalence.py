"""Equivalencia numerica con las formulas de AMI v1 (solo lectura conceptual).

IMPORTANTE: por restriccion de aislamiento, este modulo NO importa ni ejecuta
codigo de AMI v1 (AQM-ERP). Las funciones ``ref_*`` reimplementan de forma
independiente en float (IEEE-754 binario64) las ecuaciones leidas en solo lectura
de ``backend/app/engine/indicators.py`` de AMI v1:

- ``sma`` (lineas 39-42): suma de los ultimos w / w; None si n < w.
- ``ema_series`` (lineas 45-53): alpha = 2.0/(span+1), semilla values[0], EMA
  recursiva completa desde el indice 0 (devuelve lista de longitud n).
- ``rsi_series`` (lineas 56-81): media simple inicial de period deltas, suavizado
  Wilder posterior, 50.0 si ambas medias son 0, 100.0 si avg_loss == 0; lista corta
  desde i = period en coordenadas de cierre (indice de vela).
- ``macd_series`` (lineas 84-99): None (listas vacias) si n < slow + signal - 1;
  linea = EMA_fast[slow-1:] - EMA_slow[slow-1:]; senal = ema_series(linea, signal)
  (sembrada en el primer elemento de linea); histograma = linea - senal.
- ``pct_changes`` y ``sample_std`` (lineas 102-114, 157-168) y bloque de
  volatilidad / umbrales de ``compute_indicators`` (lineas 286-328):
  vol = sample_std(ultimos 20 retornos) * sqrt(periods_per_year), exige >= 21 cierres
  (>= 20 retornos); ema20 n >= 20, ema50 n >= 50, rsi14 n >= 15, macd n >= 34.

Diferencias de formato conocidas (verificadas abajo):
1. Precision: ami-next calcula en Decimal (base 10, contexto de 28 digitos
   significativos y sqrt decimal); v1 calcula en float binario64 y math.sqrt.
   Los valores coinciden hasta el error de redondeo binario (~1e-16 relativo en
   precios, acumulado en recurrencias; el histograma cerca de cero puede tener
   error relativo grande con error absoluto despreciable).
2. Alineacion de series: ami-next devuelve listas alineadas a las velas del
   snapshot con None en posiciones de calentamiento, mientras v1 devuelve listas
   cortas desde la primera posicion valida (RSI/MACD) o desde el indice 0 (EMA).
   Cada punto no nulo de ami-next en el indice de vela ``i`` es el elemento de v1
   correspondiente a esa misma vela (i - 14 para RSI14, i - 25 para MACD, i para
   EMA). La SMA serie de ami-next es la media de la ventana de 20 terminada en i.
3. Umbrales y semillas: identicos a v1 (EMA sembrada en C0, EMA50 serie a partir
   de indice 49 por convencion de calentamiento visual, RSI14 en i >= 14,
   MACD solo con n >= 34 desde indice 25, vol20d desde 21 cierres).
4. Alcance: se calculan solo los 6 indicadores solicitados (no trend_position,
   MA7/25/99, VaR/ES, Sharpe, max drawdown, etc.), y no se reordena ni deduplica
   dentro del indicador (SnapshotFactory ya garantiza velas cerradas ordenadas).
"""

from __future__ import annotations

import math
from decimal import Decimal

import pytest

from ami_next.application.services.indicators_service import resolve_periods_per_year
from ami_next.domain.indicators import (
    compute_auxiliary_indicators,
    ema_series,
    macd_series,
    rsi_series,
    sma_series,
    volatility_20d,
)


# --- Referencia float independiente (formulas v1 reescritas desde las ecuaciones) ---


def ref_sma(values: list[float], window: int) -> float | None:
    if len(values) < window:
        return None
    total = 0.0
    for v in values[-window:]:
        total += v
    return total / window


def ref_ema_series(values: list[float], span: int) -> list[float]:
    if not values or span <= 0:
        return []
    alpha = 2.0 / (span + 1)
    out = [values[0]]
    for value in values[1:]:
        out.append(alpha * value + (1.0 - alpha) * out[-1])
    return out


def ref_rsi_series(closes: list[float], period: int = 14) -> list[float]:
    if len(closes) < period + 1:
        return []
    deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [d if d > 0.0 else 0.0 for d in deltas]
    losses = [-d if d < 0.0 else 0.0 for d in deltas]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    out: list[float] = []
    for i in range(period - 1, len(deltas)):
        if i > period - 1:
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_gain == 0.0 and avg_loss == 0.0:
            out.append(50.0)
        elif avg_loss == 0.0:
            out.append(100.0)
        else:
            rs = avg_gain / avg_loss
            out.append(100.0 - 100.0 / (1.0 + rs))
    return out


def ref_macd_series(
    closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[list[float], list[float], list[float]]:
    if len(closes) < slow + signal - 1:
        return [], [], []
    ef = ref_ema_series(closes, fast)
    es = ref_ema_series(closes, slow)
    line = [f - s for f, s in zip(ef[slow - 1 :], es[slow - 1 :])]
    sig = ref_ema_series(line, signal)
    hist = [l - s for l, s in zip(line, sig)]
    return line, sig, hist


def ref_pct_changes(values: list[float]) -> list[float]:
    out: list[float] = []
    for prev, cur in zip(values, values[1:]):
        if prev == 0:
            continue
        out.append(cur / prev - 1.0)
    return out


def ref_sample_std(values: list[float]) -> float | None:
    n = len(values)
    if n <= 1:
        return None
    mean = sum(values) / n
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    return math.sqrt(var)


def ref_v1_scalars(closes: list[float], periods_per_year: int) -> dict[str, float | None]:
    """Replica el bloque escalar de compute_indicators de v1 para los 6 indicadores."""
    n = len(closes)
    returns = ref_pct_changes(closes)
    ema20_vals = ref_ema_series(closes, 20) if closes else []
    ema50_vals = ref_ema_series(closes, 50) if closes else []
    rsi_vals = ref_rsi_series(closes, 14)
    line, sig, hist = ref_macd_series(closes)
    vol_returns = returns[-20:]
    vol_val = None
    if len(vol_returns) >= 20:
        sd = ref_sample_std(vol_returns)
        if sd is not None:
            vol_val = sd * math.sqrt(periods_per_year)
    return {
        "sma20": ref_sma(closes, 20),
        "ema20": ema20_vals[-1] if n >= 20 else None,
        "ema50": ema50_vals[-1] if n >= 50 else None,
        "rsi14": rsi_vals[-1] if rsi_vals else None,
        "macd": line[-1] if line else None,
        "volatility_20d": vol_val,
    }


def _closes_decimal(kind: str, n: int) -> list[Decimal]:
    out: list[Decimal] = []
    for i in range(n):
        if kind == "trend_up":
            val = Decimal("100") + Decimal(i) * Decimal("0.37")
        elif kind == "trend_down":
            val = Decimal("250") - Decimal(i) * Decimal("0.61")
        elif kind == "oscillating":
            val = Decimal("100") + Decimal((i * 37) % 29 - 14) * Decimal("1.13")
        elif kind == "flat":
            val = Decimal("100.00")
        elif kind == "btc_scale":
            val = Decimal("95000") + Decimal(i) * Decimal("12.5") - Decimal((i * i) % 97) * Decimal("3.7")
        elif kind == "small_price":
            val = Decimal("0.5") + Decimal((i * 13) % 11) * Decimal("0.0013")
        else:
            val = Decimal("50") + Decimal((i * 17) % 41 - 20) * Decimal("0.43")
        if val <= Decimal("0.001"):
            val = Decimal("0.001")
        out.append(val)
    return out


_KINDS = ["trend_up", "trend_down", "oscillating", "flat", "btc_scale", "small_price", "mixed"]
_LENGTHS = [1, 14, 15, 19, 20, 21, 33, 34, 35, 49, 50, 51, 80, 120]


def _assert_close(a: float, b: float, *, abs_tol: float = 1e-9, rel_tol: float = 1e-11) -> None:
    assert abs(a - b) <= abs_tol + rel_tol * abs(b), f"{a} != {b} (diff={abs(a - b)})"


@pytest.mark.parametrize("ppy", [365, 252])
@pytest.mark.parametrize("kind", _KINDS)
def test_escalares_coinciden_con_formulas_v1_en_disponibilidad_y_valor(kind: str, ppy: int) -> None:
    for n in _LENGTHS:
        closes_d = _closes_decimal(kind, n)
        closes_f = [float(c) for c in closes_d]
        res = compute_auxiliary_indicators(closes_d, periods_per_year=ppy)
        ref = ref_v1_scalars(closes_f, ppy)

        ours = {
            "sma20": res.sma20.value,
            "ema20": res.ema20.value,
            "ema50": res.ema50.value,
            "rsi14": res.rsi14.value,
            "macd": res.macd.value,
            "volatility_20d": res.volatility_20d.value,
        }
        for key, our_val in ours.items():
            ref_val = ref[key]
            assert (our_val is not None) == (ref_val is not None), f"{kind} n={n} {key}"
            if our_val is not None and ref_val is not None:
                assert our_val.is_finite()
                _assert_close(float(our_val), ref_val, abs_tol=1e-9, rel_tol=1e-11)

        if n >= 34:
            assert res.macd_signal_value is not None and res.macd_histogram_value is not None
            l_ref, s_ref, h_ref = ref_macd_series(closes_f)
            _assert_close(float(res.macd_signal_value), s_ref[-1], abs_tol=1e-9, rel_tol=1e-11)
            _assert_close(float(res.macd_histogram_value), h_ref[-1], abs_tol=1e-9, rel_tol=1e-11)


@pytest.mark.parametrize("kind", _KINDS)
def test_series_no_nulas_coinciden_punto_a_punto_con_v1(kind: str) -> None:
    for n in (15, 20, 21, 33, 34, 35, 50, 120):
        closes_d = _closes_decimal(kind, n)
        closes_f = [float(c) for c in closes_d]

        # EMA20: v1 expone desde i=0; ami-next oculta calentamiento (i < 19) pero
        # cada punto expuesto en i >= 19 es exactamente v1 ema_series(closes, 20)[i].
        e20 = ema_series(closes_d, 20)
        ref_e20 = ref_ema_series(closes_f, 20)
        for i in range(n):
            if i < 19:
                assert e20[i] is None
            else:
                assert e20[i] is not None
                _assert_close(float(e20[i]), ref_e20[i], abs_tol=1e-9, rel_tol=1e-11)

        # SMA20 alineada: sma(closes[:i+1], 20) de v1 para i >= 19.
        s20 = sma_series(closes_d, 20)
        for i in range(n):
            if i < 19:
                assert s20[i] is None
            else:
                assert s20[i] is not None
                _assert_close(float(s20[i]), ref_sma(closes_f[: i + 1], 20) or 0.0, abs_tol=1e-9, rel_tol=1e-11)

        # RSI14: v1 devuelve lista corta donde indice (i - 14) corresponde a vela i.
        r14 = rsi_series(closes_d, 14)
        ref_r14 = ref_rsi_series(closes_f, 14)
        assert len(r14) == n
        assert len(ref_r14) == max(0, n - 14)
        for i in range(n):
            if i < 14:
                assert r14[i] is None
            else:
                assert r14[i] is not None
                _assert_close(float(r14[i]), ref_r14[i - 14], abs_tol=1e-11, rel_tol=1e-11)

        # MACD: v1 devuelve listas cortas de longitud n-25 (cuando n>=34) con indice (i - 25).
        ml, ms, mh = macd_series(closes_d, 12, 26, 9)
        rl, rs, rh = ref_macd_series(closes_f, 12, 26, 9)
        assert len(ml) == len(ms) == len(mh) == n
        if n < 34:
            assert all(v is None for v in ml + ms + mh)
            assert rl == [] and rs == [] and rh == []
        else:
            assert len(rl) == n - 25
            for i in range(n):
                if i < 25:
                    assert ml[i] is None and ms[i] is None and mh[i] is None
                else:
                    assert ml[i] is not None and ms[i] is not None and mh[i] is not None
                    _assert_close(float(ml[i]), rl[i - 25], abs_tol=1e-9, rel_tol=1e-11)
                    _assert_close(float(ms[i]), rs[i - 25], abs_tol=1e-9, rel_tol=1e-11)
                    _assert_close(float(mh[i]), rh[i - 25], abs_tol=1e-9, rel_tol=1e-11)


def test_periods_per_year_misma_convencion_que_v1() -> None:
    # Convencion v1 (_periods_per_year): D1 cripto (catalogo CRYPTO o sin catalogo
    # terminado en USDT/USDC) -> 365; resto -> 252.
    assert resolve_periods_per_year("BTCUSDT", "1d", "binance") == 365
    assert resolve_periods_per_year("ETHUSDT", "1d", "csv") == 365
    assert resolve_periods_per_year("BTCUSDC", "1d", "csv") == 365
    assert resolve_periods_per_year("PEPEUSDT", "1d", "binance") == 365
    assert resolve_periods_per_year("AAPL", "1d", "csv") == 252
    assert resolve_periods_per_year("BTCUSDT", "1h", "binance") == 252
    assert volatility_20d([Decimal("100")] * 21, 20, 365) == Decimal("0")

"""Control numerico de los indicadores contra una referencia independiente en float."""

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


# --- Referencia float independiente (formulas escritas desde las ecuaciones) ---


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


def ref_scalars(closes: list[float], periods_per_year: int) -> dict[str, float | None]:
    """Calcula los escalares de referencia de los 6 indicadores."""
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
def test_escalares_coinciden_con_la_referencia_en_disponibilidad_y_valor(kind: str, ppy: int) -> None:
    for n in _LENGTHS:
        closes_d = _closes_decimal(kind, n)
        closes_f = [float(c) for c in closes_d]
        res = compute_auxiliary_indicators(closes_d, periods_per_year=ppy)
        ref = ref_scalars(closes_f, ppy)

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
def test_series_no_nulas_coinciden_punto_a_punto_con_la_referencia(kind: str) -> None:
    for n in (15, 20, 21, 33, 34, 35, 50, 120):
        closes_d = _closes_decimal(kind, n)
        closes_f = [float(c) for c in closes_d]

        # EMA20: la referencia expone desde i=0; ami-next oculta calentamiento (i < 19) pero
        # cada punto expuesto en i >= 19 es exactamente ref_ema_series(closes, 20)[i].
        e20 = ema_series(closes_d, 20)
        ref_e20 = ref_ema_series(closes_f, 20)
        for i in range(n):
            if i < 19:
                assert e20[i] is None
            else:
                assert e20[i] is not None
                _assert_close(float(e20[i]), ref_e20[i], abs_tol=1e-9, rel_tol=1e-11)

        # SMA20 alineada: sma(closes[:i+1], 20) de la referencia para i >= 19.
        s20 = sma_series(closes_d, 20)
        for i in range(n):
            if i < 19:
                assert s20[i] is None
            else:
                assert s20[i] is not None
                _assert_close(float(s20[i]), ref_sma(closes_f[: i + 1], 20) or 0.0, abs_tol=1e-9, rel_tol=1e-11)

        # RSI14: la referencia devuelve lista corta donde indice (i - 14) corresponde a vela i.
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

        # MACD: la referencia devuelve listas cortas de longitud n-25 (cuando n>=34) con indice (i - 25).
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


def test_periods_per_year_segun_simbolo_y_temporalidad() -> None:
    # Convencion: D1 cripto (catalogo CRYPTO o sin catalogo
    # terminado en USDT/USDC) -> 365; resto -> 252.
    assert resolve_periods_per_year("BTCUSDT", "1d", "binance") == 365
    assert resolve_periods_per_year("ETHUSDT", "1d", "csv") == 365
    assert resolve_periods_per_year("BTCUSDC", "1d", "csv") == 365
    assert resolve_periods_per_year("PEPEUSDT", "1d", "binance") == 365
    assert resolve_periods_per_year("AAPL", "1d", "csv") == 252
    assert resolve_periods_per_year("BTCUSDT", "1h", "binance") == 252
    assert volatility_20d([Decimal("100")] * 21, 20, 365) == Decimal("0")

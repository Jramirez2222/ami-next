"""Agregado puro de los seis indicadores auxiliares solicitados (CMP-32).

Calcula exclusivamente a partir de la secuencia de cierres recibida (en la
aplicacion: ``snapshot.bars``, solo velas cerradas del snapshot). No produce
senales de compra/venta ni modifica estructura, evidencias o snapshots.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Sequence

from ami_next.domain.indicators.technical import (
    ema_series,
    macd_series,
    rsi_series,
    sma_series,
    volatility_20d,
)

_NO_VALUE_REASON = "{label} requiere >= {required} cierres (hay {n})"


@dataclass(frozen=True, slots=True)
class IndicatorValue:
    """Valor escalar de un indicador auxiliar con su motivo si falta dato."""

    key: str
    label: str
    value: Decimal | None
    n_bars: int
    required_bars: int
    reason: str
    unit: str = ""


@dataclass(frozen=True, slots=True)
class AuxiliaryIndicators:
    """Resultado inmutable de indicadores auxiliares y sus series alineadas."""

    n_bars: int
    periods_per_year: int
    ema20: IndicatorValue
    ema50: IndicatorValue
    sma20: IndicatorValue
    rsi14: IndicatorValue
    macd: IndicatorValue
    volatility_20d: IndicatorValue
    macd_signal_value: Decimal | None
    macd_histogram_value: Decimal | None
    ema20_series: tuple[Decimal | None, ...]
    ema50_series: tuple[Decimal | None, ...]
    sma20_series: tuple[Decimal | None, ...]
    rsi14_series: tuple[Decimal | None, ...]
    macd_line_series: tuple[Decimal | None, ...]
    macd_signal_series: tuple[Decimal | None, ...]
    macd_histogram_series: tuple[Decimal | None, ...]


def _card(
    *,
    key: str,
    label: str,
    value: Decimal | None,
    n: int,
    required: int,
    unit: str = "",
) -> IndicatorValue:
    reason = (
        ""
        if value is not None
        else _NO_VALUE_REASON.format(label=label, required=required, n=n)
    )
    return IndicatorValue(
        key=key,
        label=label,
        value=value,
        n_bars=n,
        required_bars=required,
        reason=reason,
        unit=unit,
    )


def compute_auxiliary_indicators(
    closes: Sequence[Decimal],
    *,
    periods_per_year: int = 365,
    currency: str = "",
) -> AuxiliaryIndicators:
    """Calcula EMA20, EMA50, SMA20, RSI14, MACD(12,26,9) y Volatilidad 20d.

    ``periods_per_year`` anualiza la volatilidad (365 cripto 1d, 252 sesiones).
    Las series tienen longitud ``len(closes)`` y estan alineadas por indice de
    vela. El valor escalar de MACD es la linea MACD (según la definición oficial); la senal y
    el histograma real se exponen ademas en campos propios.
    """
    ema20_series_v = ema_series(closes, 20)
    ema50_series_v = ema_series(closes, 50)
    sma20_series_v = sma_series(closes, 20)
    rsi14_series_v = rsi_series(closes, 14)
    macd_line_v, macd_signal_v, macd_hist_v = macd_series(closes, 12, 26, 9)

    n = len(ema20_series_v)
    ema20_last = ema20_series_v[-1] if n >= 20 else None
    ema50_last = ema50_series_v[-1] if n >= 50 else None
    sma20_last = sma20_series_v[-1] if n >= 20 else None
    rsi_last = rsi14_series_v[-1] if rsi14_series_v else None
    macd_last = macd_line_v[-1] if macd_line_v else None
    signal_last = macd_signal_v[-1] if macd_signal_v else None
    hist_last = macd_hist_v[-1] if macd_hist_v else None
    vol_value = volatility_20d(closes, 20, periods_per_year)

    return AuxiliaryIndicators(
        n_bars=n,
        periods_per_year=periods_per_year,
        ema20=_card(key="ema20", label="EMA 20", value=ema20_last, n=n, required=20, unit=currency),
        ema50=_card(key="ema50", label="EMA 50", value=ema50_last, n=n, required=50, unit=currency),
        sma20=_card(key="sma20", label="SMA 20", value=sma20_last, n=n, required=20, unit=currency),
        rsi14=_card(key="rsi14", label="RSI 14", value=rsi_last, n=n, required=15),
        macd=_card(key="macd", label="MACD (12,26,9)", value=macd_last, n=n, required=34, unit=currency),
        volatility_20d=_card(
            key="volatility_20d",
            label="Volatilidad anualizada 20d",
            value=vol_value,
            n=n,
            required=21,
            unit="%",
        ),
        macd_signal_value=signal_last,
        macd_histogram_value=hist_last,
        ema20_series=ema20_series_v,
        ema50_series=ema50_series_v,
        sma20_series=sma20_series_v,
        rsi14_series=rsi14_series_v,
        macd_line_series=macd_line_v,
        macd_signal_series=macd_signal_v,
        macd_histogram_series=macd_hist_v,
    )

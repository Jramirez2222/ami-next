"""CMP-32 Indicadores auxiliares: formulas puras en Decimal (sin red, sin reloj, sin IO)."""

from ami_next.domain.indicators.auxiliary import (
    AuxiliaryIndicators,
    IndicatorValue,
    compute_auxiliary_indicators,
)
from ami_next.domain.indicators.technical import (
    ema,
    ema_series,
    macd_series,
    rsi_series,
    sample_std,
    simple_returns,
    sma,
    sma_series,
    volatility_20d,
    _swing_high_low,
    _equal_highs_lows,
    _fakeout_events,
)

__all__ = [
    "AuxiliaryIndicators",
    "IndicatorValue",
    "compute_auxiliary_indicators",
    "ema",
    "ema_series",
    "macd_series",
    "rsi_series",
    "sample_std",
    "simple_returns",
    "sma",
    "sma_series",
    "volatility_20d",
    "_swing_high_low",
    "_equal_highs_lows",
    "_fakeout_events",
]

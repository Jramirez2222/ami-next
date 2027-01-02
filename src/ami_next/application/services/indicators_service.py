"""Servicio de aplicacion: DTO de indicadores auxiliares desde snapshot cerrado.

Orquesta las formulas puras de ``domain/indicators`` (CMP-32) sobre
``snapshot.bars`` exclusivamente (nunca usa ``MarketPreview`` ni velas abiertas)
y devuelve un DTO JSON-serializable para el frontend consumidor (D-009, ARQ-024).
No altera el snapshot, su payload canonico ni su hash (F1-CANON).
"""

from __future__ import annotations

from datetime import timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
from typing import Any

from ami_next.domain.errors import ValidationError
from ami_next.domain.indicators import (
    IndicatorValue,
    compute_auxiliary_indicators,
    _equal_highs_lows,
    _fakeout_events,
    _swing_high_low,
)
from ami_next.domain.models.snapshot import MarketSnapshot

UNAVAILABLE_TEXT = "no disponible"
TRADING_PERIODS_PER_YEAR = 252
CRYPTO_PERIODS_PER_YEAR = 365
_FORMAT_PRECISION = 50


def resolve_periods_per_year(symbol: str, interval: str, source: str = "") -> int:
    """Periodos por ano para annualizar la volatilidad diaria.

    - ``interval == "1d"`` y cripto spot (``source == "binance"`` o simbolo
      terminado en ``USDT``/``USDC``): 365 dias de calendario (cripto 24/7).
    - Cualquier otro caso: 252 sesiones (convencion de renta variable).
    """
    sym = symbol.upper() if isinstance(symbol, str) else ""
    if interval == "1d" and (
        source == "binance" or sym.endswith(("USDT", "USDC"))
    ):
        return CRYPTO_PERIODS_PER_YEAR
    return TRADING_PERIODS_PER_YEAR


def _quantize_text(value: Decimal, places: int) -> str:
    quantum = Decimal(1).scaleb(-places)
    with localcontext() as ctx:
        ctx.prec = _FORMAT_PRECISION
        quantized = value.quantize(quantum, rounding=ROUND_HALF_UP)
    return format(quantized, "f")


def _number_display(value: Decimal) -> str:
    magnitude = abs(value)
    if magnitude >= 1000:
        return _quantize_text(value, 2)
    if magnitude >= 1:
        return _quantize_text(value, 4)
    text = _quantize_text(value, 6)
    if Decimal(text) == 0 and value != 0:
        return _quantize_text(value, 10)
    return text


def _display_for(key: str, value: Decimal | None, available: bool) -> str:
    if not available or value is None:
        return UNAVAILABLE_TEXT
    if key == "rsi14":
        return _quantize_text(value, 2)
    if key == "volatility_20d":
        with localcontext() as ctx:
            ctx.prec = _FORMAT_PRECISION
            pct = value * Decimal(100)
        return _quantize_text(pct, 2) + " %"
    return _number_display(value)


def _optional_decimal_text(value: Decimal | None, available: bool) -> str | None:
    if not available or value is None:
        return None
    return format(value, "f")


def _series_payload(series: tuple[Decimal | None, ...]) -> list[str | None]:
    return [format(v, "f") if v is not None else None for v in series]


def _series_display(key: str, series: tuple[Decimal | None, ...]) -> list[str]:
    return [_display_for(key, v, v is not None) for v in series]


def _swing_date_text(bar: Any, interval: str) -> str:
    """Fecha visible del punto: solo dia en 1d; dia y hora UTC en intervalos menores."""
    instant = bar.open_time_utc.astimezone(timezone.utc)
    if interval == "1d":
        return instant.date().isoformat()
    return instant.strftime("%Y-%m-%d %H:%M UTC")


def _card_payload(
    item: IndicatorValue,
    *,
    has_snapshot: bool,
) -> dict[str, Any]:
    available = bool(has_snapshot and item.value is not None)
    reason = ""
    if not available:
        reason = (
            item.reason
            if has_snapshot
            else "sin snapshot de velas cerradas"
        )
    return {
        "key": item.key,
        "label": item.label,
        "value": _optional_decimal_text(item.value, available),
        "display": _display_for(item.key, item.value, available),
        "available": available,
        "n_bars": item.n_bars if has_snapshot else 0,
        "required_bars": item.required_bars,
        "reason": reason,
        "unit": item.unit,
    }


def build_indicators_payload(
    snapshot: MarketSnapshot | None,
    *,
    source: str = "",
    symbol: str = "",
    currency: str = "",
    interval: str = "",
    periods_per_year: int | None = None,
) -> dict[str, Any]:
    """Construye el DTO de indicadores a partir solo de ``snapshot.bars``.

    Si ``snapshot`` es ``None`` (o no tiene velas), todos los indicadores se
    reportan como no disponibles (``value=None``, ``display="no disponible"``).
    """
    if snapshot is not None and type(snapshot) is not MarketSnapshot:
        raise ValidationError("snapshot: se exige MarketSnapshot o None")

    has_snapshot = snapshot is not None and bool(snapshot.bars)
    if has_snapshot and snapshot is not None:
        closes = tuple(bar.close for bar in snapshot.bars)
        eff_symbol = symbol or snapshot.symbol
        eff_interval = interval or snapshot.interval
        eff_currency = currency or snapshot.bars[0].currency
    else:
        closes = ()
        eff_symbol = symbol
        eff_interval = interval or "1d"
        eff_currency = currency

    if periods_per_year is not None:
        if type(periods_per_year) is not int or periods_per_year < 1:
            raise ValidationError("periods_per_year: se exige entero >= 1")
        ppy = periods_per_year
    else:
        ppy = resolve_periods_per_year(eff_symbol, eff_interval, source)
    # --- Compute swing high/low points (DET-02) ---
    # Solo se calcula cuando hay suficientes velas cerradas (minimo 11: 5 anteriores + el punto + 5 posteriores)
    swing_points: tuple[dict[str, str], ...] = ()
    equal_levels: tuple[dict[str, object], ...] = ()
    fakeouts: tuple[dict[str, object], ...] = ()
    if has_snapshot and snapshot is not None and len(snapshot.bars) >= 11:
        closes_list = tuple(bar.close for bar in snapshot.bars)
        highs_list = tuple(bar.high for bar in snapshot.bars)
        lows_list = tuple(bar.low for bar in snapshot.bars)
        swing_result = _swing_high_low(closes_list, highs_list, lows_list)
        swing_points = tuple(
            {
                "date": _swing_date_text(snapshot.bars[idx], eff_interval),
                "type": tipo,
                "price": str(precio) if precio is not None else "",
                "confirmed_date": _swing_date_text(
                    snapshot.bars[int(confirmacion_idx)], eff_interval
                ),
            }
            for idx, precio, tipo, confirmacion_idx in swing_result
        )
        # --- Equal Highs / Equal Lows (DET-06 / DET-07) ---
        equal_domain = _equal_highs_lows(swing_result, closes_list)
        equal_levels = tuple(
            {
                "type": lvl["type"],
                "ref_price": format(lvl["ref_price"], "f"),
                "swing_dates": [
                    _swing_date_text(snapshot.bars[i], eff_interval)
                    for i in lvl["swing_indices"]  # type: ignore[union-attr]
                ],
                "confirmed_date": _swing_date_text(
                    snapshot.bars[int(lvl["confirmed_idx"])], eff_interval  # type: ignore[arg-type]
                ),
                "status": lvl["status"],
                "broken_date": (
                    _swing_date_text(snapshot.bars[int(lvl["broken_idx"])], eff_interval)  # type: ignore[arg-type]
                    if lvl["broken_idx"] is not None
                    else None
                ),
            }
            for lvl in equal_domain
        )
        # --- Fakeouts / Falsas rupturas (DET-14) ---
        fakeout_domain = _fakeout_events(equal_domain, highs_list, lows_list, closes_list)
        fakeouts = tuple(
            {
                "level_type": fo["level_type"],
                "ref_price": format(fo["ref_price"], "f"),  # type: ignore[arg-type]
                "level_confirmed_date": _swing_date_text(
                    snapshot.bars[int(fo["level_confirmed_idx"])], eff_interval  # type: ignore[arg-type]
                ),
                "date": _swing_date_text(snapshot.bars[int(fo["idx"])], eff_interval),  # type: ignore[arg-type]
                "direction": fo["direction"],
                "wick_extreme": format(fo["wick_extreme"], "f"),  # type: ignore[arg-type]
                "close": format(fo["close"], "f"),  # type: ignore[arg-type]
                "status": fo["status"],
                "invalidated_date": (
                    _swing_date_text(snapshot.bars[int(fo["invalidated_idx"])], eff_interval)  # type: ignore[arg-type]
                    if fo["invalidated_idx"] is not None
                    else None
                ),
            }
            for fo in fakeout_domain
        )

    result = compute_auxiliary_indicators(
        closes,
        periods_per_year=ppy,
        currency=eff_currency,
    )

    cards = [
        _card_payload(result.ema20, has_snapshot=has_snapshot),
        _card_payload(result.ema50, has_snapshot=has_snapshot),
        _card_payload(result.sma20, has_snapshot=has_snapshot),
        _card_payload(result.rsi14, has_snapshot=has_snapshot),
        _card_payload(result.macd, has_snapshot=has_snapshot),
        _card_payload(result.volatility_20d, has_snapshot=has_snapshot),
    ]

    macd_card = cards[4]
    macd_available = bool(has_snapshot and result.macd.value is not None)
    macd_card["signal"] = _optional_decimal_text(result.macd_signal_value, macd_available)
    macd_card["signal_display"] = _display_for("macd", result.macd_signal_value, macd_available)
    macd_card["histogram"] = _optional_decimal_text(result.macd_histogram_value, macd_available)
    macd_card["histogram_display"] = _display_for(
        "macd", result.macd_histogram_value, macd_available
    )

    def _overlay(
        card: dict[str, Any],
        series: tuple[Decimal | None, ...],
        color: str,
    ) -> dict[str, Any]:
        return {
            "label": card["label"],
            "available": card["available"],
            "display": card["display"],
            "reason": card["reason"],
            "required_bars": card["required_bars"],
            "color": color,
            "series": _series_payload(series) if has_snapshot else [],
            "series_display": (
                _series_display(card["key"], series) if has_snapshot else []
            ),
        }

    rsi_card = cards[3]
    macd_reason = macd_card["reason"]

    return {
        "available": has_snapshot,
        "snapshot_id": snapshot.snapshot_id if (has_snapshot and snapshot is not None) else None,
        "last_closed_day": (
            snapshot.bars[-1].open_time_utc.date().isoformat()
            if (has_snapshot and snapshot is not None)
            else None
        ),
        "n_bars": result.n_bars if has_snapshot else 0,
        "interval": eff_interval,
        "periods_per_year": ppy,
        "swing_points": swing_points,
        "equal_levels": equal_levels,
        "fakeouts": fakeouts,
        "precision": "decimal",
        "unavailable_label": UNAVAILABLE_TEXT,
        "cards": cards,
        "overlays": {
            "ema20": _overlay(cards[0], result.ema20_series, "#f2b24a"),
            "ema50": _overlay(cards[1], result.ema50_series, "#c084fc"),
            "sma20": _overlay(cards[2], result.sma20_series, "#38bdf8"),
        },
        "rsi": {
            "label": rsi_card["label"],
            "available": rsi_card["available"],
            "value": rsi_card["value"],
            "display": rsi_card["display"],
            "n_bars": rsi_card["n_bars"],
            "required_bars": rsi_card["required_bars"],
            "reason": rsi_card["reason"],
            "series": _series_payload(result.rsi14_series) if has_snapshot else [],
            "series_display": _series_display("rsi14", result.rsi14_series) if has_snapshot else [],
        },
        "macd": {
            "label": macd_card["label"],
            "available": macd_available,
            "value": macd_card["value"],
            "display": macd_card["display"],
            "signal": macd_card["signal"],
            "signal_display": macd_card["signal_display"],
            "histogram": macd_card["histogram"],
            "histogram_display": macd_card["histogram_display"],
            "n_bars": macd_card["n_bars"],
            "required_bars": macd_card["required_bars"],
            "reason": macd_reason,
            "line_series": _series_payload(result.macd_line_series) if has_snapshot else [],
            "signal_series": _series_payload(result.macd_signal_series) if has_snapshot else [],
            "histogram_series": _series_payload(result.macd_histogram_series) if has_snapshot else [],
            "line_series_display": _series_display("macd", result.macd_line_series) if has_snapshot else [],
            "signal_series_display": _series_display("macd", result.macd_signal_series) if has_snapshot else [],
            "histogram_series_display": _series_display("macd", result.macd_histogram_series) if has_snapshot else [],
        },
    }

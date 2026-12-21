"""Validacion compartida de campos OHLCV (extraida de Candle, F1).

[PROPUESTA: reutilizada por Candle y OpenCandle; comportamiento identico al original.]
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from ami_next.domain.errors import ValidationError

_PRICE_FIELDS = ("open", "high", "low", "close")
_CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


def _require_decimal(value: Any, field: str) -> Decimal:
    if type(value) is not Decimal:
        raise ValidationError(f"{field}: se exige Decimal de tipo exacto")
    if not value.is_finite():
        raise ValidationError(f"{field}: Decimal no finito")
    return value


def validate_ohlcv(
    *,
    open: Any,
    high: Any,
    low: Any,
    close: Any,
    volume: Any,
    currency: Any,
    provider: Any,
) -> None:
    """Valida OHLCV, moneda y proveedor con los mismos mensajes que Candle."""
    valores = {"open": open, "high": high, "low": low, "close": close}
    for field in _PRICE_FIELDS:
        price = _require_decimal(valores[field], field)
        if price <= 0:
            raise ValidationError(f"{field}: el precio debe ser > 0")

    _require_decimal(volume, "volume")
    if volume < 0:
        raise ValidationError("volume: debe ser >= 0")

    if high < max(open, close, low):
        raise ValidationError("high incoherente con open/close/low")
    if low > min(open, close, high):
        raise ValidationError("low incoherente con open/close/high")

    if type(currency) is not str or _CURRENCY_PATTERN.fullmatch(currency) is None:
        raise ValidationError("currency: se exige ^[A-Z]{3}$ en ASCII")
    if (
        type(provider) is not str
        or not provider
        or provider.strip() != provider
    ):
        raise ValidationError(
            "provider: str no vacio y sin espacios en los extremos"
        )

"""Validacion compartida de campos OHLCV (extraida de Candle, F1).

[PROPUESTA, decision D-0xx pendiente] P-19: currency representa el codigo del
activo de cotizacion (no ISO-4217); el MVP cotiza en USDT. Reutilizada por
Candle y OpenCandle.
"""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

from ami_next.domain.errors import ValidationError

_PRICE_FIELDS = ("open", "high", "low", "close")
CURRENCY_PATTERN = re.compile(r"^[A-Z0-9]{3,10}$")


def is_valid_currency(value: Any) -> bool:
    """Valida el codigo del activo de cotizacion: str exacto, 3-10 A-Z0-9."""
    return type(value) is str and CURRENCY_PATTERN.fullmatch(value) is not None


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

    if not is_valid_currency(currency):
        raise ValidationError(
            "currency: codigo de activo de cotizacion, 3 a 10 caracteres A-Z0-9"
        )
    if (
        type(provider) is not str
        or not provider
        or provider.strip() != provider
    ):
        raise ValidationError(
            "provider: str no vacio y sin espacios en los extremos"
        )

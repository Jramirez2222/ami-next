"""C-01 Candle: tipo estructural minimo.

La semantica completa pertenece a F2. Reglas [PROPUESTA] sujetas a R-021 en lo
relativo a canonicalizacion.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from ami_next.domain.errors import ValidationError
from ami_next.domain.temporal import require_utc

_CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
_PRICE_FIELDS = ("open", "high", "low", "close")


def _require_decimal(value: Any, field: str) -> Decimal:
    if type(value) is not Decimal:
        raise ValidationError(f"{field}: se exige Decimal de tipo exacto")
    if not value.is_finite():
        raise ValidationError(f"{field}: Decimal no finito")
    return value


@dataclass(frozen=True, slots=True)
class Candle:
    """Vela OHLCV cerrada (C-01), inmutable y validada en construccion."""

    open_time_utc: datetime
    close_time_utc: datetime
    available_at_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    currency: str
    provider: str
    is_simulated: bool = False

    def __post_init__(self) -> None:
        require_utc(self.open_time_utc, "open_time_utc")
        require_utc(self.close_time_utc, "close_time_utc")
        require_utc(self.available_at_utc, "available_at_utc")

        if self.open_time_utc >= self.close_time_utc:
            raise ValidationError("open_time_utc debe ser anterior a close_time_utc")
        if self.available_at_utc < self.close_time_utc:
            raise ValidationError(
                "available_at_utc no puede preceder a close_time_utc (anti-lookahead)"
            )

        for field in _PRICE_FIELDS:
            price = _require_decimal(getattr(self, field), field)
            if price <= 0:
                raise ValidationError(f"{field}: el precio debe ser > 0")

        _require_decimal(self.volume, "volume")
        if self.volume < 0:
            raise ValidationError("volume: debe ser >= 0")

        if self.high < max(self.open, self.close, self.low):
            raise ValidationError("high incoherente con open/close/low")
        if self.low > min(self.open, self.close, self.high):
            raise ValidationError("low incoherente con open/close/high")

        if type(self.currency) is not str or _CURRENCY_PATTERN.fullmatch(self.currency) is None:
            raise ValidationError("currency: se exige ^[A-Z]{3}$ en ASCII")
        if (
            type(self.provider) is not str
            or not self.provider
            or self.provider.strip() != self.provider
        ):
            raise ValidationError(
                "provider: str no vacio y sin espacios en los extremos"
            )
        if type(self.is_simulated) is not bool:
            raise ValidationError("is_simulated: se exige bool exacto")

    def to_payload(self) -> dict[str, Any]:
        return {
            "open_time_utc": self.open_time_utc,
            "close_time_utc": self.close_time_utc,
            "available_at_utc": self.available_at_utc,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "currency": self.currency,
            "provider": self.provider,
            "is_simulated": self.is_simulated,
        }

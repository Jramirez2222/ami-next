"""C-01 Candle: vela OHLCV cerrada, inmutable y validable.

Convencion de cierre (documentada, sin cambio de comportamiento):
- close_time_utc = open_time_utc + intervalo (limite exclusivo).
- Una vela esta cerrada cuando close_time_utc <= ahora.
- El proveedor convierte el cierre de su API sumando lo necesario.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from ami_next.domain.errors import ValidationError
from ami_next.domain.ohlcv import validate_ohlcv
from ami_next.domain.temporal import require_utc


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

        validate_ohlcv(
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            volume=self.volume,
            currency=self.currency,
            provider=self.provider,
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

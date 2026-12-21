"""C-03 OpenCandle: vela abierta/incompleta para preview.

close_time_utc es el cierre PREVISTO; close es el ultimo precio observado.
[PROPUESTA: tipo propio; Candle no se toca porque exige available_at >= close_time]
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
class OpenCandle:
    """Vela OHLCV abierta (C-03), inmutable y validada en construccion."""

    open_time_utc: datetime
    close_time_utc: datetime
    observed_at_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    currency: str
    provider: str
    is_simulated: bool = False
    is_preview: bool = True

    def __post_init__(self) -> None:
        require_utc(self.open_time_utc, "open_time_utc")
        require_utc(self.close_time_utc, "close_time_utc")
        require_utc(self.observed_at_utc, "observed_at_utc")

        if self.open_time_utc >= self.close_time_utc:
            raise ValidationError("open_time_utc debe ser anterior a close_time_utc")
        if not (self.open_time_utc <= self.observed_at_utc < self.close_time_utc):
            raise ValidationError(
                "observed_at_utc debe estar dentro de [open_time_utc, close_time_utc)"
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
        if type(self.is_preview) is not bool:
            raise ValidationError("is_preview: se exige bool exacto")
        if self.is_preview is not True:
            raise ValidationError("is_preview: debe ser True")

    def to_payload(self) -> dict[str, Any]:
        return {
            "open_time_utc": self.open_time_utc,
            "close_time_utc": self.close_time_utc,
            "observed_at_utc": self.observed_at_utc,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "currency": self.currency,
            "provider": self.provider,
            "is_simulated": self.is_simulated,
            "is_preview": self.is_preview,
        }

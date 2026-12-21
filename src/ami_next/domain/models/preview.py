"""C-03 MarketPreview: vista provisional de vela abierta.

Identidad de C-03 con prefijo prev-: 06 declara preview_id y 05 declara snapshot_id
(derivado); se sigue 06 y la auditoria 23. D-0xx pendiente.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ami_next.domain import canonical
from ami_next.domain.errors import SnapshotIntegrityError, ValidationError
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.temporal import require_utc
from ami_next.domain.values.interval import Interval
from ami_next.domain.values.symbol import Symbol


def compose_preview_payload(
    *,
    symbol: str,
    interval: str,
    open_bar: OpenCandle,
    as_of_utc: datetime,
    ttl_seconds: int,
    is_preview: bool,
) -> dict[str, Any]:
    """Compone el cuerpo canonico de C-03, sin preview_id."""
    return {
        "symbol": symbol,
        "interval": interval,
        "open_bar": open_bar.to_payload(),
        "as_of_utc": as_of_utc,
        "ttl_seconds": ttl_seconds,
        "is_preview": is_preview,
    }


def derive_preview_id(payload: dict[str, Any]) -> str:
    return canonical.short_id(payload, prefix="prev")


@dataclass(frozen=True, slots=True, eq=False)
class MarketPreview:
    """Preview oficial de vela abierta (C-03), inmutable."""

    preview_id: str
    symbol: str
    interval: str
    open_bar: OpenCandle
    as_of_utc: datetime
    ttl_seconds: int
    is_preview: bool

    def __post_init__(self) -> None:
        # 1. Campos de identidad textual.
        for name in ("preview_id", "symbol", "interval"):
            if type(getattr(self, name)) is not str:
                raise ValidationError(f"{name}: se exige str de tipo exacto")

        # 2. Forma de symbol e interval (la pertenencia al catalogo es de factory).
        Symbol(self.symbol)
        Interval(self.interval)

        # 3. open_bar exacto.
        if type(self.open_bar) is not OpenCandle:
            raise ValidationError("open_bar: se exige OpenCandle de tipo exacto")

        # 4. as_of_utc UTC.
        require_utc(self.as_of_utc, "as_of_utc")

        # 5. ttl_seconds int exacto > 0 (rechaza bool y float).
        if type(self.ttl_seconds) is not int or self.ttl_seconds <= 0:
            raise ValidationError("ttl_seconds: se exige int > 0 de tipo exacto")

        # 6. is_preview bool exacto y True.
        if type(self.is_preview) is not bool:
            raise ValidationError("is_preview: se exige bool exacto")
        if self.is_preview is not True:
            raise ValidationError("is_preview: debe ser True")

        # 7. [PROPUESTA] ventana temporal de la vela abierta.
        if not (
            self.open_bar.open_time_utc <= self.as_of_utc < self.open_bar.close_time_utc
        ):
            raise ValidationError(
                "as_of_utc debe estar dentro de [open_time_utc, close_time_utc) de open_bar"
            )
        if self.open_bar.observed_at_utc > self.as_of_utc:
            raise ValidationError("open_bar.observed_at_utc no puede ser posterior a as_of_utc")

        # 8. Identidad derivada, siempre al final.
        derivado = derive_preview_id(self.payload())
        if self.preview_id != derivado:
            raise SnapshotIntegrityError(
                f"preview_id no coincide con la identidad derivada: {derivado}"
            )

    def payload(self) -> dict[str, Any]:
        return compose_preview_payload(
            symbol=self.symbol,
            interval=self.interval,
            open_bar=self.open_bar,
            as_of_utc=self.as_of_utc,
            ttl_seconds=self.ttl_seconds,
            is_preview=self.is_preview,
        )

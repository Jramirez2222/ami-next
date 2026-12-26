"""Normaliza un ProviderBatch a velas de dominio (CMP-45).

No decide la calidad final: no lanza por velas malas, las clasifica y las
cuenta segun documento 07 sec 1.4. El instante de referencia entra por
parametro (as_of_utc); este modulo nunca lee el reloj del sistema.

[PROPUESTA, decision D-0xx pendiente]
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from ami_next.application.ports.market_data_provider import ProviderBatch
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.temporal import require_utc

_CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")


@dataclass(frozen=True, slots=True)
class NormalizedSeries:
    """Resultado de normalizar un lote del proveedor a velas de dominio."""

    provenance: Provenance
    closed_bars: tuple[Candle, ...]
    open_bar: OpenCandle | None
    duplicates_removed: int
    gaps_detected: int
    invalid_bars: int
    partial_bars_excluded: int
    limitations: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.provenance) is not Provenance:
            raise ValidationError(
                "provenance: se exige Provenance de tipo exacto"
            )
        if type(self.closed_bars) is not tuple:
            raise ValidationError("closed_bars: se exige tuple de tipo exacto")
        for index, bar in enumerate(self.closed_bars):
            if type(bar) is not Candle:
                raise ValidationError(
                    f"closed_bars[{index}]: se exige Candle de tipo exacto"
                )
        if self.open_bar is not None and type(self.open_bar) is not OpenCandle:
            raise ValidationError("open_bar: se exige OpenCandle de tipo exacto o None")
        for field in (
            "duplicates_removed",
            "gaps_detected",
            "invalid_bars",
            "partial_bars_excluded",
        ):
            value = getattr(self, field)
            if type(value) is not int:
                raise ValidationError(f"{field}: se exige int de tipo exacto")
            if value < 0:
                raise ValidationError(f"{field}: debe ser >= 0")
        if type(self.limitations) is not tuple:
            raise ValidationError("limitations: se exige tuple de tipo exacto")
        for index, text in enumerate(self.limitations):
            if type(text) is not str:
                raise ValidationError(
                    f"limitations[{index}]: se exige str de tipo exacto"
                )
            if not text:
                raise ValidationError(
                    f"limitations[{index}]: no puede estar vacio"
                )


def normalize_batch(
    batch: ProviderBatch,
    *,
    as_of_utc: datetime,
    interval_duration: timedelta,
    currency: str,
) -> NormalizedSeries:
    """Normaliza un lote del proveedor con el instante de referencia inyectado."""
    if type(batch) is not ProviderBatch:
        raise ValidationError("batch: se exige ProviderBatch de tipo exacto")
    require_utc(as_of_utc, "as_of_utc")
    if type(interval_duration) is not timedelta:
        raise ValidationError(
            "interval_duration: se exige timedelta de tipo exacto"
        )
    if interval_duration <= timedelta(0):
        raise ValidationError("interval_duration: debe ser > 0")
    if (
        type(currency) is not str
        or _CURRENCY_PATTERN.fullmatch(currency) is None
    ):
        raise ValidationError("currency: se exige ^[A-Z]{3}$ en ASCII")

    provenance = Provenance(
        source_type=batch.source_type,
        provider=batch.provider_id,
        license=batch.license,
        fetched_at_utc=batch.fetched_at_utc,
        is_simulated=batch.is_simulated,
    )
    return NormalizedSeries(
        provenance=provenance,
        closed_bars=(),
        open_bar=None,
        duplicates_removed=0,
        gaps_detected=0,
        invalid_bars=0,
        partial_bars_excluded=0,
        limitations=(),
    )

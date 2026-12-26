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


def _add_limitation(limitations: list[str], text: str) -> None:
    """Registra una limitacion sin repetir textos, en orden de aparicion."""
    if text not in limitations:
        limitations.append(text)


def _resolve_continuity(
    ordenadas: tuple[Candle, ...],
    interval_duration: timedelta,
    limitations: list[str],
) -> tuple[tuple[Candle, ...], int, int]:
    """Descarta solapes y desalineadas; cuenta velas faltantes en los huecos."""
    conservadas: list[Candle] = []
    invalid_bars = 0
    gaps_detected = 0
    for actual in ordenadas:
        if not conservadas:
            conservadas.append(actual)
            continue
        anterior = conservadas[-1]
        delta = actual.open_time_utc - anterior.close_time_utc
        if delta < timedelta(0):
            invalid_bars += 1
            _add_limitation(limitations, "solape entre velas")
            continue
        if delta == timedelta(0):
            conservadas.append(actual)
            continue
        faltantes, resto = divmod(delta, interval_duration)
        if resto != timedelta(0):
            invalid_bars += 1
            _add_limitation(limitations, "desalineada")
            continue
        gaps_detected += faltantes
        conservadas.append(actual)
    return tuple(conservadas), invalid_bars, gaps_detected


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
    limitations: list[str] = []
    invalid_bars = 0
    duplicates_removed = 0
    partial_bars_excluded = 0
    closed_valid: list[Candle] = []
    open_bar: OpenCandle | None = None

    for bar in batch.bars:
        if bar.close_time_utc != bar.open_time_utc + interval_duration:
            invalid_bars += 1
            _add_limitation(limitations, "duracion de vela distinta del intervalo")
            continue
        if bar.open_time_utc > as_of_utc:
            invalid_bars += 1
            _add_limitation(limitations, "vela con apertura futura")
            continue
        if bar.close_time_utc <= as_of_utc:
            if batch.fetched_at_utc < bar.close_time_utc:
                partial_bars_excluded += 1
                _add_limitation(limitations, "vela capturada antes de cerrar")
                continue
            try:
                closed_valid.append(
                    Candle(
                        open_time_utc=bar.open_time_utc,
                        close_time_utc=bar.close_time_utc,
                        available_at_utc=batch.fetched_at_utc,
                        open=bar.open,
                        high=bar.high,
                        low=bar.low,
                        close=bar.close,
                        volume=bar.volume,
                        currency=currency,
                        provider=batch.provider_id,
                        is_simulated=batch.is_simulated,
                    )
                )
            except ValidationError as exc:
                invalid_bars += 1
                _add_limitation(limitations, str(exc))
            continue

        try:
            candidate = OpenCandle(
                open_time_utc=bar.open_time_utc,
                close_time_utc=bar.close_time_utc,
                observed_at_utc=batch.fetched_at_utc,
                open=bar.open,
                high=bar.high,
                low=bar.low,
                close=bar.close,
                volume=bar.volume,
                currency=currency,
                provider=batch.provider_id,
                is_simulated=batch.is_simulated,
                is_preview=True,
            )
        except ValidationError as exc:
            invalid_bars += 1
            _add_limitation(limitations, str(exc))
            continue
        if open_bar is not None:
            if candidate != open_bar:
                invalid_bars += 1
                _add_limitation(limitations, "mas de una vela abierta")
            continue
        open_bar = candidate

    agrupadas: dict[datetime, list[Candle]] = {}
    for candle in closed_valid:
        agrupadas.setdefault(candle.open_time_utc, []).append(candle)
    deduplicadas: list[Candle] = []
    for grupo in agrupadas.values():
        if all(candle == grupo[0] for candle in grupo[1:]):
            deduplicadas.append(grupo[0])
            duplicates_removed += len(grupo) - 1
        else:
            invalid_bars += len(grupo)
            _add_limitation(limitations, "duplicado con valores distintos")

    ordenadas = tuple(
        sorted(deduplicadas, key=lambda candle: candle.open_time_utc)
    )
    conservadas, invalidas_continuidad, gaps_detected = _resolve_continuity(
        ordenadas, interval_duration, limitations
    )
    invalid_bars += invalidas_continuidad

    return NormalizedSeries(
        provenance=provenance,
        closed_bars=conservadas,
        open_bar=open_bar,
        duplicates_removed=duplicates_removed,
        gaps_detected=gaps_detected,
        invalid_bars=invalid_bars,
        partial_bars_excluded=partial_bars_excluded,
        limitations=tuple(limitations),
    )

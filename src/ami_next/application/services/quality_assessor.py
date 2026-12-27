"""Produce el QualityReport (C-04) de una NormalizedSeries.

Funcion pura: el instante entra por parametro (as_of_utc), sin reloj del
sistema. Solo quality_status "ok" habilitara el analisis (documento 07 sec 1.3).
No se producen los estados "anomaly" ni "unknown" en F2: "anomaly" es opt-in
y su regla depende de una decision DP posterior.

[PROPUESTA, decision D-0xx pendiente]
"""

from __future__ import annotations

from datetime import datetime, timedelta

from ami_next.application.services.candle_normalizer import NormalizedSeries
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.temporal import require_utc


def _add_limitation(limitations: list[str], text: str) -> None:
    """Registra una limitacion sin repetir textos, en orden de aparicion."""
    if text not in limitations:
        limitations.append(text)


def assess_quality(
    series: NormalizedSeries,
    *,
    as_of_utc: datetime,
    interval_duration: timedelta,
    min_bars: int,
    stale_after: timedelta,
    requested_bars: int | None = None,
) -> QualityReport:
    """Evalua la calidad de una serie normalizada con el instante inyectado."""
    if type(series) is not NormalizedSeries:
        raise ValidationError("series: se exige NormalizedSeries de tipo exacto")
    require_utc(as_of_utc, "as_of_utc")
    if type(interval_duration) is not timedelta:
        raise ValidationError(
            "interval_duration: se exige timedelta de tipo exacto"
        )
    if interval_duration <= timedelta(0):
        raise ValidationError("interval_duration: debe ser > 0")
    if type(min_bars) is not int:
        raise ValidationError("min_bars: se exige int de tipo exacto")
    if min_bars < 1:
        raise ValidationError("min_bars: debe ser >= 1")
    if type(stale_after) is not timedelta:
        raise ValidationError("stale_after: se exige timedelta de tipo exacto")
    if stale_after < interval_duration:
        raise ValidationError("stale_after: debe ser >= interval_duration")
    if requested_bars is not None:
        if type(requested_bars) is not int:
            raise ValidationError(
                "requested_bars: se exige int de tipo exacto o None"
            )
        if requested_bars < 1:
            raise ValidationError("requested_bars: debe ser >= 1")

    bars_used = len(series.closed_bars)
    if series.closed_bars:
        last = series.closed_bars[-1]
        staleness = max(as_of_utc - last.close_time_utc, timedelta(0))
        staleness_minutes = int(staleness.total_seconds() // 60)
    else:
        staleness = timedelta(0)
        staleness_minutes = 0

    if series.invalid_bars > 0:
        quality_status = "error"
    elif bars_used < min_bars:
        quality_status = "insufficient"
    elif staleness > stale_after:
        quality_status = "stale"
    elif staleness > interval_duration or series.partial_bars_excluded > 0:
        quality_status = "delayed"
    else:
        quality_status = "ok"

    limitations = list(series.limitations)
    if series.invalid_bars > 0:
        _add_limitation(limitations, "calidad error: hay velas invalidas")
    if bars_used < min_bars:
        _add_limitation(
            limitations, "calidad insufficient: menos velas cerradas que el minimo"
        )
    if staleness > stale_after:
        _add_limitation(
            limitations, "calidad stale: la ultima vela cerrada es demasiado antigua"
        )
    if staleness > interval_duration or series.partial_bars_excluded > 0:
        _add_limitation(
            limitations,
            "calidad delayed: datos con retraso o capturados antes del cierre",
        )
    if requested_bars is not None and bars_used < requested_bars:
        _add_limitation(limitations, "menos velas de las pedidas")
    if bars_used == 0:
        _add_limitation(limitations, "sin velas cerradas")

    return QualityReport(
        quality_status=quality_status,
        staleness_minutes=staleness_minutes,
        bars_used=bars_used,
        provenance=series.provenance,
        is_simulated=series.provenance.is_simulated,
        gaps_detected=series.gaps_detected,
        duplicates_removed=series.duplicates_removed,
        limitations=tuple(limitations),
    )

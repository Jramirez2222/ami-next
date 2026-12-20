"""C-04 QualityReport: tipo estructural minimo.

Las reglas de calidad completas pertenecen a F2. Catalogo [PROPUESTA].
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ami_next.domain.errors import ValidationError

# Catalogo [PROPUESTA]; las reglas de calidad completas dependen de F2.
QUALITY_STATUSES = ("ok", "degraded", "stale", "insufficient", "unknown")


def _require_count(value: Any, field: str) -> int:
    if type(value) is not int:
        raise ValidationError(f"{field}: se exige int de tipo exacto")
    if value < 0:
        raise ValidationError(f"{field}: debe ser >= 0")
    return value


@dataclass(frozen=True, slots=True)
class QualityReport:
    """Resumen estructural de calidad de un dato (C-04), inmutable."""

    quality_status: str
    bars_used: int
    staleness_minutes: int
    is_simulated: bool

    def __post_init__(self) -> None:
        if (
            type(self.quality_status) is not str
            or self.quality_status not in QUALITY_STATUSES
        ):
            raise ValidationError(
                f"quality_status: valor no permitido: {self.quality_status!r}"
            )
        _require_count(self.bars_used, "bars_used")
        _require_count(self.staleness_minutes, "staleness_minutes")
        if type(self.is_simulated) is not bool:
            raise ValidationError("is_simulated: se exige bool exacto")

    def to_payload(self) -> dict[str, Any]:
        return {
            "quality_status": self.quality_status,
            "bars_used": self.bars_used,
            "staleness_minutes": self.staleness_minutes,
            "is_simulated": self.is_simulated,
        }

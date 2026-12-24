"""C-04 QualityReport: tipo estructural alineado al contrato.

Las reglas de calidad completas pertenecen a F2. Catalogo [PROPUESTA].
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ami_next.domain.errors import ValidationError
from ami_next.domain.models.provenance import Provenance

# Catalogo [PROPUESTA]; las reglas de calidad completas dependen de F2.
QUALITY_STATUSES = (
    "ok",
    "delayed",
    "stale",
    "insufficient",
    "error",
    "unknown",
    "anomaly",
)


def _require_count(value: Any, field: str) -> int:
    if type(value) is not int:
        raise ValidationError(f"{field}: se exige int de tipo exacto")
    if value < 0:
        raise ValidationError(f"{field}: debe ser >= 0")
    return value


def _require_optional_count(value: Any, field: str) -> int | None:
    if value is None:
        return None
    return _require_count(value, field)


def _require_limitations(value: Any) -> tuple[str, ...]:
    if type(value) is not tuple:
        raise ValidationError("limitations: se exige tuple de tipo exacto")
    for item in value:
        if type(item) is not str:
            raise ValidationError("limitations: los elementos deben ser str exactos")
        if not item:
            raise ValidationError("limitations: los elementos no pueden estar vacios")
    return value


@dataclass(frozen=True, slots=True)
class QualityReport:
    """Resumen estructural de calidad de un dato (C-04), inmutable."""

    quality_status: str
    staleness_minutes: int
    bars_used: int
    provenance: Provenance
    is_simulated: bool
    gaps_detected: int | None = None
    duplicates_removed: int | None = None
    limitations: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            type(self.quality_status) is not str
            or self.quality_status not in QUALITY_STATUSES
        ):
            raise ValidationError(
                f"quality_status: valor no permitido: {self.quality_status!r}"
            )
        _require_count(self.staleness_minutes, "staleness_minutes")
        _require_count(self.bars_used, "bars_used")
        if type(self.provenance) is not Provenance:
            raise ValidationError("provenance: se exige Provenance exacto")
        if type(self.is_simulated) is not bool:
            raise ValidationError("is_simulated: se exige bool exacto")
        _require_optional_count(self.gaps_detected, "gaps_detected")
        _require_optional_count(self.duplicates_removed, "duplicates_removed")
        _require_limitations(self.limitations)

    def to_payload(self) -> dict[str, Any]:
        return {
            "quality_status": self.quality_status,
            "staleness_minutes": self.staleness_minutes,
            "bars_used": self.bars_used,
            "provenance": self.provenance.to_payload(),
            "is_simulated": self.is_simulated,
            "gaps_detected": self.gaps_detected,
            "duplicates_removed": self.duplicates_removed,
            "limitations": list(self.limitations),
        }

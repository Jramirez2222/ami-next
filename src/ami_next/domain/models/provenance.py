"""C-05 Provenance: tipo estructural alineado al contrato.

Catalogo de source_type [PROPUESTA]; su semantica completa depende de F2.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from ami_next.domain.errors import ValidationError
from ami_next.domain.temporal import require_utc

# Catalogo [PROPUESTA]; su semantica completa depende de F2.
PROVENANCE_SOURCE_TYPES = ("observed", "simulated", "derived", "hypothesis", "imported")


def _require_text(value: Any, field: str) -> str:
    if type(value) is not str:
        raise ValidationError(f"{field}: se exige str de tipo exacto")
    if not value:
        raise ValidationError(f"{field}: no puede estar vacio")
    if value.strip() != value:
        raise ValidationError(f"{field}: sin espacios en los extremos")
    return value


@dataclass(frozen=True, slots=True)
class Provenance:
    """Procedencia declarada de un dato (C-05), inmutable."""

    source_type: str
    provider: str
    license: str
    fetched_at_utc: datetime
    is_simulated: bool

    def __post_init__(self) -> None:
        if (
            type(self.source_type) is not str
            or self.source_type not in PROVENANCE_SOURCE_TYPES
        ):
            raise ValidationError(
                f"source_type: valor no permitido: {self.source_type!r}"
            )
        _require_text(self.provider, "provider")
        _require_text(self.license, "license")
        require_utc(self.fetched_at_utc, "fetched_at_utc")
        if type(self.is_simulated) is not bool:
            raise ValidationError("is_simulated: se exige bool exacto")
        if (self.source_type == "simulated") != self.is_simulated:
            raise ValidationError(
                "source_type simulated debe coincidir con is_simulated"
            )

    def to_payload(self) -> dict[str, Any]:
        return {
            "source_type": self.source_type,
            "provider": self.provider,
            "license": self.license,
            "fetched_at_utc": self.fetched_at_utc,
            "is_simulated": self.is_simulated,
        }

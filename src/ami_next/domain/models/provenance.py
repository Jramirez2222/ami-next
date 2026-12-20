"""C-05 Provenance: tipo estructural minimo.

La semantica completa pertenece a F2. Catalogo [PROPUESTA].
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ami_next.domain.errors import ValidationError

# Catalogo [PROPUESTA]; su semantica completa depende de F2.
PROVENANCE_KINDS = ("observed", "derived", "simulated", "unknown")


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

    kind: str
    source: str
    license_ref: str | None = None

    def __post_init__(self) -> None:
        if type(self.kind) is not str or self.kind not in PROVENANCE_KINDS:
            raise ValidationError(f"kind: valor no permitido: {self.kind!r}")
        _require_text(self.source, "source")
        if self.license_ref is not None:
            _require_text(self.license_ref, "license_ref")

    def to_payload(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "source": self.source,
            "license_ref": self.license_ref,
        }

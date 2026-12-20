"""Value objects Interval e IntervalCatalog.

El catalogo es inyectado; el conjunto definitivo depende de DP-01.
"""

from __future__ import annotations

from dataclasses import dataclass

from ami_next.domain.errors import ValidationError


def _require_plain_str(value: object, label: str) -> str:
    if type(value) is not str:
        raise ValidationError(f"{label}: se exige str de tipo exacto")
    if not value:
        raise ValidationError(f"{label}: no puede estar vacio")
    if any(ch.isspace() for ch in value):
        raise ValidationError(f"{label}: no admite espacios")
    return value


@dataclass(frozen=True, slots=True)
class IntervalCatalog:
    """Catalogo de intervalos inyectado; conserva el orden recibido."""

    values: tuple[str, ...]

    def __post_init__(self) -> None:
        if type(self.values) is not tuple:
            raise ValidationError("catalogo: se exige tuple de tipo exacto")
        if not self.values:
            raise ValidationError("catalogo: no puede estar vacio")
        for item in self.values:
            _require_plain_str(item, "catalogo")
        for index, item in enumerate(self.values):
            if self.values.index(item) != index:
                raise ValidationError(f"catalogo: valor duplicado {item!r}")

    def contains(self, value: str) -> bool:
        return value in self.values


@dataclass(frozen=True, slots=True)
class Interval:
    """Intervalo temporal. El constructor valida forma; parse valida pertenencia."""

    value: str

    def __post_init__(self) -> None:
        _require_plain_str(self.value, "interval")

    @classmethod
    def parse(cls, value: str, catalog: IntervalCatalog) -> Interval:
        _require_plain_str(value, "interval")
        if not catalog.contains(value):
            raise ValidationError(
                f"interval: valor fuera del catalogo: {value!r}"
            )
        return cls(value)

    def to_payload(self) -> str:
        return self.value

    def __str__(self) -> str:
        return self.value

"""Value object Symbol.

Reglas minimas [PROPUESTA]; el universo de activos depende de DP-04 y no se
define aqui.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ami_next.domain.errors import ValidationError

_MAX_LENGTH = 32
_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._-]*$")


@dataclass(frozen=True, slots=True)
class Symbol:
    """Simbolo de mercado con validacion minima y generica (sujeta a DP-04)."""

    value: str

    def __post_init__(self) -> None:
        if type(self.value) is not str:
            raise ValidationError("symbol: se exige str de tipo exacto")
        if not self.value:
            raise ValidationError("symbol: no puede estar vacio")
        if any(ch.isspace() for ch in self.value):
            raise ValidationError("symbol: no admite espacios")
        if len(self.value) > _MAX_LENGTH:
            raise ValidationError("symbol: longitud maxima 32")
        if _PATTERN.fullmatch(self.value) is None:
            raise ValidationError(
                f"symbol: solo A-Z, 0-9 y . _ -; recibido {self.value!r}"
            )

    def to_payload(self) -> str:
        return self.value

    def __str__(self) -> str:
        return self.value

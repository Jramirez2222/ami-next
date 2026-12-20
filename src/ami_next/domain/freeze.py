"""Congelacion recursiva de estructuras de dominio (R-033)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any, Mapping

from ami_next.domain.errors import ImmutabilityError


def deep_freeze(value: Any) -> Any:
    """Congela recursivamente: Mapping a MappingProxyType, list/tuple a tuple."""
    if isinstance(value, Mapping):
        # Copia propia: envolver el dict original dejaria un alias mutable.
        return MappingProxyType(
            {str(key): deep_freeze(item) for key, item in value.items()}
        )
    if isinstance(value, (list, tuple)):
        return tuple(deep_freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        raise ImmutabilityError(
            "set/frozenset prohibido en dominio: orden no determinista (G-13)"
        )
    return value

"""Congelacion recursiva de estructuras de dominio (R-033)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any, Mapping

from ami_next.domain.errors import ImmutabilityError
from ami_next.domain.limits import MAX_DEPTH


def deep_freeze(value: Any, *, _depth: int = 0) -> Any:
    """Congela recursivamente: Mapping a MappingProxyType, list/tuple a tuple."""
    if _depth > MAX_DEPTH:
        raise ImmutabilityError(f"profundidad maxima excedida: {MAX_DEPTH}")
    if isinstance(value, Mapping):
        for key in value:
            if type(key) is not str:
                raise ImmutabilityError(
                    f"clave no-string en mapping: {type(key).__name__}"
                )
        # Copia propia: envolver el dict original dejaria un alias mutable.
        return MappingProxyType(
            {key: deep_freeze(item, _depth=_depth + 1) for key, item in value.items()}
        )
    if isinstance(value, (list, tuple)):
        return tuple(deep_freeze(item, _depth=_depth + 1) for item in value)
    if isinstance(value, (set, frozenset)):
        raise ImmutabilityError(
            "set/frozenset prohibido en dominio: orden no determinista (G-13)"
        )
    return value


def is_json_native(value: Any) -> bool:
    """True solo para tipos JSON nativos congelados (exactos).

    Motivo: sin etiquetas de tipo, Decimal("1") y "1" producirian la misma
    serializacion canonica; los campos tipados del snapshot son inequivocos,
    pero metadata es libre, por eso se restringe. El formato definitivo queda
    para R-021.
    """
    if value is None:
        return True
    if type(value) is bool:
        return True
    if type(value) is int:
        return True
    if type(value) is str:
        return True
    if type(value) is tuple:
        return all(is_json_native(item) for item in value)
    if type(value) is MappingProxyType:
        return all(
            type(key) is str and is_json_native(item)
            for key, item in value.items()
        )
    return False


def is_frozen(value: Any) -> bool:
    """Indica si una estructura esta congelada en profundidad (R-033)."""
    if type(value) is MappingProxyType:
        return all(
            type(key) is str and is_frozen(item)
            for key, item in value.items()
        )
    if isinstance(value, Mapping):
        return False
    if isinstance(value, tuple):
        return type(value) is tuple and all(is_frozen(item) for item in value)
    if isinstance(value, (list, set, frozenset, bytearray)):
        return False
    return True

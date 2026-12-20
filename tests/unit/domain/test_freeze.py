"""Pruebas de congelacion recursiva (R-033, G-12..G-15)."""

from __future__ import annotations

from types import MappingProxyType

import pytest

from ami_next.domain.errors import ImmutabilityError
from ami_next.domain.freeze import deep_freeze


def test_rechaza_set() -> None:
    with pytest.raises(ImmutabilityError):
        deep_freeze({1, 2, 3})


def test_rechaza_frozenset() -> None:
    with pytest.raises(ImmutabilityError):
        deep_freeze(frozenset({1, 2, 3}))


def test_lista_se_convierte_en_tuple() -> None:
    frozen = deep_freeze([1, 2, 3])
    assert isinstance(frozen, tuple)
    assert frozen == (1, 2, 3)


def test_dict_se_convierte_en_mapping_proxy() -> None:
    frozen = deep_freeze({"a": 1})
    assert isinstance(frozen, MappingProxyType)
    assert dict(frozen) == {"a": 1}


def test_mutar_el_dict_original_no_altera_el_resultado() -> None:
    original = {"a": [1, 2]}
    frozen = deep_freeze(original)

    original["a"].append(3)
    original["b"] = 4

    assert frozen["a"] == (1, 2)
    assert "b" not in frozen


def test_mutar_la_lista_original_no_altera_el_resultado() -> None:
    original = [{"a": 1}]
    frozen = deep_freeze(original)

    original.append({"b": 2})
    original[0]["a"] = 99

    assert len(frozen) == 1
    assert frozen[0]["a"] == 1


def test_mapping_proxy_no_admite_asignacion() -> None:
    frozen = deep_freeze({"a": 1})

    with pytest.raises(TypeError):
        frozen["a"] = 2  # type: ignore[index]
    with pytest.raises(TypeError):
        frozen["b"] = 2  # type: ignore[index]


def test_tuple_no_admite_asignacion() -> None:
    frozen = deep_freeze([1, 2, 3])

    with pytest.raises(TypeError):
        frozen[0] = 9  # type: ignore[index]


def test_anidados_se_congelan_recursivamente() -> None:
    frozen = deep_freeze({"a": [{"b": [1, 2]}], "c": ({"d": 3},)})

    assert isinstance(frozen, MappingProxyType)
    assert isinstance(frozen["a"], tuple)
    assert isinstance(frozen["a"][0], MappingProxyType)
    assert isinstance(frozen["a"][0]["b"], tuple)
    assert isinstance(frozen["c"], tuple)
    assert isinstance(frozen["c"][0], MappingProxyType)


def test_escalares_sin_cambios() -> None:
    assert deep_freeze(1) == 1
    assert deep_freeze("texto") == "texto"
    assert deep_freeze(None) is None
    assert deep_freeze(True) is True

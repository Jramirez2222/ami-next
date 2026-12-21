"""Pruebas de congelacion recursiva (R-033, G-12..G-15)."""

from __future__ import annotations

from enum import Enum
from types import MappingProxyType
from typing import Any

import pytest

from ami_next.domain.errors import ImmutabilityError
from ami_next.domain.freeze import deep_freeze, is_frozen


class Etiqueta(Enum):
    A = "a"


class EtiquetaStr(str, Enum):
    A = "a"


def test_rechaza_set() -> None:
    with pytest.raises(ImmutabilityError, match="set/frozenset prohibido"):
        deep_freeze({1, 2, 3})


def test_rechaza_frozenset() -> None:
    with pytest.raises(ImmutabilityError, match="set/frozenset prohibido"):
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


def test_rechaza_clave_int() -> None:
    with pytest.raises(ImmutabilityError, match="int"):
        deep_freeze({1: "a"})


def test_rechaza_colision_entre_int_y_str() -> None:
    with pytest.raises(ImmutabilityError, match="clave no-string"):
        deep_freeze({1: "a", "1": "b"})


def test_rechaza_clave_enum() -> None:
    with pytest.raises(ImmutabilityError, match="clave no-string"):
        deep_freeze({Etiqueta.A: "a"})


def test_rechaza_clave_enum_que_hereda_de_str() -> None:
    with pytest.raises(ImmutabilityError, match="clave no-string"):
        deep_freeze({EtiquetaStr.A: "a"})


def test_claves_str_normales_siguen_funcionando_incluso_anidadas() -> None:
    frozen = deep_freeze({"a": {"b": [{"c": 1}]}})

    assert isinstance(frozen["a"], MappingProxyType)
    assert frozen["a"]["b"][0]["c"] == 1


# --- is_frozen ---

def test_is_frozen_proxy_de_escalares() -> None:
    assert is_frozen(MappingProxyType({"a": 1, "b": "x", "c": None})) is True


def test_is_frozen_proxy_con_tuple_anidada() -> None:
    assert is_frozen(MappingProxyType({"a": (1, (2, 3))})) is True


def test_is_frozen_dict_plano_es_false() -> None:
    assert is_frozen({"a": 1}) is False


def test_is_frozen_proxy_con_lista_es_false() -> None:
    assert is_frozen(MappingProxyType({"a": [1]})) is False


def test_is_frozen_proxy_con_dict_es_false() -> None:
    assert is_frozen(MappingProxyType({"a": {"b": 1}})) is False


def test_is_frozen_tuple_con_lista_es_false() -> None:
    assert is_frozen((1, [2])) is False


def test_is_frozen_set_es_false() -> None:
    assert is_frozen({1, 2}) is False
    assert is_frozen(frozenset({1, 2})) is False


def test_is_frozen_lista_y_bytearray_son_false() -> None:
    assert is_frozen([1, 2]) is False
    assert is_frozen(bytearray(b"ab")) is False


def test_is_frozen_escalares_son_true() -> None:
    assert is_frozen(1) is True
    assert is_frozen("texto") is True
    assert is_frozen(None) is True
    assert is_frozen(True) is True


def test_is_frozen_proxy_con_clave_no_str_es_false() -> None:
    assert is_frozen(MappingProxyType({1: "a"})) is False


def _nested_list(depth: int) -> list[Any]:
    value: Any = "ok"
    for _ in range(depth):
        value = [value]
    return value


def _nested_dict(depth: int) -> dict[str, Any]:
    value: Any = "ok"
    for _ in range(depth):
        value = {"k": value}
    return value


def test_profundidad_10_aceptada_y_33_rechazada() -> None:
    congelado = deep_freeze(_nested_list(10))
    assert is_frozen(congelado) is True
    with pytest.raises(ImmutabilityError, match="profundidad maxima"):
        deep_freeze(_nested_list(33))


def test_ciclo_lista_no_causa_recursion_error() -> None:
    valor: list[Any] = []
    valor.append(valor)
    with pytest.raises(ImmutabilityError, match="profundidad maxima"):
        deep_freeze(valor)


def test_ciclo_dict_no_causa_recursion_error() -> None:
    valor: dict[str, Any] = {}
    valor["self"] = valor
    with pytest.raises(ImmutabilityError, match="profundidad maxima"):
        deep_freeze(valor)

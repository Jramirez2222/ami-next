"""Pruebas del value object Symbol (validacion minima, sujeta a DP-04)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from ami_next.domain.errors import ValidationError
from ami_next.domain.values.symbol import Symbol


class _SubclaseDeStr(str):
    pass


@pytest.mark.parametrize("valor", ["BTCUSDT", "EURUSD", "BRK.B"])
def test_acepta_simbolos_validos(valor: str) -> None:
    assert Symbol(valor).value == valor


def test_acepta_longitud_maxima_de_32() -> None:
    assert Symbol("A" * 32).value == "A" * 32


def test_rechaza_vacio() -> None:
    with pytest.raises(ValidationError):
        Symbol("")


def test_rechaza_minusculas() -> None:
    with pytest.raises(ValidationError):
        Symbol("btcusdt")


def test_rechaza_espacios() -> None:
    with pytest.raises(ValidationError):
        Symbol("BTC USDT")


def test_rechaza_caracteres_de_control() -> None:
    with pytest.raises(ValidationError):
        Symbol("BTC\nUSDT")


def test_rechaza_mas_de_32_caracteres() -> None:
    with pytest.raises(ValidationError):
        Symbol("A" * 33)


def test_rechaza_caracteres_no_permitidos() -> None:
    with pytest.raises(ValidationError):
        Symbol("BTC/USDT")


@pytest.mark.parametrize("valor", [123, None])
def test_rechaza_tipos_no_str(valor: object) -> None:
    with pytest.raises(ValidationError):
        Symbol(valor)  # type: ignore[arg-type]


def test_rechaza_subclase_de_str() -> None:
    with pytest.raises(ValidationError):
        Symbol(_SubclaseDeStr("BTCUSDT"))


def test_es_inmutable() -> None:
    simbolo = Symbol("BTCUSDT")

    with pytest.raises(FrozenInstanceError):
        simbolo.value = "EURUSD"  # type: ignore[misc]


def test_igualdad_y_hash_por_value() -> None:
    primero = Symbol("BRK.B")
    segundo = Symbol("BRK.B")
    tercero = Symbol("BRK.A")

    assert primero == segundo
    assert hash(primero) == hash(segundo)
    assert primero != tercero


def test_to_payload_devuelve_el_str() -> None:
    simbolo = Symbol("EURUSD")

    assert simbolo.to_payload() == "EURUSD"
    assert type(simbolo.to_payload()) is str
    assert str(simbolo) == "EURUSD"

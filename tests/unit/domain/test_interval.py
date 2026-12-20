"""Pruebas de Interval e IntervalCatalog (catalogo inyectado, DP-01 pendiente)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from ami_next.domain.errors import ValidationError
from ami_next.domain.values.interval import Interval, IntervalCatalog

# Catalogo de prueba: vive solo en tests (DP-01 pendiente).
CATALOGO_PRUEBA = IntervalCatalog(("1m", "1h", "1d"))


class _SubclaseDeStr(str):
    pass


# --- IntervalCatalog ---

def test_catalogo_acepta_tuple_valido() -> None:
    assert CATALOGO_PRUEBA.values == ("1m", "1h", "1d")


def test_catalogo_rechaza_vacio() -> None:
    with pytest.raises(ValidationError):
        IntervalCatalog(())


def test_catalogo_rechaza_duplicados() -> None:
    with pytest.raises(ValidationError):
        IntervalCatalog(("1h", "1d", "1h"))


@pytest.mark.parametrize("elemento", [1, None, _SubclaseDeStr("1h"), "", "1 h"])
def test_catalogo_rechaza_elementos_invalidos(elemento: object) -> None:
    with pytest.raises(ValidationError):
        IntervalCatalog((elemento,))  # type: ignore[arg-type]


def test_catalogo_rechaza_lista_en_vez_de_tuple() -> None:
    with pytest.raises(ValidationError):
        IntervalCatalog(["1m", "1h"])  # type: ignore[arg-type]


def test_catalogo_conserva_el_orden_recibido() -> None:
    catalogo = IntervalCatalog(("4h", "1d", "1m"))

    assert catalogo.values == ("4h", "1d", "1m")


def test_contains() -> None:
    assert CATALOGO_PRUEBA.contains("1h") is True
    assert CATALOGO_PRUEBA.contains("4h") is False


def test_catalogo_es_inmutable() -> None:
    with pytest.raises(FrozenInstanceError):
        CATALOGO_PRUEBA.values = ()  # type: ignore[misc]


# --- Interval ---

def test_parse_acepta_valor_del_catalogo() -> None:
    intervalo = Interval.parse("1h", CATALOGO_PRUEBA)

    assert intervalo.value == "1h"
    assert isinstance(intervalo, Interval)


def test_parse_rechaza_valor_fuera_del_catalogo() -> None:
    with pytest.raises(ValidationError):
        Interval.parse("4h", CATALOGO_PRUEBA)


@pytest.mark.parametrize("valor", [1, None, "1 h", "", _SubclaseDeStr("1h")])
def test_parse_rechaza_valores_invalidos(valor: object) -> None:
    with pytest.raises(ValidationError):
        Interval.parse(valor, CATALOGO_PRUEBA)  # type: ignore[arg-type]


def test_constructor_directo_valida_solo_forma() -> None:
    # "4h" no esta en CATALOGO_PRUEBA: el constructor directo no exige pertenencia.
    assert Interval("4h").value == "4h"

    for invalido in ("", "1 h", 1, None, _SubclaseDeStr("1h")):
        with pytest.raises(ValidationError):
            Interval(invalido)  # type: ignore[arg-type]


def test_interval_es_inmutable() -> None:
    intervalo = Interval("1h")

    with pytest.raises(FrozenInstanceError):
        intervalo.value = "1d"  # type: ignore[misc]


def test_to_payload_devuelve_el_str() -> None:
    intervalo = Interval.parse("1d", CATALOGO_PRUEBA)

    assert intervalo.to_payload() == "1d"
    assert type(intervalo.to_payload()) is str
    assert str(intervalo) == "1d"

"""Pruebas de C-05 Provenance (tipo estructural minimo)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.provenance import PROVENANCE_KINDS, Provenance


class _SubclaseStr(str):
    pass


def test_catalogo_es_tuple() -> None:
    assert type(PROVENANCE_KINDS) is tuple
    assert PROVENANCE_KINDS == ("observed", "derived", "simulated", "unknown")


@pytest.mark.parametrize("kind", PROVENANCE_KINDS)
def test_crea_uno_valido_por_cada_kind(kind: str) -> None:
    procedencia = Provenance(kind=kind, source="proveedor_prueba")

    assert procedencia.kind == kind
    assert procedencia.source == "proveedor_prueba"
    assert procedencia.license_ref is None


def test_acepta_license_ref() -> None:
    assert Provenance("observed", "proveedor", "licencia-1").license_ref == "licencia-1"


@pytest.mark.parametrize("kind", ["raw", "", "OBSERVED", "observed "])
def test_rechaza_kind_fuera_de_catalogo(kind: str) -> None:
    with pytest.raises(ValidationError, match="kind"):
        Provenance(kind=kind, source="proveedor")


@pytest.mark.parametrize("kind", [1, None, True, _SubclaseStr("observed")])
def test_rechaza_kind_no_str(kind: Any) -> None:
    with pytest.raises(ValidationError, match="kind"):
        Provenance(kind=kind, source="proveedor")


@pytest.mark.parametrize("source", ["", " proveedor", "proveedor ", "   "])
def test_rechaza_source_invalido(source: str) -> None:
    with pytest.raises(ValidationError, match="source"):
        Provenance(kind="observed", source=source)


@pytest.mark.parametrize("source", [1, None, _SubclaseStr("proveedor")])
def test_rechaza_source_no_str(source: Any) -> None:
    with pytest.raises(ValidationError, match="source"):
        Provenance(kind="observed", source=source)


@pytest.mark.parametrize("license_ref", ["", " licencia", "licencia ", "   "])
def test_rechaza_license_ref_invalido(license_ref: str) -> None:
    with pytest.raises(ValidationError, match="license_ref"):
        Provenance(kind="observed", source="proveedor", license_ref=license_ref)


@pytest.mark.parametrize("license_ref", [1, 0, _SubclaseStr("licencia")])
def test_rechaza_license_ref_no_str(license_ref: Any) -> None:
    with pytest.raises(ValidationError, match="license_ref"):
        Provenance(kind="observed", source="proveedor", license_ref=license_ref)


def test_license_ref_none_es_valido() -> None:
    assert Provenance("unknown", "desconocido", None).license_ref is None


def test_es_inmutable() -> None:
    procedencia = Provenance("observed", "proveedor")

    with pytest.raises(FrozenInstanceError):
        procedencia.source = "otro"  # type: ignore[misc]


def test_to_payload() -> None:
    procedencia = Provenance("derived", "motor", "licencia-2")
    payload = procedencia.to_payload()

    assert payload == {
        "kind": "derived",
        "source": "motor",
        "license_ref": "licencia-2",
    }


def test_payload_pasa_por_hash_canonico_y_es_estable() -> None:
    procedencia = Provenance("simulated", "fixture")

    primero = content_hash(procedencia.to_payload())
    segundo = content_hash(procedencia.to_payload())

    assert primero.startswith("sha256:")
    assert primero == segundo

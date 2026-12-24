"""Pruebas de C-05 Provenance (alineado al contrato)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.provenance import PROVENANCE_SOURCE_TYPES, Provenance


class _SubclaseStr(str):
    pass


def _utc(hora: int = 0, minuto: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, tzinfo=timezone.utc)


def _prov(**overrides: Any) -> Provenance:
    datos: dict[str, Any] = {
        "source_type": "observed",
        "provider": "proveedor_prueba",
        "license": "licencia_prueba",
        "fetched_at_utc": _utc(0, 5),
        "is_simulated": False,
    }
    datos.update(overrides)
    return Provenance(**datos)


def test_catalogo_es_tuple() -> None:
    assert type(PROVENANCE_SOURCE_TYPES) is tuple
    assert PROVENANCE_SOURCE_TYPES == (
        "observed",
        "simulated",
        "derived",
        "hypothesis",
        "imported",
    )


@pytest.mark.parametrize("source_type", PROVENANCE_SOURCE_TYPES)
def test_crea_uno_valido_por_cada_source_type(source_type: str) -> None:
    procedencia = _prov(
        source_type=source_type,
        is_simulated=(source_type == "simulated"),
    )

    assert procedencia.source_type == source_type
    assert procedencia.provider == "proveedor_prueba"
    assert procedencia.license == "licencia_prueba"
    assert procedencia.fetched_at_utc == _utc(0, 5)
    assert procedencia.is_simulated is (source_type == "simulated")


@pytest.mark.parametrize("source_type", ["raw", "", "OBSERVED", "observed "])
def test_rechaza_source_type_fuera_de_catalogo(source_type: str) -> None:
    with pytest.raises(ValidationError, match="source_type"):
        _prov(source_type=source_type)


@pytest.mark.parametrize("source_type", [1, None, True, _SubclaseStr("observed")])
def test_rechaza_source_type_no_str(source_type: Any) -> None:
    with pytest.raises(ValidationError, match="source_type"):
        _prov(source_type=source_type)


@pytest.mark.parametrize("provider", ["", " proveedor", "proveedor ", "   "])
def test_rechaza_provider_invalido(provider: str) -> None:
    with pytest.raises(ValidationError, match="provider"):
        _prov(provider=provider)


@pytest.mark.parametrize("provider", [1, None, _SubclaseStr("proveedor")])
def test_rechaza_provider_no_str(provider: Any) -> None:
    with pytest.raises(ValidationError, match="provider"):
        _prov(provider=provider)


@pytest.mark.parametrize("license_value", ["", " licencia", "licencia ", "   "])
def test_rechaza_license_invalida(license_value: str) -> None:
    with pytest.raises(ValidationError, match="license"):
        _prov(license=license_value)


@pytest.mark.parametrize("license_value", [1, None, _SubclaseStr("licencia")])
def test_rechaza_license_no_str(license_value: Any) -> None:
    with pytest.raises(ValidationError, match="license"):
        _prov(license=license_value)


def test_rechaza_fetched_at_naive() -> None:
    with pytest.raises(ValidationError, match="fetched_at_utc"):
        _prov(fetched_at_utc=datetime(2026, 1, 1, 0, 5))


def test_rechaza_fetched_at_utc_menos_5() -> None:
    tz = timezone.utc
    # UTC-5 offset
    from datetime import timedelta
    fetched = datetime(2026, 1, 1, 0, 5, tzinfo=timezone(timedelta(hours=-5)))
    with pytest.raises(ValidationError, match="fetched_at_utc"):
        _prov(fetched_at_utc=fetched)


@pytest.mark.parametrize("valor", [1, 0, "true", None])
def test_rechaza_is_simulated_no_bool(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        _prov(is_simulated=valor)


def test_rechaza_simulated_con_is_simulated_false() -> None:
    with pytest.raises(ValidationError, match="simulated"):
        _prov(source_type="simulated", is_simulated=False)


def test_rechaza_observed_con_is_simulated_true() -> None:
    with pytest.raises(ValidationError, match="simulated"):
        _prov(source_type="observed", is_simulated=True)


def test_es_inmutable() -> None:
    procedencia = _prov()

    with pytest.raises(FrozenInstanceError):
        procedencia.provider = "otro"  # type: ignore[misc]


def test_to_payload() -> None:
    procedencia = _prov(source_type="derived")
    payload = procedencia.to_payload()

    assert payload == {
        "source_type": "derived",
        "provider": "proveedor_prueba",
        "license": "licencia_prueba",
        "fetched_at_utc": _utc(0, 5),
        "is_simulated": False,
    }


def test_payload_pasa_por_hash_canonico_y_es_estable() -> None:
    procedencia = _prov(source_type="simulated", is_simulated=True)

    primero = content_hash(procedencia.to_payload())
    segundo = content_hash(procedencia.to_payload())

    assert primero.startswith("sha256:")
    assert primero == segundo

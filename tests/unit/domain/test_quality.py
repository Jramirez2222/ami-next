"""Pruebas de C-04 QualityReport (tipo estructural minimo)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.quality import QUALITY_STATUSES, QualityReport


class _SubclaseStr(str):
    pass


def test_catalogo_es_tuple() -> None:
    assert type(QUALITY_STATUSES) is tuple
    assert QUALITY_STATUSES == (
        "ok",
        "degraded",
        "stale",
        "insufficient",
        "unknown",
    )


@pytest.mark.parametrize("status", QUALITY_STATUSES)
def test_crea_uno_valido_por_cada_status(status: str) -> None:
    reporte = QualityReport(status, bars_used=10, staleness_minutes=5, is_simulated=False)

    assert reporte.quality_status == status
    assert reporte.bars_used == 10
    assert reporte.staleness_minutes == 5
    assert reporte.is_simulated is False


def test_acepta_is_simulated_true() -> None:
    reporte = QualityReport("ok", 1, 0, True)

    assert reporte.is_simulated is True


@pytest.mark.parametrize("status", ["bad", "", "OK", "ok "])
def test_rechaza_status_fuera_de_catalogo(status: str) -> None:
    with pytest.raises(ValidationError, match="quality_status"):
        QualityReport(status, 1, 0, False)


@pytest.mark.parametrize("status", [1, None, True, _SubclaseStr("ok")])
def test_rechaza_status_no_str(status: Any) -> None:
    with pytest.raises(ValidationError, match="quality_status"):
        QualityReport(status, 1, 0, False)


@pytest.mark.parametrize("campo", ["bars_used", "staleness_minutes"])
@pytest.mark.parametrize("valor", [-1, 1.0, 1.5, True, False, "1"])
def test_rechaza_contadores_invalidos(campo: str, valor: Any) -> None:
    datos: dict[str, Any] = {
        "bars_used": 1,
        "staleness_minutes": 0,
        "is_simulated": False,
    }
    datos[campo] = valor

    with pytest.raises(ValidationError, match=campo):
        QualityReport("ok", **datos)


def test_acepta_contadores_en_cero() -> None:
    reporte = QualityReport("insufficient", 0, 0, False)

    assert reporte.bars_used == 0
    assert reporte.staleness_minutes == 0


@pytest.mark.parametrize("valor", [1, 0, "true", None])
def test_rechaza_is_simulated_no_bool(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        QualityReport("ok", 1, 0, valor)


def test_es_inmutable() -> None:
    reporte = QualityReport("ok", 1, 0, False)

    with pytest.raises(FrozenInstanceError):
        reporte.bars_used = 2  # type: ignore[misc]


def test_to_payload() -> None:
    reporte = QualityReport("degraded", 7, 3, True)

    assert reporte.to_payload() == {
        "quality_status": "degraded",
        "bars_used": 7,
        "staleness_minutes": 3,
        "is_simulated": True,
    }


def test_payload_pasa_por_hash_canonico_y_es_estable() -> None:
    reporte = QualityReport("stale", 4, 60, False)

    primero = content_hash(reporte.to_payload())
    segundo = content_hash(reporte.to_payload())

    assert primero.startswith("sha256:")
    assert primero == segundo

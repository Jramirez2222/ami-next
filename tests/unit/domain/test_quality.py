"""Pruebas de C-04 QualityReport (alineado al contrato)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timezone
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QUALITY_STATUSES, QualityReport


class _SubclaseStr(str):
    pass


def _prov(is_simulated: bool = False) -> Provenance:
    return Provenance(
        source_type="simulated" if is_simulated else "observed",
        provider="proveedor_prueba",
        license="licencia_prueba",
        fetched_at_utc=datetime(2026, 1, 1, 0, 5, tzinfo=timezone.utc),
        is_simulated=is_simulated,
    )


def _qr(**overrides: Any) -> QualityReport:
    datos: dict[str, Any] = {
        "quality_status": "ok",
        "staleness_minutes": 5,
        "bars_used": 10,
        "provenance": _prov(False),
        "is_simulated": False,
        "gaps_detected": None,
        "duplicates_removed": None,
        "limitations": (),
    }
    datos.update(overrides)
    return QualityReport(**datos)


def test_catalogo_es_tuple() -> None:
    assert type(QUALITY_STATUSES) is tuple
    assert QUALITY_STATUSES == (
        "ok",
        "delayed",
        "stale",
        "insufficient",
        "error",
        "unknown",
        "anomaly",
    )


@pytest.mark.parametrize("status", QUALITY_STATUSES)
def test_crea_uno_valido_por_cada_status(status: str) -> None:
    reporte = _qr(quality_status=status)

    assert reporte.quality_status == status
    assert reporte.bars_used == 10
    assert reporte.staleness_minutes == 5
    assert reporte.is_simulated is False


def test_rechaza_degraded() -> None:
    with pytest.raises(ValidationError, match="quality_status"):
        _qr(quality_status="degraded")


def test_acepta_is_simulated_true() -> None:
    reporte = _qr(is_simulated=True, provenance=_prov(is_simulated=True))

    assert reporte.is_simulated is True


@pytest.mark.parametrize("status", ["bad", "", "OK", "ok "])
def test_rechaza_status_fuera_de_catalogo(status: str) -> None:
    with pytest.raises(ValidationError, match="quality_status"):
        _qr(quality_status=status)


@pytest.mark.parametrize("status", [1, None, True, _SubclaseStr("ok")])
def test_rechaza_status_no_str(status: Any) -> None:
    with pytest.raises(ValidationError, match="quality_status"):
        _qr(quality_status=status)


@pytest.mark.parametrize("campo", ["bars_used", "staleness_minutes"])
@pytest.mark.parametrize("valor", [-1, 1.0, 1.5, True, False, "1"])
def test_rechaza_contadores_invalidos(campo: str, valor: Any) -> None:
    with pytest.raises(ValidationError, match=campo):
        _qr(**{campo: valor})


def test_acepta_contadores_en_cero() -> None:
    reporte = _qr(bars_used=0, staleness_minutes=0)

    assert reporte.bars_used == 0
    assert reporte.staleness_minutes == 0


def test_rechaza_provenance_de_otro_tipo() -> None:
    with pytest.raises(ValidationError, match="provenance"):
        _qr(provenance={"source_type": "observed"})  # type: ignore[arg-type]


@pytest.mark.parametrize("valor", [1, 0, "true", None])
def test_rechaza_is_simulated_no_bool(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        _qr(is_simulated=valor)


@pytest.mark.parametrize("campo", ["gaps_detected", "duplicates_removed"])
@pytest.mark.parametrize("valor", [-1, 1.5, True])
def test_rechaza_conteos_opcionales_invalidos(campo: str, valor: Any) -> None:
    with pytest.raises(ValidationError, match=campo):
        _qr(**{campo: valor})


@pytest.mark.parametrize("campo", ["gaps_detected", "duplicates_removed"])
def test_acepta_conteos_opcionales_none_y_cero(campo: str) -> None:
    assert getattr(_qr(**{campo: None}), campo) is None
    assert getattr(_qr(**{campo: 0}), campo) == 0


def test_rechaza_limitations_como_lista() -> None:
    with pytest.raises(ValidationError, match="limitations"):
        _qr(limitations=["x"])  # type: ignore[arg-type]


@pytest.mark.parametrize("valor", [("",), ("ok", ""), (1,), (None,)])
def test_rechaza_limitations_elementos_invalidos(valor: tuple[Any, ...]) -> None:
    with pytest.raises(ValidationError, match="limitations"):
        _qr(limitations=valor)


def test_campos_opcionales_por_defecto() -> None:
    reporte = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=1,
        provenance=_prov(),
        is_simulated=False,
    )
    assert reporte.gaps_detected is None
    assert reporte.duplicates_removed is None
    assert reporte.limitations == ()


def test_es_inmutable() -> None:
    reporte = _qr()

    with pytest.raises(FrozenInstanceError):
        reporte.bars_used = 2  # type: ignore[misc]


def test_to_payload() -> None:
    reporte = _qr(
        quality_status="stale",
        staleness_minutes=3,
        bars_used=7,
        gaps_detected=1,
        duplicates_removed=0,
        limitations=("gap",),
    )

    assert reporte.to_payload() == {
        "quality_status": "stale",
        "staleness_minutes": 3,
        "bars_used": 7,
        "provenance": _prov(False).to_payload(),
        "is_simulated": False,
        "gaps_detected": 1,
        "duplicates_removed": 0,
        "limitations": ["gap"],
    }


def test_payload_pasa_por_hash_canonico_y_es_estable() -> None:
    reporte = _qr(quality_status="stale", staleness_minutes=60, bars_used=4)

    primero = content_hash(reporte.to_payload())
    segundo = content_hash(reporte.to_payload())

    assert primero.startswith("sha256:")
    assert primero == segundo

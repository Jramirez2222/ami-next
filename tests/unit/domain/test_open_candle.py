"""Pruebas de OpenCandle (C-03)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle


def _t(hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, tzinfo=timezone.utc)


def _open_candle(**overrides: Any) -> OpenCandle:
    datos: dict[str, Any] = {
        "open_time_utc": _t(0),
        "close_time_utc": _t(1),
        "observed_at_utc": _t(0, 30),
        "open": Decimal("100"),
        "high": Decimal("105"),
        "low": Decimal("99"),
        "close": Decimal("103.5"),
        "volume": Decimal("10"),
        "currency": "USD",
        "provider": "proveedor_prueba",
        "is_simulated": False,
        "is_preview": True,
    }
    datos.update(overrides)
    return OpenCandle(**datos)


def test_open_candle_valida_se_crea() -> None:
    vela = _open_candle()

    assert vela.open_time_utc == _t(0)
    assert vela.close_time_utc == _t(1)
    assert vela.observed_at_utc == _t(0, 30)
    assert vela.close == Decimal("103.5")
    assert vela.is_preview is True
    assert vela.is_simulated is False


def test_rechaza_observed_at_igual_a_close_time() -> None:
    with pytest.raises(ValidationError, match="observed_at_utc"):
        _open_candle(observed_at_utc=_t(1))


def test_rechaza_observed_at_mayor_a_close_time() -> None:
    with pytest.raises(ValidationError, match="observed_at_utc"):
        _open_candle(observed_at_utc=_t(1, 1))


def test_rechaza_observed_at_menor_a_open_time() -> None:
    with pytest.raises(ValidationError, match="observed_at_utc"):
        _open_candle(observed_at_utc=datetime(2025, 12, 31, 23, 59, tzinfo=timezone.utc))


@pytest.mark.parametrize(
    "campo", ["open_time_utc", "close_time_utc", "observed_at_utc"]
)
def test_rechaza_datetime_sin_zona(campo: str) -> None:
    with pytest.raises(ValidationError, match=campo):
        _open_candle(**{campo: datetime(2026, 1, 1, 0, 30)})


def test_rechaza_datetime_en_utc_menos_5() -> None:
    with pytest.raises(ValidationError, match="observed_at_utc"):
        _open_candle(
            observed_at_utc=datetime(2026, 1, 1, 0, 30, tzinfo=timezone(timedelta(hours=-5)))
        )


@pytest.mark.parametrize("campo", ["open", "high", "low", "close", "volume"])
def test_rechaza_float_en_cualquier_numerico(campo: str) -> None:
    with pytest.raises(ValidationError, match=campo):
        _open_candle(**{campo: 100.0})


def test_rechaza_high_menor_que_low() -> None:
    with pytest.raises(ValidationError, match="high"):
        _open_candle(
            open=Decimal("99.5"),
            close=Decimal("99.5"),
            high=Decimal("98"),
            low=Decimal("99"),
        )


def test_rechaza_is_preview_false() -> None:
    with pytest.raises(ValidationError, match="is_preview"):
        _open_candle(is_preview=False)


@pytest.mark.parametrize("valor", [1, 0, "true", None])
def test_rechaza_is_preview_no_bool(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_preview"):
        _open_candle(is_preview=valor)


@pytest.mark.parametrize("valor", [1, 0, "true", None])
def test_rechaza_is_simulated_no_bool(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        _open_candle(is_simulated=valor)


def test_es_inmutable() -> None:
    vela = _open_candle()
    with pytest.raises(FrozenInstanceError):
        vela.close = Decimal("999")  # type: ignore[misc]


def test_to_payload_pasa_por_hash_canonico_y_es_estable() -> None:
    vela = _open_candle()
    primero = content_hash(vela.to_payload())
    segundo = content_hash(vela.to_payload())

    assert primero.startswith("sha256:")
    assert primero == segundo
    assert set(vela.to_payload()) == {
        "open_time_utc",
        "close_time_utc",
        "observed_at_utc",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "currency",
        "provider",
        "is_simulated",
        "is_preview",
    }
    assert len(vela.to_payload()) == 12


def test_no_es_instancia_de_candle_y_viceversa() -> None:
    vela_abierta = _open_candle()
    vela_cerrada = Candle(
        open_time_utc=_t(0),
        close_time_utc=_t(1),
        available_at_utc=_t(1),
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("99"),
        close=Decimal("103.5"),
        volume=Decimal("10"),
        currency="USD",
        provider="proveedor_prueba",
        is_simulated=False,
    )

    assert not isinstance(vela_abierta, Candle)
    assert not isinstance(vela_cerrada, OpenCandle)


def test_open_candle_acepta_currency_usdt() -> None:
    vela = _open_candle(currency="USDT")

    assert vela.currency == "USDT"

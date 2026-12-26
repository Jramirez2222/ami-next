"""Pruebas de C-01 Candle (tipo estructural minimo)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest

from ami_next.domain.canonical import content_hash
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle


def _t(hora: int, minuto: int = 0) -> datetime:
    return datetime(2026, 1, 1, hora, minuto, tzinfo=timezone.utc)


def _vela(**overrides: Any) -> Candle:
    datos: dict[str, Any] = {
        "open_time_utc": _t(0),
        "close_time_utc": _t(1),
        "available_at_utc": _t(1),
        "open": Decimal("100"),
        "high": Decimal("105"),
        "low": Decimal("99"),
        "close": Decimal("103.5"),
        "volume": Decimal("10"),
        "currency": "USD",
        "provider": "proveedor_prueba",
    }
    datos.update(overrides)
    return Candle(**datos)


class _SubclaseDecimal(Decimal):
    pass


class _SubclaseStr(str):
    pass


CAMPOS_PAYLOAD = {
    "open_time_utc",
    "close_time_utc",
    "available_at_utc",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "currency",
    "provider",
    "is_simulated",
}


def test_vela_valida_se_crea() -> None:
    vela = _vela()

    assert vela.open == Decimal("100")
    assert vela.high == Decimal("105")
    assert vela.low == Decimal("99")
    assert vela.close == Decimal("103.5")
    assert vela.volume == Decimal("10")
    assert vela.currency == "USD"
    assert vela.is_simulated is False


def test_acepta_is_simulated_true() -> None:
    assert _vela(is_simulated=True).is_simulated is True


@pytest.mark.parametrize(
    "campo", ["open_time_utc", "close_time_utc", "available_at_utc"]
)
def test_rechaza_datetime_sin_zona(campo: str) -> None:
    with pytest.raises(ValidationError, match=campo):
        _vela(**{campo: datetime(2026, 1, 1, 0, 0)})


def test_rechaza_datetime_en_zona_distinta_de_utc() -> None:
    with pytest.raises(ValidationError, match="open_time_utc"):
        _vela(open_time_utc=datetime(2026, 1, 1, 0, 0, tzinfo=timezone(timedelta(hours=-5))))


@pytest.mark.parametrize("campo", ["open", "high", "low", "close", "volume"])
def test_rechaza_float_en_precios_y_volume(campo: str) -> None:
    with pytest.raises(ValidationError, match=campo):
        _vela(**{campo: 100.0})


def test_rechaza_subclase_de_decimal() -> None:
    with pytest.raises(ValidationError, match="open"):
        _vela(open=_SubclaseDecimal("100"))


@pytest.mark.parametrize("campo", ["open", "high", "low", "close"])
@pytest.mark.parametrize("valor", [Decimal("0"), Decimal("-1")])
def test_rechaza_precio_cero_o_negativo(campo: str, valor: Decimal) -> None:
    with pytest.raises(ValidationError, match=campo):
        _vela(**{campo: valor})


@pytest.mark.parametrize("campo", ["open", "volume"])
@pytest.mark.parametrize(
    "valor", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")]
)
def test_rechaza_decimal_no_finito(campo: str, valor: Decimal) -> None:
    with pytest.raises(ValidationError, match=campo):
        _vela(**{campo: valor})


def test_rechaza_high_menor_que_low() -> None:
    with pytest.raises(ValidationError, match="high"):
        _vela(
            open=Decimal("99.5"),
            close=Decimal("99.5"),
            high=Decimal("98"),
            low=Decimal("99"),
        )


def test_rechaza_high_incoherente_con_open_close() -> None:
    with pytest.raises(ValidationError, match="high"):
        _vela(
            open=Decimal("100"),
            close=Decimal("101"),
            high=Decimal("99"),
            low=Decimal("98"),
        )


def test_rechaza_low_incoherente_con_open_close() -> None:
    with pytest.raises(ValidationError, match="low"):
        _vela(
            open=Decimal("100"),
            close=Decimal("100.5"),
            high=Decimal("102"),
            low=Decimal("101"),
        )


def test_rechaza_available_at_anterior_a_close_time() -> None:
    with pytest.raises(ValidationError, match="anti-lookahead"):
        _vela(available_at_utc=_t(0, 30))


def test_acepta_available_at_igual_a_close_time() -> None:
    vela = _vela(available_at_utc=_t(1))

    assert vela.available_at_utc == vela.close_time_utc


@pytest.mark.parametrize(
    ("open_time", "close_time"),
    [(_t(1), _t(1)), (_t(2), _t(1))],
)
def test_rechaza_open_time_mayor_o_igual_a_close_time(
    open_time: datetime, close_time: datetime
) -> None:
    with pytest.raises(ValidationError, match="open_time_utc"):
        _vela(open_time_utc=open_time, close_time_utc=close_time)


def test_acepta_volume_cero() -> None:
    assert _vela(volume=Decimal("0")).volume == Decimal("0")


def test_rechaza_volume_negativo() -> None:
    with pytest.raises(ValidationError, match="volume"):
        _vela(volume=Decimal("-0.01"))


@pytest.mark.parametrize("valor", ["usd", "US", "ÜSD", "USD\n"])
def test_rechaza_currency_invalida(valor: str) -> None:
    with pytest.raises(ValidationError, match="currency"):
        _vela(currency=valor)


def test_rechaza_currency_no_str() -> None:
    with pytest.raises(ValidationError, match="currency"):
        _vela(currency=840)


@pytest.mark.parametrize("valor", ["", " prov", "prov ", "   "])
def test_rechaza_provider_vacio_o_con_espacios_en_extremos(valor: str) -> None:
    with pytest.raises(ValidationError, match="provider"):
        _vela(provider=valor)


@pytest.mark.parametrize("valor", [123, None, _SubclaseStr("proveedor")])
def test_rechaza_provider_no_str_exacto(valor: Any) -> None:
    with pytest.raises(ValidationError, match="provider"):
        _vela(provider=valor)


@pytest.mark.parametrize("valor", [1, 0, "true", None])
def test_rechaza_is_simulated_no_bool(valor: Any) -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        _vela(is_simulated=valor)


def test_es_inmutable() -> None:
    vela = _vela()

    with pytest.raises(FrozenInstanceError):
        vela.open = Decimal("999")  # type: ignore[misc]


def test_to_payload_devuelve_los_11_campos_tal_cual() -> None:
    vela = _vela()
    payload = vela.to_payload()

    assert set(payload) == CAMPOS_PAYLOAD
    assert len(payload) == 11
    assert payload["open_time_utc"] is vela.open_time_utc
    assert payload["close_time_utc"] is vela.close_time_utc
    assert payload["available_at_utc"] is vela.available_at_utc
    assert payload["open"] is vela.open
    assert payload["high"] is vela.high
    assert payload["low"] is vela.low
    assert payload["close"] is vela.close
    assert payload["volume"] is vela.volume
    assert payload["currency"] == "USD"
    assert payload["provider"] == "proveedor_prueba"
    assert payload["is_simulated"] is False


def test_payload_pasa_por_hash_canonico_y_es_estable() -> None:
    vela = _vela()

    primero = content_hash(vela.to_payload())
    segundo = content_hash(vela.to_payload())

    assert primero.startswith("sha256:")
    assert primero == segundo


def test_candle_acepta_currency_usdt() -> None:
    vela = _vela(currency="USDT")

    assert vela.currency == "USDT"


def test_currency_usd_y_usdt_producen_content_hash_distinto() -> None:
    vela_usd = _vela(currency="USD")
    vela_usdt = _vela(currency="USDT")

    hash_usd = content_hash(vela_usd.to_payload())
    hash_usdt = content_hash(vela_usdt.to_payload())

    assert hash_usd != hash_usdt

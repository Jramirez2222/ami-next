"""Pruebas directas de validate_ohlcv (extraida de Candle)."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import pytest

from ami_next.domain.errors import ValidationError
from ami_next.domain.ohlcv import CURRENCY_PATTERN, is_valid_currency, validate_ohlcv


def _args(**overrides: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {
        "open": Decimal("100"),
        "high": Decimal("105"),
        "low": Decimal("99"),
        "close": Decimal("103.5"),
        "volume": Decimal("10"),
        "currency": "USD",
        "provider": "proveedor_prueba",
    }
    datos.update(overrides)
    return datos


def test_valida_un_caso_correcto() -> None:
    validate_ohlcv(**_args())


@pytest.mark.parametrize("campo", ["open", "high", "low", "close", "volume"])
def test_rechaza_tipo_no_decimal_exacto(campo: str) -> None:
    with pytest.raises(ValidationError, match=f"{campo}: se exige Decimal de tipo exacto"):
        validate_ohlcv(**_args(**{campo: 100.0}))


@pytest.mark.parametrize("campo", ["open", "high", "low", "close", "volume"])
@pytest.mark.parametrize("valor", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")])
def test_rechaza_decimal_no_finito(campo: str, valor: Decimal) -> None:
    with pytest.raises(ValidationError, match=f"{campo}: Decimal no finito"):
        validate_ohlcv(**_args(**{campo: valor}))


@pytest.mark.parametrize("campo", ["open", "high", "low", "close"])
@pytest.mark.parametrize("valor", [Decimal("0"), Decimal("-1")])
def test_rechaza_precio_cero_o_negativo(campo: str, valor: Decimal) -> None:
    with pytest.raises(ValidationError, match=f"{campo}: el precio debe ser > 0"):
        validate_ohlcv(**_args(**{campo: valor}))


def test_rechaza_volume_negativo() -> None:
    with pytest.raises(ValidationError, match="volume: debe ser >= 0"):
        validate_ohlcv(**_args(volume=Decimal("-0.01")))


def test_acepta_volume_cero() -> None:
    validate_ohlcv(**_args(volume=Decimal("0")))


def test_rechaza_high_incoherente() -> None:
    with pytest.raises(ValidationError, match="high incoherente con open/close/low"):
        validate_ohlcv(
            **_args(
                open=Decimal("100"),
                close=Decimal("101"),
                high=Decimal("99"),
                low=Decimal("98"),
            )
        )


def test_rechaza_low_incoherente() -> None:
    with pytest.raises(ValidationError, match="low incoherente con open/close/high"):
        validate_ohlcv(
            **_args(
                open=Decimal("100"),
                close=Decimal("100.5"),
                high=Decimal("102"),
                low=Decimal("101"),
            )
        )


@pytest.mark.parametrize("valor", ["usd", "US", "ÜSD", "USD\n", 840])
def test_rechaza_currency_invalida(valor: Any) -> None:
    with pytest.raises(
        ValidationError,
        match="currency: codigo de activo de cotizacion, 3 a 10 caracteres A-Z0-9",
    ):
        validate_ohlcv(**_args(currency=valor))


@pytest.mark.parametrize("valor", ["", " prov", "prov ", "   ", 123, None])
def test_rechaza_provider_invalido(valor: Any) -> None:
    with pytest.raises(
        ValidationError, match="provider: str no vacio y sin espacios en los extremos"
    ):
        validate_ohlcv(**_args(provider=valor))


class _SubclaseStr(str):
    pass


@pytest.mark.parametrize("valor", ["USD", "USDT", "USDC", "BTC", "1INCH"])
def test_is_valid_currency_acepta_codigos_de_activo_validos(valor: str) -> None:
    assert is_valid_currency(valor) is True
    validate_ohlcv(**_args(currency=valor))


@pytest.mark.parametrize(
    "valor",
    [
        "us",
        "usdt",
        "USDT_",
        "USD ",
        "",
        "ABCDEFGHIJK",
        "\u0415UR",
        None,
        1,
        _SubclaseStr("USD"),
    ],
)
def test_is_valid_currency_rechaza_valores_invalidos(valor: Any) -> None:
    assert is_valid_currency(valor) is False
    with pytest.raises(
        ValidationError,
        match="currency: codigo de activo de cotizacion, 3 a 10 caracteres A-Z0-9",
    ):
        validate_ohlcv(**_args(currency=valor))


def test_currency_pattern_es_la_definicion_unica_esperada() -> None:
    assert CURRENCY_PATTERN.pattern == "^[A-Z0-9]{3,10}$"

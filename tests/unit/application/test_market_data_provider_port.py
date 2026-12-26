"""Pruebas del puerto MarketDataProvider: errores de proveedor y CandleRequest."""

from __future__ import annotations

import pytest

from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    ProviderError,
    ProviderProtocolError,
    ProviderRateLimited,
    ProviderUnavailable,
    UnsupportedRequest,
)
from ami_next.domain.errors import DomainError, ValidationError

_ERRORES_DE_PROVEEDOR = (
    ProviderError,
    ProviderUnavailable,
    ProviderRateLimited,
    UnsupportedRequest,
    ProviderProtocolError,
)


@pytest.mark.parametrize("error_cls", _ERRORES_DE_PROVEEDOR)
def test_los_errores_de_proveedor_heredan_de_domain_error(
    error_cls: type[ProviderError],
) -> None:
    assert issubclass(error_cls, DomainError)
    assert issubclass(error_cls, ProviderError)


@pytest.mark.parametrize("espera", [None, 0, 30])
def test_provider_rate_limited_acepta_retry_after_seconds(
    espera: int | None,
) -> None:
    error = ProviderRateLimited("429", retry_after_seconds=espera)

    assert error.retry_after_seconds == espera


def test_provider_rate_limited_sin_espera_expresa_usa_none() -> None:
    error = ProviderRateLimited("429")

    assert error.retry_after_seconds is None


@pytest.mark.parametrize("espera", [-1, 1.5, True, "5"])
def test_provider_rate_limited_rechaza_retry_after_seconds_invalido(
    espera: object,
) -> None:
    with pytest.raises(ValidationError, match="retry_after_seconds"):
        ProviderRateLimited("429", retry_after_seconds=espera)


@pytest.mark.parametrize("limite", [1, 10, 5000])
def test_candle_request_valido(limite: int) -> None:
    request = CandleRequest(symbol="AAPL", interval="1d", limit=limite)

    assert request.symbol == "AAPL"
    assert request.interval == "1d"
    assert request.limit == limite


def test_candle_request_rechaza_simbolo_en_minusculas() -> None:
    with pytest.raises(ValidationError, match="symbol"):
        CandleRequest(symbol="aapl", interval="1d", limit=10)


def test_candle_request_rechaza_intervalo_con_espacios() -> None:
    with pytest.raises(ValidationError, match="interval"):
        CandleRequest(symbol="AAPL", interval="1 d", limit=10)


@pytest.mark.parametrize("limite", [0, 5001, True, 1.5, "10"])
def test_candle_request_rechaza_limit_invalido(limite: object) -> None:
    with pytest.raises(ValidationError, match="limit"):
        CandleRequest(symbol="AAPL", interval="1d", limit=limite)

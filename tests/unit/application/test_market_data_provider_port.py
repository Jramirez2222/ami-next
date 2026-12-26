"""Pruebas del puerto MarketDataProvider: errores, solicitudes, lote y protocolo."""

from __future__ import annotations

import dataclasses
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    MarketDataProvider,
    ProviderBar,
    ProviderBatch,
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


_APERTURA = datetime(2026, 1, 5, 9, 30, tzinfo=timezone.utc)
_CIERRE = datetime(2026, 1, 5, 10, 30, tzinfo=timezone.utc)
_MOMENTO_CONSULTA = datetime(2026, 1, 5, 18, 0, tzinfo=timezone.utc)


def _barra() -> ProviderBar:
    """Vela de referencia valida: 09:30-10:30 UTC."""
    return ProviderBar(
        open_time_utc=_APERTURA,
        close_time_utc=_CIERRE,
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("95"),
        close=Decimal("102"),
        volume=Decimal("1000"),
    )


def _lote(bars: tuple[ProviderBar, ...]) -> ProviderBatch:
    """Lote de referencia: observed, no simulado, symbol AAPL, interval 1d."""
    return ProviderBatch(
        provider_id="fake-provider",
        license="MIT",
        source_type="observed",
        is_simulated=False,
        symbol="AAPL",
        interval="1d",
        bars=bars,
        fetched_at_utc=_MOMENTO_CONSULTA,
    )


# --- ProviderBar ---


def test_provider_bar_valida() -> None:
    barra = _barra()

    # Convencion P-17: close_time_utc = open_time_utc + intervalo.
    assert barra.close_time_utc == barra.open_time_utc + timedelta(hours=1)
    assert barra.close == Decimal("102")
    assert barra.volume == Decimal("1000")


@pytest.mark.parametrize("campo", ["open_time_utc", "close_time_utc"])
@pytest.mark.parametrize(
    "instante",
    [
        datetime(2026, 1, 5, 10, 30),
        datetime(2026, 1, 5, 10, 30, tzinfo=timezone(timedelta(hours=-5))),
    ],
)
def test_provider_bar_rechaza_datetime_sin_zona_o_no_utc(
    campo: str,
    instante: datetime,
) -> None:
    with pytest.raises(ValidationError, match=campo):
        dataclasses.replace(_barra(), **{campo: instante})


@pytest.mark.parametrize(
    "par_de_tiempos",
    [
        (_CIERRE, _CIERRE),
        (_CIERRE, _APERTURA),
    ],
)
def test_provider_bar_rechaza_open_mayor_o_igual_a_close(
    par_de_tiempos: tuple[datetime, datetime],
) -> None:
    open_time, close_time = par_de_tiempos

    with pytest.raises(ValidationError, match="open_time_utc"):
        dataclasses.replace(
            _barra(),
            open_time_utc=open_time,
            close_time_utc=close_time,
        )


@pytest.mark.parametrize("campo", ["open", "high", "low", "close", "volume"])
def test_provider_bar_rechaza_float_en_cualquier_numerico(campo: str) -> None:
    with pytest.raises(ValidationError, match=campo):
        dataclasses.replace(_barra(), **{campo: 100.0})


@pytest.mark.parametrize("campo", ["open", "high", "low", "close", "volume"])
@pytest.mark.parametrize("texto", ["NaN", "Infinity", "-Infinity"])
def test_provider_bar_rechaza_decimal_no_finito(campo: str, texto: str) -> None:
    with pytest.raises(ValidationError, match=campo):
        dataclasses.replace(_barra(), **{campo: Decimal(texto)})


def test_provider_bar_no_valida_coherencia_ohlcv_ni_signos() -> None:
    # El puerto NO valida coherencia OHLC (high >= low), precios > 0 ni
    # volumen >= 0: eso lo detecta el normalizador y se reporta como calidad
    # (documento 07, seccion 1.4). Aqui solo se comprueba que esa vela cruda
    # es admisible en el puerto.
    barra = dataclasses.replace(
        _barra(),
        high=Decimal("1"),
        low=Decimal("5"),
        open=Decimal("0"),
        close=Decimal("0"),
        volume=Decimal("-10"),
    )

    assert barra.high < barra.low
    assert barra.close == Decimal("0")
    assert barra.volume == Decimal("-10")


# --- ProviderBatch ---


def test_provider_batch_valido_con_barras() -> None:
    lote = _lote((_barra(),))

    assert lote.provider_id == "fake-provider"
    assert lote.license == "MIT"
    assert lote.source_type == "observed"
    assert lote.is_simulated is False
    assert lote.symbol == "AAPL"
    assert lote.interval == "1d"
    assert len(lote.bars) == 1
    assert lote.fetched_at_utc == _MOMENTO_CONSULTA


def test_provider_batch_admite_lote_vacio() -> None:
    # Un lote vacio es valido: quien decide que hacer con el es el motor.
    lote = _lote(())

    assert lote.bars == ()


def test_provider_batch_conserva_el_orden_y_los_duplicados() -> None:
    primera = _barra()
    segunda = dataclasses.replace(
        _barra(),
        open_time_utc=datetime(2026, 1, 5, 10, 30, tzinfo=timezone.utc),
        close_time_utc=datetime(2026, 1, 5, 11, 30, tzinfo=timezone.utc),
    )
    lote = _lote((segunda, primera, segunda))

    assert len(lote.bars) == 3
    assert lote.bars[0] is segunda
    assert lote.bars[1] is primera
    assert lote.bars[2] is segunda


def test_provider_batch_rechaza_source_type_fuera_de_catalogo() -> None:
    with pytest.raises(ValidationError, match="source_type"):
        dataclasses.replace(_lote(()), source_type="inventado")


def test_provider_batch_rechaza_simulated_con_is_simulated_false() -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        dataclasses.replace(_lote(()), source_type="simulated")


def test_provider_batch_rechaza_observed_con_is_simulated_true() -> None:
    with pytest.raises(ValidationError, match="is_simulated"):
        dataclasses.replace(_lote(()), is_simulated=True)


def test_provider_batch_rechaza_provider_id_vacio() -> None:
    with pytest.raises(ValidationError, match="provider_id"):
        dataclasses.replace(_lote(()), provider_id="")


def test_provider_batch_rechaza_license_con_espacios_en_los_extremos() -> None:
    with pytest.raises(ValidationError, match="license"):
        dataclasses.replace(_lote(()), license=" MIT ")


def test_provider_batch_rechaza_bars_como_lista() -> None:
    with pytest.raises(ValidationError, match="bars"):
        dataclasses.replace(_lote(()), bars=[_barra()])


def test_provider_batch_rechaza_elemento_que_no_es_provider_bar() -> None:
    with pytest.raises(ValidationError, match="bars"):
        dataclasses.replace(_lote(()), bars=(_barra(), "no-es-una-vela"))


def test_provider_batch_rechaza_fetched_at_naive() -> None:
    with pytest.raises(ValidationError, match="fetched_at_utc"):
        dataclasses.replace(
            _lote(()), fetched_at_utc=datetime(2026, 1, 5, 18, 0)
        )


# --- MarketDataProvider (protocolo) ---


class FakeProvider:
    """Doble de prueba del puerto; existe unicamente en estas pruebas."""

    provider_id = "fake-provider"

    def __init__(self, rate_limit: ProviderRateLimited | None = None) -> None:
        self._rate_limit = rate_limit

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        if self._rate_limit is not None:
            raise self._rate_limit
        return ProviderBatch(
            provider_id=self.provider_id,
            license="MIT",
            source_type="observed",
            is_simulated=False,
            symbol=request.symbol,
            interval=request.interval,
            bars=(_barra(),),
            fetched_at_utc=_MOMENTO_CONSULTA,
        )


class _SoloProviderId:
    """Objeto con provider_id pero sin fetch_candles."""

    provider_id = "solo-id"


def test_fake_provider_cumple_el_protocolo() -> None:
    assert isinstance(FakeProvider(), MarketDataProvider)


def test_objeto_sin_fetch_candles_no_cumple_el_protocolo() -> None:
    assert isinstance(_SoloProviderId(), MarketDataProvider) is False


def test_fake_provider_devuelve_un_provider_batch_valido() -> None:
    lote = FakeProvider().fetch_candles(
        CandleRequest(symbol="AAPL", interval="1d", limit=10)
    )

    assert isinstance(lote, ProviderBatch)
    assert lote.provider_id == "fake-provider"
    assert len(lote.bars) == 1
    assert isinstance(lote.bars[0], ProviderBar)


def test_un_fake_que_limita_la_tasa_propaga_provider_rate_limited() -> None:
    fake = FakeProvider(
        rate_limit=ProviderRateLimited("429", retry_after_seconds=30)
    )

    with pytest.raises(ProviderRateLimited, match="429") as exc_info:
        fake.fetch_candles(
            CandleRequest(symbol="AAPL", interval="1d", limit=10)
        )

    assert exc_info.value.retry_after_seconds == 30
    assert isinstance(exc_info.value, ProviderError)
    assert isinstance(fake, MarketDataProvider)

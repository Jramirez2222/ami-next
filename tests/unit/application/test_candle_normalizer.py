"""Pruebas del normalizador de velas de un ProviderBatch."""

from __future__ import annotations

import dataclasses
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ami_next.application.ports.market_data_provider import (
    ProviderBar,
    ProviderBatch,
)
from ami_next.application.services.candle_normalizer import (
    NormalizedSeries,
    normalize_batch,
)
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.provenance import Provenance

_DIA = timedelta(days=1)
_INICIO = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
_AS_OF = datetime(2026, 1, 6, 0, 0, tzinfo=timezone.utc)
_FETCHED = datetime(2026, 1, 10, 0, 0, tzinfo=timezone.utc)
_MONEDA = "USDT"


def _barra(
    inicio: datetime,
    *,
    duracion: timedelta = _DIA,
    open: str = "100",
    high: str = "105",
    low: str = "95",
    close: str = "102",
    volume: str = "1000",
) -> ProviderBar:
    """Vela de 1 dia por defecto, con cierre P-17 (inicio + duracion)."""
    return ProviderBar(
        open_time_utc=inicio,
        close_time_utc=inicio + duracion,
        open=Decimal(open),
        high=Decimal(high),
        low=Decimal(low),
        close=Decimal(close),
        volume=Decimal(volume),
    )


def _lote(
    barras: tuple[ProviderBar, ...],
    *,
    fetched_at_utc: datetime = _FETCHED,
) -> ProviderBatch:
    """Fabrica de lotes del test: 1 dia, USDT, observed, fetched_at tras el cierre."""
    return ProviderBatch(
        provider_id="fake-provider",
        license="MIT",
        source_type="observed",
        is_simulated=False,
        symbol="AAPL",
        interval="1d",
        bars=barras,
        fetched_at_utc=fetched_at_utc,
    )


def _provenance() -> Provenance:
    return Provenance(
        source_type="observed",
        provider="fake-provider",
        license="MIT",
        fetched_at_utc=_FETCHED,
        is_simulated=False,
    )


def _serie() -> NormalizedSeries:
    return NormalizedSeries(
        provenance=_provenance(),
        closed_bars=(),
        open_bar=None,
        duplicates_removed=0,
        gaps_detected=0,
        invalid_bars=0,
        partial_bars_excluded=0,
        limitations=(),
    )


# --- NormalizedSeries ---


def test_normalized_series_valida() -> None:
    serie = _serie()

    assert serie.provenance == _provenance()
    assert serie.closed_bars == ()
    assert serie.open_bar is None
    assert serie.limitations == ()


def test_normalized_series_rechaza_provenance_de_otro_tipo() -> None:
    with pytest.raises(ValidationError, match="provenance"):
        dataclasses.replace(_serie(), provenance="no-es-provenance")


@pytest.mark.parametrize(
    "valor",
    [[], (_barra(_INICIO),)],
)
def test_normalized_series_rechaza_closed_bars_invalidas(
    valor: object,
) -> None:
    with pytest.raises(ValidationError, match="closed_bars"):
        dataclasses.replace(_serie(), closed_bars=valor)


def test_normalized_series_rechaza_open_bar_de_otro_tipo() -> None:
    with pytest.raises(ValidationError, match="open_bar"):
        dataclasses.replace(_serie(), open_bar="no-es-open-candle")


@pytest.mark.parametrize(
    "campo",
    [
        "duplicates_removed",
        "gaps_detected",
        "invalid_bars",
        "partial_bars_excluded",
    ],
)
@pytest.mark.parametrize("valor", [-1, True, 1.5, "1"])
def test_normalized_series_rechaza_contadores_invalidos(
    campo: str,
    valor: object,
) -> None:
    with pytest.raises(ValidationError, match=campo):
        dataclasses.replace(_serie(), **{campo: valor})


@pytest.mark.parametrize("valor", [["a"], (1,), ("",)])
def test_normalized_series_rechaza_limitations_invalidas(
    valor: object,
) -> None:
    with pytest.raises(ValidationError, match="limitations"):
        dataclasses.replace(_serie(), limitations=valor)


# --- Validacion de argumentos de normalize_batch ---


def test_normalize_batch_rechaza_batch_de_otro_tipo() -> None:
    with pytest.raises(ValidationError, match="batch"):
        normalize_batch(
            "no-es-batch",
            as_of_utc=_AS_OF,
            interval_duration=_DIA,
            currency=_MONEDA,
        )


def test_normalize_batch_rechaza_as_of_naive() -> None:
    with pytest.raises(ValidationError, match="as_of_utc"):
        normalize_batch(
            _lote(()),
            as_of_utc=datetime(2026, 1, 6, 0, 0),
            interval_duration=_DIA,
            currency=_MONEDA,
        )


@pytest.mark.parametrize("duracion", [timedelta(0), -_DIA, 1])
def test_normalize_batch_rechaza_interval_duration_invalida(
    duracion: object,
) -> None:
    with pytest.raises(ValidationError, match="interval_duration"):
        normalize_batch(
            _lote(()),
            as_of_utc=_AS_OF,
            interval_duration=duracion,
            currency=_MONEDA,
        )


@pytest.mark.parametrize("moneda", ["usdt", "US", "USDTX"])
def test_normalize_batch_rechaza_moneda_invalida(moneda: str) -> None:
    with pytest.raises(ValidationError, match="currency"):
        normalize_batch(
            _lote(()),
            as_of_utc=_AS_OF,
            interval_duration=_DIA,
            currency=moneda,
        )

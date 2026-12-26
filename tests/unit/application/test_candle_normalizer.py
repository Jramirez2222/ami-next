"""Pruebas del normalizador de velas de un ProviderBatch."""

from __future__ import annotations

import ast
import dataclasses
import inspect
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from ami_next.application.ports.market_data_provider import (
    ProviderBar,
    ProviderBatch,
)
from ami_next.application.services import candle_normalizer
from ami_next.application.services.candle_normalizer import (
    NormalizedSeries,
    _resolve_continuity,
    normalize_batch,
)
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.provenance import Provenance

_DIA = timedelta(days=1)
_INICIO = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
_AS_OF = datetime(2026, 1, 6, 0, 0, tzinfo=timezone.utc)
_FETCHED = datetime(2026, 1, 10, 0, 0, tzinfo=timezone.utc)
_FETCHED_ABIERTA = _AS_OF + timedelta(hours=12)
_MONEDA = "USD"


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
    """Fabrica de lotes del test: 1 dia, par BTCUSDT, observed, fetched_at tras cierre."""
    return ProviderBatch(
        provider_id="fake-provider",
        license="MIT",
        source_type="observed",
        is_simulated=False,
        symbol="BTCUSDT",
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


@pytest.mark.parametrize("moneda", ["usdt", "US"])
def test_normalize_batch_rechaza_moneda_invalida(moneda: str) -> None:
    with pytest.raises(ValidationError, match="currency"):
        normalize_batch(
            _lote(()),
            as_of_utc=_AS_OF,
            interval_duration=_DIA,
            currency=moneda,
        )


def test_normalize_batch_acepta_currency_usdt() -> None:
    serie = normalize_batch(
        _lote(_cinco_barras()),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency="USDT",
    )

    assert len(serie.closed_bars) == 5
    assert all(bar.currency == "USDT" for bar in serie.closed_bars)


# --- Clasificacion de velas ---


def _cinco_barras() -> tuple[ProviderBar, ...]:
    return tuple(_barra(_INICIO + dia * _DIA) for dia in range(5))


def test_lote_normal_cinco_velas_cerradas() -> None:
    serie = normalize_batch(
        _lote(_cinco_barras()),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert serie.provenance == _provenance()
    assert len(serie.closed_bars) == 5
    assert all(type(bar) is Candle for bar in serie.closed_bars)
    assert tuple(
        bar.open_time_utc for bar in serie.closed_bars
    ) == tuple(_INICIO + dia * _DIA for dia in range(5))
    assert tuple(
        bar.close_time_utc for bar in serie.closed_bars
    ) == tuple(_INICIO + (dia + 1) * _DIA for dia in range(5))
    assert all(bar.available_at_utc == _FETCHED for bar in serie.closed_bars)
    assert all(bar.currency == _MONEDA for bar in serie.closed_bars)
    assert all(bar.provider == "fake-provider" for bar in serie.closed_bars)
    assert all(bar.is_simulated is False for bar in serie.closed_bars)
    assert serie.open_bar is None
    assert serie.duplicates_removed == 0
    assert serie.gaps_detected == 0
    assert serie.invalid_bars == 0
    assert serie.partial_bars_excluded == 0
    assert serie.limitations == ()


def test_lote_desordenado_sale_ordenado() -> None:
    barras = _cinco_barras()
    desordenadas = (barras[3], barras[0], barras[4], barras[1], barras[2])

    serie = normalize_batch(
        _lote(desordenadas),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    esperada = normalize_batch(
        _lote(barras),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )
    assert serie.closed_bars == esperada.closed_bars
    assert serie.invalid_bars == 0


def test_lote_vacio() -> None:
    serie = normalize_batch(
        _lote(()),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert serie == _serie()


def test_una_vela_abierta_valida_va_a_open_bar() -> None:
    barras = _cinco_barras()[:2] + (_barra(_AS_OF),)

    serie = normalize_batch(
        _lote(barras, fetched_at_utc=_FETCHED_ABIERTA),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 2
    assert type(serie.open_bar) is OpenCandle
    assert serie.open_bar is not None
    assert serie.open_bar.open_time_utc == _AS_OF
    assert serie.open_bar.close_time_utc == _AS_OF + _DIA
    assert serie.open_bar.observed_at_utc == _FETCHED_ABIERTA
    assert serie.open_bar.is_preview is True
    assert serie.invalid_bars == 0
    assert serie.limitations == ()


def test_convencion_cierre_close_igual_as_of_es_cerrada() -> None:
    serie = normalize_batch(
        _lote((_barra(_AS_OF - _DIA),)),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 1
    assert serie.closed_bars[0].close_time_utc == _AS_OF
    assert serie.open_bar is None
    assert serie.invalid_bars == 0


def test_convencion_cierre_close_posterior_as_of_es_abierta() -> None:
    inicio = _AS_OF - _DIA + timedelta(microseconds=1)
    barra = _barra(inicio)
    assert barra.close_time_utc == _AS_OF + timedelta(microseconds=1)

    serie = normalize_batch(
        _lote((barra,), fetched_at_utc=_AS_OF),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert serie.closed_bars == ()
    assert type(serie.open_bar) is OpenCandle
    assert serie.open_bar is not None
    assert serie.open_bar.open_time_utc == inicio
    assert serie.invalid_bars == 0
    assert serie.limitations == ()


def test_vela_cerrada_capturada_antes_de_cerrar() -> None:
    serie = normalize_batch(
        _lote(_cinco_barras(), fetched_at_utc=_AS_OF - timedelta(hours=1)),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 4
    assert serie.open_bar is None
    assert serie.partial_bars_excluded == 1
    assert serie.invalid_bars == 0
    assert serie.duplicates_removed == 0
    assert serie.gaps_detected == 0
    assert serie.limitations == ("vela capturada antes de cerrar",)


def test_duplicado_identico() -> None:
    barras = _cinco_barras() + (_cinco_barras()[0],)

    serie = normalize_batch(
        _lote(barras),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 5
    assert serie.duplicates_removed == 1
    assert serie.invalid_bars == 0
    assert serie.limitations == ()


def test_duplicado_con_valores_distintos() -> None:
    barras = (
        _barra(_INICIO),
        _barra(_INICIO, close="103"),
        _barra(_INICIO + _DIA),
    )

    serie = normalize_batch(
        _lote(barras),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 1
    assert serie.closed_bars[0].open_time_utc == _INICIO + _DIA
    assert serie.invalid_bars == 2
    assert serie.duplicates_removed == 0
    assert serie.limitations == ("duplicado con valores distintos",)


def test_hueco_de_dos_velas() -> None:
    barras = (_barra(_INICIO), _barra(_INICIO + 3 * _DIA))

    serie = normalize_batch(
        _lote(barras),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 2
    assert serie.gaps_detected == 2
    assert serie.invalid_bars == 0
    assert serie.limitations == ()


def test_solape_segunda_invalida() -> None:
    # Regla de continuidad probada directamente: el filtro de duracion exacta
    # impide que un solape llegue a esta etapa desde un ProviderBatch.
    primera = Candle(
        open_time_utc=_INICIO,
        close_time_utc=_INICIO + _DIA,
        available_at_utc=_FETCHED,
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("95"),
        close=Decimal("102"),
        volume=Decimal("1000"),
        currency=_MONEDA,
        provider="fake-provider",
    )
    segunda = Candle(
        open_time_utc=_INICIO + timedelta(hours=12),
        close_time_utc=_INICIO + 2 * _DIA + timedelta(hours=12),
        available_at_utc=_FETCHED,
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("95"),
        close=Decimal("102"),
        volume=Decimal("1000"),
        currency=_MONEDA,
        provider="fake-provider",
    )
    limitations: list[str] = []

    conservadas, invalidas, huecos = _resolve_continuity(
        (primera, segunda), _DIA, limitations
    )

    assert conservadas == (primera,)
    assert invalidas == 1
    assert huecos == 0
    assert limitations == ["solape entre velas"]


def test_desalineada_invalida() -> None:
    barras = (_barra(_INICIO), _barra(_INICIO + _DIA + timedelta(hours=1)))

    serie = normalize_batch(
        _lote(barras),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 1
    assert serie.closed_bars[0].open_time_utc == _INICIO
    assert serie.invalid_bars == 1
    assert serie.gaps_detected == 0
    assert serie.limitations == ("desalineada",)


@pytest.mark.parametrize(
    ("barra_mala", "motivo"),
    [
        (_barra(_INICIO, high="90", low="95"), "high incoherente con open/close/low"),
        (_barra(_INICIO, open="0"), "open: el precio debe ser > 0"),
        (_barra(_INICIO, volume="-1"), "volume: debe ser >= 0"),
        (
            _barra(_INICIO, duracion=2 * _DIA),
            "duracion de vela distinta del intervalo",
        ),
        (
            _barra(_AS_OF + timedelta(microseconds=1)),
            "vela con apertura futura",
        ),
    ],
)
def test_barra_mala_cuenta_invalida_sin_lanzar(
    barra_mala: ProviderBar,
    motivo: str,
) -> None:
    serie = normalize_batch(
        _lote((barra_mala, _barra(_INICIO + _DIA))),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert len(serie.closed_bars) == 1
    assert serie.invalid_bars == 1
    assert serie.limitations == (motivo,)
    assert all(text.isascii() for text in serie.limitations)


def test_mas_de_una_vela_abierta_segunda_invalida() -> None:
    barras = (_barra(_AS_OF), _barra(_AS_OF, close="103"))

    serie = normalize_batch(
        _lote(barras, fetched_at_utc=_AS_OF),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert type(serie.open_bar) is OpenCandle
    assert serie.open_bar is not None
    assert serie.open_bar.close == Decimal("102")
    assert serie.closed_bars == ()
    assert serie.invalid_bars == 1
    assert serie.limitations == ("mas de una vela abierta",)


def test_vela_abierta_invalida_por_ohlcv_cuenta_invalida() -> None:
    barra = _barra(_AS_OF, high="90", low="95")

    serie = normalize_batch(
        _lote((barra,), fetched_at_utc=_AS_OF),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert serie.open_bar is None
    assert serie.closed_bars == ()
    assert serie.invalid_bars == 1
    assert serie.limitations == ("high incoherente con open/close/low",)


def test_limitations_sin_repetir_en_orden_de_aparicion() -> None:
    barras = (
        _barra(_INICIO, open="0"),
        _barra(_INICIO + _DIA, close="0"),
        _barra(_INICIO + 3 * _DIA, volume="-1"),
        _barra(_INICIO + 4 * _DIA, open="0"),
    )

    serie = normalize_batch(
        _lote(barras),
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert serie.invalid_bars == 4
    assert serie.limitations == (
        "open: el precio debe ser > 0",
        "close: el precio debe ser > 0",
        "volume: debe ser >= 0",
    )
    assert all(text.isascii() for text in serie.limitations)


def test_determinismo() -> None:
    lote = _lote(_cinco_barras() + (_barra(_AS_OF),))
    argumentos = {
        "as_of_utc": _AS_OF,
        "interval_duration": _DIA,
        "currency": _MONEDA,
    }

    primera = normalize_batch(lote, **argumentos)
    segunda = normalize_batch(lote, **argumentos)

    assert primera == segunda


def test_lote_original_no_se_modifica() -> None:
    barras = _cinco_barras()
    lote = _lote(barras)
    antes = dataclasses.replace(lote, bars=barras)

    normalize_batch(
        lote,
        as_of_utc=_AS_OF,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert lote == antes
    assert lote.bars == barras


def test_modulo_sin_reloj_del_sistema() -> None:
    ruta = Path(inspect.getfile(candle_normalizer))
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    nombres_importados: list[str] = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres_importados.extend(
                alias.asname or alias.name.split(".")[0] for alias in nodo.names
            )
        elif isinstance(nodo, ast.ImportFrom):
            nombres_importados.extend(
                alias.asname or alias.name for alias in nodo.names
            )

    assert "time" not in nombres_importados
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute):
            assert nodo.func.attr not in ("now", "utcnow", "today")


def test_normalize_batch_solape_entre_velas_desalineadas_mantiene_la_primera() -> None:
    dia1 = _INICIO
    dia2 = _INICIO + _DIA
    barra_a = _barra(dia1)
    barra_b = _barra(dia1 + timedelta(hours=12))
    as_of = dia2 + timedelta(days=2)
    fetched_at = as_of + _DIA

    serie = normalize_batch(
        _lote((barra_a, barra_b), fetched_at_utc=fetched_at),
        as_of_utc=as_of,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert tuple(bar.open_time_utc for bar in serie.closed_bars) == (dia1,)
    assert serie.closed_bars[0].close_time_utc == dia2
    assert serie.invalid_bars == 1
    assert serie.gaps_detected == 0
    assert serie.duplicates_removed == 0
    assert serie.partial_bars_excluded == 0
    assert "solape entre velas" in serie.limitations


def test_normalize_batch_vela_desalineada_no_multiplo_invalida() -> None:
    dia1 = _INICIO
    dia2 = _INICIO + _DIA
    dia2_12h = dia2 + timedelta(hours=12)
    barra_a = _barra(dia1)
    barra_b = _barra(dia2_12h)
    as_of = _INICIO + timedelta(days=5)
    fetched_at = as_of + _DIA

    serie = normalize_batch(
        _lote((barra_a, barra_b), fetched_at_utc=fetched_at),
        as_of_utc=as_of,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert tuple(bar.open_time_utc for bar in serie.closed_bars) == (dia1,)
    assert serie.invalid_bars == 1
    assert serie.gaps_detected == 0
    assert "desalineada" in serie.limitations


def test_normalize_batch_tres_velas_con_solape_descarta_la_tercera() -> None:
    dia1 = _INICIO
    dia2 = _INICIO + _DIA
    dia3 = _INICIO + 2 * _DIA
    barra_a = _barra(dia1)
    barra_b = _barra(dia2)
    barra_c = _barra(dia2 + timedelta(hours=12))
    as_of = dia3 + timedelta(days=2)
    fetched_at = as_of + _DIA

    serie = normalize_batch(
        _lote((barra_a, barra_b, barra_c), fetched_at_utc=fetched_at),
        as_of_utc=as_of,
        interval_duration=_DIA,
        currency=_MONEDA,
    )

    assert tuple(bar.open_time_utc for bar in serie.closed_bars) == (dia1, dia2)
    assert serie.invalid_bars == 1
    assert serie.gaps_detected == 0
    assert "solape entre velas" in serie.limitations

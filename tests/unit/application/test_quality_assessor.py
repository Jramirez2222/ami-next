"""Pruebas de assess_quality sobre una NormalizedSeries."""

from __future__ import annotations

import ast
import inspect
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from ami_next.application.services import quality_assessor
from ami_next.application.services.candle_normalizer import NormalizedSeries
from ami_next.application.services.quality_assessor import assess_quality
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import Provenance

_DIA = timedelta(days=1)
_INICIO = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
_AS_OF = datetime(2026, 1, 6, 0, 0, tzinfo=timezone.utc)
_FETCHED = _AS_OF
_MONEDA = "USDT"


def _provenance(
    *,
    provider: str = "fake-provider",
    source_type: str = "observed",
    is_simulated: bool = False,
    fetched_at_utc: datetime = _FETCHED,
) -> Provenance:
    """Procedencia observed por defecto (1 dia, USDT, fake-provider)."""
    return Provenance(
        source_type=source_type,
        provider=provider,
        license="MIT",
        fetched_at_utc=fetched_at_utc,
        is_simulated=is_simulated,
    )


def _cinco_velas() -> tuple[Candle, ...]:
    velas: list[Candle] = []
    for dia in range(5):
        apertura = _INICIO + dia * _DIA
        cierre = apertura + _DIA
        velas.append(
            Candle(
                open_time_utc=apertura,
                close_time_utc=cierre,
                available_at_utc=cierre,
                open=Decimal("100"),
                high=Decimal("105"),
                low=Decimal("95"),
                close=Decimal("102"),
                volume=Decimal("1000"),
                currency=_MONEDA,
                provider="fake-provider",
                is_simulated=False,
            )
        )
    return tuple(velas)


def _serie(**overrides: Any) -> NormalizedSeries:
    """Fabrica de NormalizedSeries definida solo en el test (1 dia, USDT, observed)."""
    datos: dict[str, Any] = {
        "provenance": _provenance(),
        "closed_bars": _cinco_velas(),
        "open_bar": None,
        "duplicates_removed": 0,
        "gaps_detected": 0,
        "invalid_bars": 0,
        "partial_bars_excluded": 0,
        "limitations": (),
    }
    datos.update(overrides)
    return NormalizedSeries(**datos)


def _args(**overrides: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {
        "as_of_utc": _AS_OF,
        "interval_duration": _DIA,
        "min_bars": 5,
        "stale_after": 3 * _DIA,
    }
    datos.update(overrides)
    return datos


def test_ok_cinco_velas_contiguas() -> None:
    informe = assess_quality(_serie(), **_args())

    assert informe.quality_status == "ok"
    assert informe.bars_used == 5
    assert informe.staleness_minutes == 0
    assert informe.provenance == _provenance()
    assert informe.is_simulated is False
    assert informe.gaps_detected == 0
    assert informe.duplicates_removed == 0
    assert informe.limitations == ()


def test_error_con_vela_invalida_y_prioridad_sobre_stale() -> None:
    informe = assess_quality(
        _serie(invalid_bars=1),
        **_args(as_of_utc=_AS_OF + 5 * _DIA),
    )

    assert informe.quality_status == "error"
    assert informe.limitations[0] == "calidad error: hay velas invalidas"
    assert "calidad stale: la ultima vela cerrada es demasiado antigua" in informe.limitations


def test_insufficient_con_dos_velas_y_min_bars_cinco() -> None:
    informe = assess_quality(
        _serie(closed_bars=_cinco_velas()[:2]),
        **_args(),
    )

    assert informe.quality_status == "insufficient"
    assert informe.bars_used == 2
    assert "calidad insufficient: menos velas cerradas que el minimo" in informe.limitations


def test_serie_vacia_es_insufficient_con_sin_velas_cerradas() -> None:
    informe = assess_quality(_serie(closed_bars=()), **_args())

    assert informe.quality_status == "insufficient"
    assert informe.bars_used == 0
    assert informe.staleness_minutes == 0
    assert "calidad insufficient: menos velas cerradas que el minimo" in informe.limitations
    assert "sin velas cerradas" in informe.limitations


def test_stale_ultima_vela_cinco_dias_atras() -> None:
    informe = assess_quality(
        _serie(),
        **_args(as_of_utc=_AS_OF + 5 * _DIA),
    )

    assert informe.quality_status == "stale"
    assert informe.limitations[0] == "calidad stale: la ultima vela cerrada es demasiado antigua"
    assert "calidad delayed: datos con retraso o capturados antes del cierre" in informe.limitations


def test_delayed_ultima_vela_un_dia_y_medio_atras() -> None:
    informe = assess_quality(
        _serie(),
        **_args(as_of_utc=_AS_OF + _DIA + timedelta(hours=12)),
    )

    assert informe.quality_status == "delayed"
    assert "calidad delayed: datos con retraso o capturados antes del cierre" in informe.limitations
    assert "calidad stale: la ultima vela cerrada es demasiado antigua" not in informe.limitations


def test_delayed_por_parcial_excluida_aunque_este_al_dia() -> None:
    informe = assess_quality(_serie(partial_bars_excluded=1), **_args())

    assert informe.quality_status == "delayed"
    assert "calidad delayed: datos con retraso o capturados antes del cierre" in informe.limitations


def test_frontera_staleness_igual_intervalo_es_ok() -> None:
    informe = assess_quality(_serie(), **_args(as_of_utc=_AS_OF + _DIA))

    assert informe.quality_status == "ok"
    assert informe.staleness_minutes == 1440
    assert informe.limitations == ()


def test_frontera_staleness_igual_stale_after_es_delayed() -> None:
    informe = assess_quality(_serie(), **_args(as_of_utc=_AS_OF + 3 * _DIA))

    assert informe.quality_status == "delayed"
    assert "calidad delayed: datos con retraso o capturados antes del cierre" in informe.limitations


def test_frontera_un_microsegundo_mas_es_stale() -> None:
    informe = assess_quality(
        _serie(),
        **_args(as_of_utc=_AS_OF + 3 * _DIA + timedelta(microseconds=1)),
    )

    assert informe.quality_status == "stale"


def test_huecos_y_duplicados_no_bloquean_pero_se_informan() -> None:
    informe = assess_quality(
        _serie(gaps_detected=3, duplicates_removed=2),
        **_args(),
    )

    assert informe.quality_status == "ok"
    assert informe.gaps_detected == 3
    assert informe.duplicates_removed == 2


def test_requested_bars_agrega_limitacion_sin_cambiar_estado() -> None:
    informe = assess_quality(_serie(), **_args(requested_bars=10))

    assert informe.quality_status == "ok"
    assert "menos velas de las pedidas" in informe.limitations


def test_is_simulated_y_provenance_se_copian_de_la_serie() -> None:
    procedencia = _provenance(
        provider="sim-provider",
        source_type="simulated",
        is_simulated=True,
    )

    informe = assess_quality(_serie(provenance=procedencia), **_args())

    assert informe.provenance == procedencia
    assert informe.is_simulated is True


def test_staleness_minutes_noventa_minutos() -> None:
    informe = assess_quality(
        _serie(),
        **_args(as_of_utc=_AS_OF + timedelta(minutes=90)),
    )

    assert informe.staleness_minutes == 90


def test_staleness_minutes_cincuenta_y_nueve_segundos_es_cero() -> None:
    informe = assess_quality(
        _serie(),
        **_args(as_of_utc=_AS_OF + timedelta(seconds=59)),
    )

    assert informe.staleness_minutes == 0


def test_limitaciones_de_la_serie_se_conservan_y_no_se_repiten() -> None:
    informe = assess_quality(
        _serie(invalid_bars=1, limitations=("duracion de vela distinta del intervalo",)),
        **_args(),
    )

    assert informe.limitations == (
        "duracion de vela distinta del intervalo",
        "calidad error: hay velas invalidas",
    )


@pytest.mark.parametrize("valor", ["no-es-serie", None, {}])
def test_rechaza_series_de_otro_tipo(valor: Any) -> None:
    with pytest.raises(ValidationError, match="series"):
        assess_quality(valor, **_args())


def test_rechaza_as_of_naive() -> None:
    with pytest.raises(ValidationError, match="as_of_utc"):
        assess_quality(
            _serie(),
            **_args(as_of_utc=datetime(2026, 1, 6, 0, 0)),
        )


def test_rechaza_interval_duration_cero() -> None:
    with pytest.raises(ValidationError, match="interval_duration"):
        assess_quality(_serie(), **_args(interval_duration=timedelta(0)))


@pytest.mark.parametrize("valor", [0, True, 1.5, "5"])
def test_rechaza_min_bars_invalido(valor: Any) -> None:
    with pytest.raises(ValidationError, match="min_bars"):
        assess_quality(_serie(), **_args(min_bars=valor))


def test_rechaza_stale_after_menor_que_intervalo() -> None:
    with pytest.raises(ValidationError, match="stale_after"):
        assess_quality(_serie(), **_args(stale_after=_DIA - timedelta(seconds=1)))


def test_rechaza_requested_bars_cero() -> None:
    with pytest.raises(ValidationError, match="requested_bars"):
        assess_quality(_serie(), **_args(requested_bars=0))


def test_determinismo() -> None:
    serie = _serie(gaps_detected=1, limitations=("vela capturada antes de cerrar",))
    argumentos = _args(requested_bars=10)

    primero = assess_quality(serie, **argumentos)
    segundo = assess_quality(serie, **argumentos)

    assert primero == segundo


def test_modulo_sin_reloj_del_sistema() -> None:
    ruta = Path(inspect.getfile(quality_assessor))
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

"""Pruebas del importador CSV de velas diarias."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    MarketDataProvider,
    ProviderProtocolError,
    ProviderUnavailable,
    UnsupportedRequest,
)
from ami_next.application.services.market_data_engine import (
    EngineConfig,
    IntervalSpec,
    MarketDataEngine,
)
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog
from ami_next.infrastructure.providers.csv_market_data_provider import (
    CsvMarketDataProvider,
)

_HEADER = "open_time_utc,open,high,low,close,volume"
_DAY = timedelta(days=1)
_UTC = timezone.utc


class FakeClock:
    def __init__(self, now: datetime) -> None:
        self._now = now
        self.calls = 0

    def now_utc(self) -> datetime:
        self.calls += 1
        return self._now


def _write_csv(path: Path, content: str, *, encoding: str = "utf-8") -> Path:
    path.write_text(content, encoding=encoding, newline="")
    return path


def _provider(
    path: Path,
    *,
    symbol: str = "BTCUSDT",
    license: str = "CC0",
    now: datetime = datetime(2026, 1, 6, 0, 0, tzinfo=_UTC),
) -> CsvMarketDataProvider:
    return CsvMarketDataProvider(
        path,
        symbol=symbol,
        license=license,
        clock=FakeClock(now),
    )


def _request(
    *, symbol: str = "BTCUSDT", interval: str = "1d", limit: int = 10
) -> CandleRequest:
    return CandleRequest(symbol=symbol, interval=interval, limit=limit)


def _csv_rows(*dates: str) -> str:
    rows = [_HEADER]
    for index, date in enumerate(dates):
        base = 100 + index
        rows.append(f"{date},{base},{base + 10},{base - 5},{base + 2},1000")
    return "\n".join(rows) + "\n"


def test_caso_valido_devuelve_batch_importado(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "btc.csv",
        _csv_rows("2026-01-01", "2026-01-02", "2026-01-03"),
    )
    clock = FakeClock(datetime(2026, 1, 6, 12, 0, tzinfo=_UTC))
    provider = CsvMarketDataProvider(
        path, symbol="BTCUSDT", license="CC0", clock=clock
    )

    batch = provider.fetch_candles(_request(limit=10))

    assert isinstance(provider, MarketDataProvider)
    assert provider.provider_id == "csv_import"
    assert batch.provider_id == "csv_import"
    assert batch.source_type == "imported"
    assert batch.is_simulated is False
    assert batch.symbol == "BTCUSDT"
    assert batch.interval == "1d"
    assert batch.license == "CC0"
    assert batch.fetched_at_utc == datetime(2026, 1, 6, 12, 0, tzinfo=_UTC)
    assert clock.calls == 1
    assert len(batch.bars) == 3
    assert batch.bars[0].open_time_utc == datetime(2026, 1, 1, tzinfo=_UTC)
    assert batch.bars[0].close_time_utc == datetime(2026, 1, 2, tzinfo=_UTC)
    assert batch.bars[0].open == Decimal("100")
    assert batch.bars[0].high == Decimal("110")
    assert batch.bars[0].low == Decimal("95")
    assert batch.bars[0].close == Decimal("102")
    assert batch.bars[0].volume == Decimal("1000")
    assert batch.bars[2].open_time_utc == datetime(2026, 1, 3, tzinfo=_UTC)


def test_acepta_bom_y_crlf(tmp_path: Path) -> None:
    content = (
        _HEADER + "\r\n"
        "2026-01-01,100,110,95,102,1000\r\n"
        "\r\n"
        "2026-01-02,101,111,96,103,1001\r\n"
    )
    path = tmp_path / "bom.csv"
    path.write_bytes(b"\xef\xbb\xbf" + content.encode("utf-8"))
    provider = _provider(path)

    batch = provider.fetch_candles(_request(limit=10))

    assert len(batch.bars) == 2
    assert batch.bars[0].open_time_utc == datetime(2026, 1, 1, tzinfo=_UTC)
    assert batch.bars[1].open_time_utc == datetime(2026, 1, 2, tzinfo=_UTC)


def test_limite_entrega_dias_distintos_mas_recientes_en_orden_archivo(
    tmp_path: Path,
) -> None:
    # Orden de archivo desordenado; debe conservar orden original de filas
    # seleccionadas y elegir los 2 dias distintos mas recientes.
    path = _write_csv(
        tmp_path / "limit.csv",
        "\n".join(
            [
                _HEADER,
                "2026-01-01,100,110,95,102,1000",
                "2026-01-03,300,310,295,302,3000",
                "2026-01-02,200,210,195,202,2000",
                "2026-01-03,301,311,296,303,3001",
                "2026-01-04,400,410,395,402,4000",
                "",
            ]
        ),
    )
    provider = _provider(path)

    batch = provider.fetch_candles(_request(limit=2))

    # Dias distintos mas recientes: 2026-01-03 y 2026-01-04.
    # Se devuelven en el orden del archivo.
    assert [bar.open_time_utc for bar in batch.bars] == [
        datetime(2026, 1, 3, tzinfo=_UTC),
        datetime(2026, 1, 3, tzinfo=_UTC),
        datetime(2026, 1, 4, tzinfo=_UTC),
    ]
    assert batch.bars[0].open == Decimal("300")
    assert batch.bars[1].open == Decimal("301")
    assert batch.bars[2].open == Decimal("400")


def test_archivo_mal_formado_indica_linea(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "bad.csv",
        "\n".join(
            [
                _HEADER,
                "2026-01-01,100,110,95,102,1000",
                "2026-01-02,100,110,95,1e2,1000",
            ]
        ),
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError, match="linea 3"):
        provider.fetch_candles(_request())


def test_cabecera_invalida_rechaza_archivo(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "bad_header.csv",
        "open_time,open,high,low,close,volume\n2026-01-01,1,2,3,4,5\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError, match="cabecera"):
        provider.fetch_candles(_request())


def test_archivo_inexistente_lanza_provider_unavailable(tmp_path: Path) -> None:
    provider = _provider(tmp_path / "no_existe.csv")

    with pytest.raises(ProviderUnavailable, match="no legible"):
        provider.fetch_candles(_request())


def test_simbolo_no_soportado_lanza_unsupported_request(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "btc.csv", _csv_rows("2026-01-01"))
    provider = _provider(path, symbol="BTCUSDT")

    with pytest.raises(UnsupportedRequest, match="symbol"):
        provider.fetch_candles(_request(symbol="ETHUSDT"))


def test_intervalo_no_soportado_lanza_unsupported_request(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "btc.csv", _csv_rows("2026-01-01"))
    provider = _provider(path)

    with pytest.raises(UnsupportedRequest, match="interval"):
        provider.fetch_candles(_request(interval="1h"))


def test_recorrido_completo_con_market_data_engine_hasta_snapshot(
    tmp_path: Path,
) -> None:
    path = _write_csv(
        tmp_path / "btc.csv",
        _csv_rows("2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04", "2026-01-05"),
    )
    clock = FakeClock(datetime(2026, 1, 6, 0, 0, tzinfo=_UTC))
    provider = CsvMarketDataProvider(
        path,
        symbol="BTCUSDT",
        license="CC0",
        clock=clock,
    )
    config = EngineConfig(
        specs=(
            IntervalSpec(
                interval="1d",
                duration=_DAY,
                min_bars=5,
                stale_after=timedelta(days=3),
                preview_ttl_seconds=60,
            ),
        )
    )
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1d",)),
    )
    engine = MarketDataEngine(provider, clock, factory, config)

    result = engine.build("BTCUSDT", "1d", bars=5, currency="USDT")

    assert result.quality.quality_status == "ok"
    assert result.snapshot is not None
    assert result.preview is None
    assert len(result.snapshot.bars) == 5
    assert result.snapshot.provenance.provider == "csv_import"
    assert result.snapshot.provenance.source_type == "imported"
    assert result.snapshot.is_simulated is False
    assert result.snapshot.bars[0].open_time_utc == datetime(2026, 1, 1, tzinfo=_UTC)
    assert result.snapshot.bars[-1].close_time_utc == datetime(2026, 1, 6, tzinfo=_UTC)


def test_archivo_vacio_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "empty.csv", "")
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_separador_punto_y_coma_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "semi.csv",
        "open_time_utc;open;high;low;close;volume\n2026-01-01;1;2;0.5;1.5;10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_columnas_de_menos_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "less.csv",
        "open_time_utc,open,high,low,close\n2026-01-01,1,2,0.5,1.5\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_columnas_de_mas_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "more.csv",
        "open_time_utc,open,high,low,close,volume,extra\n"
        "2026-01-01,1,2,0.5,1.5,10,99\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_fila_vacia_campos_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "empty_fields.csv", _HEADER + "\n,,,,,\n")
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_fecha_formato_invalido_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "bad_date.csv",
        _HEADER + "\n01/01/2026,1,2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_fecha_inexistente_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "bad_date2.csv",
        _HEADER + "\n2026-02-30,1,2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_fecha_fuera_de_rango_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "bad_date3.csv",
        _HEADER + "\n9999-12-31,1,2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


@pytest.mark.parametrize("numero", ["", "NaN", "1e3", "1,000"])
def test_numero_invalido_lanza_provider_protocol_error(
    tmp_path: Path, numero: str
) -> None:
    path = _write_csv(
        tmp_path / "bad_num.csv",
        _HEADER + f"\n2026-01-01,{numero},2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_comillas_sin_cerrar_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "bad_quotes.csv",
        _HEADER + '\n"2026-01-01,1,2,0.5,1.5,10\n',
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_archivo_utf16_lanza_provider_protocol_error(tmp_path: Path) -> None:
    path = tmp_path / "utf16.csv"
    path.write_bytes((_HEADER + "\n2026-01-01,1,2,0.5,1.5,10\n").encode("utf-16"))
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_no_corrige_valores_incoherentes(tmp_path: Path) -> None:
    # high < low y volumen negativo: el adaptador no corrige ni rellena.
    path = _write_csv(
        tmp_path / "incoherent.csv",
        _HEADER + "\n2026-01-01,100,90,95,102,-1\n",
    )
    provider = _provider(path)

    batch = provider.fetch_candles(_request())

    assert len(batch.bars) == 1
    assert batch.bars[0].high == Decimal("90")
    assert batch.bars[0].low == Decimal("95")
    assert batch.bars[0].volume == Decimal("-1")


def test_csv_solo_cabecera_entrega_lote_vacio(tmp_path: Path) -> None:
    path = _write_csv(tmp_path / "header_only.csv", _HEADER + "\n")
    provider = _provider(path)

    batch = provider.fetch_candles(_request())

    assert batch.bars == ()
    assert batch.provider_id == "csv_import"


def test_fecha_con_digitos_no_ascii_se_rechaza(tmp_path: Path) -> None:
    # U+0661 es un digito no ASCII; no debe aceptarse como fecha.
    path = _write_csv(
        tmp_path / "non_ascii_date.csv",
        _HEADER + "\n2026-01-0\u0661,1,2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_numero_con_digitos_no_ascii_se_rechaza(tmp_path: Path) -> None:
    # U+0661 es un digito no ASCII; no debe aceptarse como numero.
    path = _write_csv(
        tmp_path / "non_ascii_num.csv",
        _HEADER + "\n2026-01-01,\u0661,2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    with pytest.raises(ProviderProtocolError):
        provider.fetch_candles(_request())


def test_fecha_1899_se_acepta(tmp_path: Path) -> None:
    path = _write_csv(
        tmp_path / "old_date.csv",
        _HEADER + "\n1899-01-01,1,2,0.5,1.5,10\n",
    )
    provider = _provider(path)

    batch = provider.fetch_candles(_request())

    assert len(batch.bars) == 1
    assert batch.bars[0].open_time_utc == datetime(1899, 1, 1, tzinfo=_UTC)
    assert batch.bars[0].close_time_utc == datetime(1899, 1, 2, tzinfo=_UTC)

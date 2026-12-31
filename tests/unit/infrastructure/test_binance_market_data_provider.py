from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    ProviderProtocolError,
    ProviderRateLimited,
    ProviderUnavailable,
    UnsupportedRequest,
)
from ami_next.infrastructure.providers.binance_market_data_provider import (
    BinanceMarketDataProvider,
)


class _FixedClock(Clock):
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now_utc(self) -> datetime:
        return self._now


def _sample_klines() -> list[list[object]]:
    return [
        [
            1704067200000,  # 2024-01-01T00:00:00Z
            "10.0",
            "12.0",
            "9.0",
            "11.0",
            "100.5",
            1704153599999,
            "x",
            1,
            "0",
            "0",
            "0",
        ],
        [
            1704153600000,  # 2024-01-02T00:00:00Z
            "11.0",
            "13.0",
            "10.0",
            "12.0",
            "110.5",
            1704239999999,
            "x",
            1,
            "0",
            "0",
            "0",
        ],
    ]


class _Handler(BaseHTTPRequestHandler):
    response_status = 200
    response_body = b"[]"
    response_headers: dict[str, str] = {}
    last_path = ""

    def do_GET(self) -> None:  # noqa: N802
        type(self).last_path = self.path
        body = type(self).response_body
        self.send_response(type(self).response_status)
        for k, v in type(self).response_headers.items():
            self.send_header(k, v)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:  # noqa: A003
        return


def _start_server(handler: type[_Handler]) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    return server, f"http://{host}:{port}"


def _make_provider(base_url: str, **kwargs: object) -> BinanceMarketDataProvider:
    clock = kwargs.pop("clock", _FixedClock(datetime(2024, 1, 10, tzinfo=timezone.utc)))
    return BinanceMarketDataProvider(clock=clock, base_url=base_url, **kwargs)  # type: ignore[arg-type]


def test_fetch_candles_returns_observed_batch_with_p17_close() -> None:
    class H(_Handler):
        response_status = 200
        response_body = json.dumps(_sample_klines()).encode("utf-8")

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        batch = provider.fetch_candles(
            CandleRequest(symbol="BTCUSDT", interval="1d", limit=2)
        )
    finally:
        server.server_close()

    assert batch.provider_id == "binance_spot"
    assert batch.source_type == "observed"
    assert batch.is_simulated is False
    assert batch.symbol == "BTCUSDT"
    assert batch.interval == "1d"
    assert batch.license
    assert batch.fetched_at_utc == datetime(2024, 1, 10, tzinfo=timezone.utc)
    assert len(batch.bars) == 2
    assert batch.bars[0].open_time_utc == datetime(2024, 1, 1, tzinfo=timezone.utc)
    # P-17: close_time_utc = open_time + 1d (not Binance closeTime ms)
    assert batch.bars[0].close_time_utc == datetime(2024, 1, 2, tzinfo=timezone.utc)
    assert str(batch.bars[0].open) == "10.0"
    assert str(batch.bars[0].high) == "12.0"
    assert str(batch.bars[0].low) == "9.0"
    assert str(batch.bars[0].close) == "11.0"
    assert str(batch.bars[0].volume) == "100.5"


def test_fetch_candles_sends_expected_query() -> None:
    class H(_Handler):
        response_status = 200
        response_body = json.dumps(_sample_klines()[:1]).encode("utf-8")

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        provider.fetch_candles(CandleRequest(symbol="ETHUSDT", interval="1d", limit=5))
        path = H.last_path
    finally:
        server.server_close()

    assert path.startswith("/api/v3/klines?")
    assert "symbol=ETHUSDT" in path
    assert "interval=1d" in path
    assert "limit=5" in path


def test_rejects_unsupported_symbol() -> None:
    provider = _make_provider("http://127.0.0.1:9")
    with pytest.raises(UnsupportedRequest):
        provider.fetch_candles(CandleRequest(symbol="DOGEUSDT", interval="1d", limit=1))


@pytest.mark.parametrize(
    "symbol", ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"]
)
def test_default_allowed_symbols_fetch_from_local_server(symbol: str) -> None:
    class H(_Handler):
        response_status = 200
        response_body = json.dumps(_sample_klines()).encode("utf-8")

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        batch = provider.fetch_candles(
            CandleRequest(symbol=symbol, interval="1d", limit=2)
        )
    finally:
        server.server_close()
    assert batch.symbol == symbol
    assert len(batch.bars) == 2


def test_rejects_unsupported_interval() -> None:
    provider = _make_provider("http://127.0.0.1:9")
    with pytest.raises(UnsupportedRequest):
        provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1h", limit=1))


def test_rejects_limit_over_binance_max() -> None:
    provider = _make_provider("http://127.0.0.1:9")
    with pytest.raises(UnsupportedRequest):
        provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1001))


def test_http_429_raises_rate_limited() -> None:
    class H(_Handler):
        response_status = 429
        response_body = b'{"code":-1003,"msg":"Too many requests"}'
        response_headers = {"Retry-After": "30"}

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        with pytest.raises(ProviderRateLimited) as exc:
            provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))
    finally:
        server.server_close()
    assert exc.value.retry_after_seconds == 30


def test_http_500_raises_unavailable() -> None:
    class H(_Handler):
        response_status = 500
        response_body = b"error"

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        with pytest.raises(ProviderUnavailable):
            provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))
    finally:
        server.server_close()


def test_http_400_raises_protocol_error() -> None:
    class H(_Handler):
        response_status = 400
        response_body = b'{"code":-1100,"msg":"bad"}'

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        with pytest.raises(ProviderProtocolError):
            provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))
    finally:
        server.server_close()


def test_invalid_json_raises_protocol_error() -> None:
    class H(_Handler):
        response_status = 200
        response_body = b"not json"

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        with pytest.raises(ProviderProtocolError):
            provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))
    finally:
        server.server_close()


def test_malformed_kline_raises_protocol_error() -> None:
    class H(_Handler):
        response_status = 200
        response_body = json.dumps([[1704067200000, "1", "2"]]).encode("utf-8")

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        with pytest.raises(ProviderProtocolError):
            provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))
    finally:
        server.server_close()


def test_non_list_payload_raises_protocol_error() -> None:
    class H(_Handler):
        response_status = 200
        response_body = b'{"error":"x"}'

    server, base_url = _start_server(H)
    try:
        provider = _make_provider(base_url)
        with pytest.raises(ProviderProtocolError):
            provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))
    finally:
        server.server_close()


def test_network_error_raises_unavailable() -> None:
    # puerto cerrado localmente -> connection refused (sin red externa)
    provider = _make_provider("http://127.0.0.1:9", timeout_seconds=0.5)
    with pytest.raises(ProviderUnavailable):
        provider.fetch_candles(CandleRequest(symbol="BTCUSDT", interval="1d", limit=1))

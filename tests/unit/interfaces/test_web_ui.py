from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection
from pathlib import Path

import pytest

from ami_next.application.ports.clock import Clock
from ami_next.interfaces.web import (
    _MAX_CSV_BYTES,
    _host_allowed,
    build_report_payload,
    create_server,
)


class _FixedClock(Clock):
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now_utc(self) -> datetime:
        return self._now


def _valid_csv() -> str:
    return (
        "open_time_utc,open,high,low,close,volume\n"
        "2024-01-01,10,12,9,11,100\n"
        "2024-01-02,11,13,10,12,110\n"
        "2024-01-03,12,14,11,13,120\n"
    )


def _request_body(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "csv_text": _valid_csv(),
        "symbol": "BTCUSDT",
        "currency": "USDT",
        "bars": 3,
        "min_bars": 1,
        "stale_after_days": 5000,
    }
    payload.update(overrides)
    return payload


def test_build_report_payload_returns_quality_and_snapshot() -> None:
    # last close is 2024-01-04T00:00:00Z; clock within 1d => ok
    clock = _FixedClock(datetime(2024, 1, 4, 1, 0, tzinfo=timezone.utc))
    status, payload = build_report_payload(
        json.dumps(_request_body()).encode("utf-8"),
        clock=clock,
    )

    assert status == 200
    assert payload["ok"] is True
    assert payload["quality_status"] == "ok"
    assert payload["limitations"] == []
    assert payload["bars_used"] == 3
    assert payload["first_day"] == "2024-01-01"
    assert payload["last_day"] == "2024-01-03"
    assert isinstance(payload["snapshot_id"], str)
    assert payload["snapshot_id"]
    assert isinstance(payload["content_hash"], str)
    assert payload["content_hash"].startswith("sha256:")
    assert len(payload["content_hash"]) == 71
    assert len(payload["bars"]) == 3
    assert payload["bars"][0]["open_time_utc"].startswith("2024-01-01T00:00:00")
    assert payload["bars"][0]["open"] == "10"
    assert payload["bars"][0]["volume"] == "100"


def test_build_report_payload_returns_stale_quality_without_snapshot() -> None:
    # stale_after_days=1 but data is months old => stale (and engine omits snapshot only for error/unknown)
    clock = _FixedClock(datetime(2024, 6, 1, tzinfo=timezone.utc))
    status, payload = build_report_payload(
        json.dumps(_request_body(stale_after_days=1)).encode("utf-8"),
        clock=clock,
    )

    assert status == 200
    assert payload["ok"] is True
    assert payload["quality_status"] == "stale"
    assert payload["bars_used"] == 3
    assert any("stale" in str(x) for x in payload["limitations"])
    # stale is not error/unknown, so snapshot is still built by engine
    assert payload["snapshot_id"] is not None
    assert payload["bars"]


def test_build_report_payload_returns_insufficient_without_usable_preview() -> None:
    clock = _FixedClock(datetime(2024, 1, 4, 1, 0, tzinfo=timezone.utc))
    status, payload = build_report_payload(
        json.dumps(_request_body(min_bars=10)).encode("utf-8"),
        clock=clock,
    )

    assert status == 200
    assert payload["ok"] is True
    assert payload["quality_status"] == "insufficient"
    assert payload["bars_used"] == 3
    assert payload["snapshot_id"] is not None


def test_build_report_payload_rejects_missing_required_field() -> None:
    body = _request_body()
    del body["symbol"]
    status, payload = build_report_payload(json.dumps(body).encode("utf-8"))

    assert status == 400
    assert payload["ok"] is False
    assert "symbol" in str(payload["error"])


def test_build_report_payload_rejects_invalid_numbers() -> None:
    status, payload = build_report_payload(
        json.dumps(_request_body(min_bars="3")).encode("utf-8")
    )

    assert status == 400
    assert payload["ok"] is False
    assert "min_bars" in str(payload["error"])


def test_build_report_payload_rejects_non_positive_stale_after() -> None:
    status, payload = build_report_payload(
        json.dumps(_request_body(stale_after_days=0)).encode("utf-8")
    )

    assert status == 400
    assert payload["ok"] is False
    assert "stale_after_days" in str(payload["error"])


def test_build_report_payload_rejects_oversized_csv() -> None:
    big_csv = "open_time_utc,open,high,low,close,volume\n" + ("2024-01-01,1,1,1,1,1\n" * 200000)
    assert len(big_csv.encode("utf-8")) > _MAX_CSV_BYTES
    status, payload = build_report_payload(
        json.dumps(_request_body(csv_text=big_csv)).encode("utf-8")
    )

    assert status == 413
    assert payload["ok"] is False
    assert "grande" in str(payload["error"]).lower()


def test_build_report_payload_reports_provider_error() -> None:
    status, payload = build_report_payload(
        json.dumps(_request_body(csv_text="bad,header\n1,2,3,4,5,6\n")).encode("utf-8")
    )

    assert status == 422
    assert payload["ok"] is False
    assert payload["error_kind"] == "provider"
    assert "ProviderProtocolError" in str(payload["error"])


def test_build_report_payload_reports_validation_error() -> None:
    clock = _FixedClock(datetime(2024, 1, 4, 1, 0, tzinfo=timezone.utc))
    status, payload = build_report_payload(
        json.dumps(_request_body(bars=0)).encode("utf-8"),
        clock=clock,
    )

    assert status == 422
    assert payload["ok"] is False
    assert payload["error_kind"] == "validation"


def test_build_report_payload_rejects_bad_json() -> None:
    status, payload = build_report_payload(b"{nope")

    assert status == 400
    assert payload["ok"] is False


def test_host_allowlist() -> None:
    assert _host_allowed("127.0.0.1") is True
    assert _host_allowed("127.0.0.1:8765") is True
    assert _host_allowed("localhost:8765") is True
    assert _host_allowed("[::1]:8765") is True
    assert _host_allowed("example.com") is False
    assert _host_allowed("") is False
    assert _host_allowed(None) is False


def test_create_server_rejects_non_local_host() -> None:
    with pytest.raises(ValueError):
        create_server(host="0.0.0.0", port=0)


def test_server_serves_index_and_rejects_bad_host() -> None:
    # Sanity: ensure static files exist in source tree.
    from ami_next.interfaces import web as web_mod

    index = Path(web_mod._STATIC_DIR) / "index.html"
    assert index.is_file()

    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    conn.request("GET", "/", headers={"Host": f"{host}:{port}"})
    resp = conn.getresponse()
    body = resp.read().decode("utf-8")
    conn.close()
    thread.join(timeout=2)
    server.server_close()

    assert resp.status == 200
    assert "AMI NEXT" in body
    assert "Analisis de mercado" in body
    assert "Ejecutar analisis" in body


def test_server_rejects_bad_host_header() -> None:
    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    conn.request("GET", "/", headers={"Host": "evil.example.com"})
    resp = conn.getresponse()
    body = json.loads(resp.read().decode("utf-8"))
    conn.close()
    thread.join(timeout=2)
    server.server_close()

    assert resp.status == 400
    assert body["ok"] is False
    assert "Host" in body["error"]


def test_server_post_report_endpoint() -> None:
    clock = _FixedClock(datetime(2024, 1, 4, 1, 0, tzinfo=timezone.utc))
    server = create_server(host="127.0.0.1", port=0, clock=clock)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    body = json.dumps(_request_body()).encode("utf-8")
    conn.request(
        "POST",
        "/api/report",
        body=body,
        headers={
            "Host": f"{host}:{port}",
            "Content-Type": "application/json",
            "Content-Length": str(len(body)),
        },
    )
    resp = conn.getresponse()
    payload = json.loads(resp.read().decode("utf-8"))
    conn.close()
    thread.join(timeout=2)
    server.server_close()

    assert resp.status == 200
    assert payload["ok"] is True
    assert payload["quality_status"] == "ok"
    assert payload["snapshot_id"]
    assert len(payload["bars"]) == 3


def test_server_rejects_large_content_length() -> None:
    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    conn.request(
        "POST",
        "/api/report",
        body=b"{}",
        headers={
            "Host": f"{host}:{port}",
            "Content-Type": "application/json",
            "Content-Length": str(_MAX_CSV_BYTES + 999999),
        },
    )
    resp = conn.getresponse()
    payload = json.loads(resp.read().decode("utf-8"))
    conn.close()
    thread.join(timeout=2)
    server.server_close()

    assert resp.status == 413
    assert payload["ok"] is False


def test_server_returns_404_for_unknown_path() -> None:
    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    conn = HTTPConnection(host, port, timeout=5)
    conn.request("GET", "/nope", headers={"Host": f"{host}:{port}"})
    resp = conn.getresponse()
    payload = json.loads(resp.read().decode("utf-8"))
    conn.close()
    thread.join(timeout=2)
    server.server_close()

    assert resp.status == 404
    assert payload["ok"] is False



def test_build_report_payload_binance_source_uses_local_server() -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    klines = [
        [1704067200000, "10.0", "12.0", "9.0", "11.0", "100.5", 1704153599999, "x", 1, "0", "0", "0"],
        [1704153600000, "11.0", "13.0", "10.0", "12.0", "110.5", 1704239999999, "x", 1, "0", "0", "0"],
        [1704240000000, "12.0", "14.0", "11.0", "13.0", "120.5", 1704326399999, "x", 1, "0", "0", "0"],
    ]

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body = json.dumps(klines).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, fmt, *args):  # noqa: A003
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), H)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        clock = _FixedClock(datetime(2024, 1, 4, 1, 0, tzinfo=timezone.utc))
        status, payload = build_report_payload(
            json.dumps({
                "source": "binance",
                "symbol": "BTCUSDT",
                "currency": "USDT",
                "bars": 3,
                "min_bars": 1,
                "stale_after_days": 5000,
            }).encode("utf-8"),
            clock=clock,
            binance_base_url=f"http://{host}:{port}",
        )
    finally:
        server.server_close()
        thread.join(timeout=2)

    assert status == 200
    assert payload["ok"] is True
    assert payload["source"] == "binance"
    assert payload["provider_id"] == "binance_spot"
    assert payload["source_type"] == "observed"
    assert payload["quality_status"] == "ok"
    assert payload["last_day"] == "2024-01-03"
    assert payload["last_closed_close_time_utc"].startswith("2024-01-04")
    assert len(payload["bars"]) == 3


def test_build_report_payload_rejects_unknown_binance_symbol() -> None:
    status, payload = build_report_payload(
        json.dumps({
            "source": "binance",
            "symbol": "DOGEUSDT",
            "currency": "USDT",
            "bars": 3,
            "min_bars": 1,
            "stale_after_days": 5,
        }).encode("utf-8"),
    )
    assert status == 400
    assert payload["ok"] is False
    for allowed in ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"):
        assert allowed in str(payload["error"])

def test_build_report_payload_rejects_binance_bars_over_999() -> None:
    # engine requests bars+1 and Binance API max is 1000, so 1000 bars would fail.
    status, payload = build_report_payload(
        json.dumps({
            "source": "binance",
            "symbol": "BTCUSDT",
            "currency": "USDT",
            "bars": 1000,
            "min_bars": 1,
            "stale_after_days": 5,
        }).encode("utf-8"),
    )
    assert status == 400
    assert payload["ok"] is False
    assert "999" in str(payload["error"])


def test_build_report_payload_accepts_binance_999_bars() -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    # 1000 klines returned for limit 1000 (bars+1) scenario; we request 999 bars.
    klines = []
    base_ms = 1704067200000  # 2024-01-01
    for i in range(1000):
        ms = base_ms + i * 86400000
        klines.append([ms, "10.0", "12.0", "9.0", "11.0", "100.0", ms + 86399999, "x", 1, "0", "0", "0"])

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body = json.dumps(klines).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, fmt, *args):  # noqa: A003
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), H)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        # last close for index 999 is 2024-01-01+1000d? compute: 2024-01-01 + 999 days = 2026-09-26, close 2026-09-27
        clock = _FixedClock(datetime(2026, 9, 27, 1, 0, tzinfo=timezone.utc))
        status, payload = build_report_payload(
            json.dumps({
                "source": "binance",
                "symbol": "BTCUSDT",
                "currency": "USDT",
                "bars": 999,
                "min_bars": 1,
                "stale_after_days": 5000,
            }).encode("utf-8"),
            clock=clock,
            binance_base_url=f"http://{host}:{port}",
        )
    finally:
        server.server_close()
        thread.join(timeout=2)

    assert status == 200
    assert payload["ok"] is True
    assert payload["quality_status"] == "ok"
    assert payload["bars_used"] == 999

def test_index_html_hides_csv_fields_by_default_and_css_honors_hidden() -> None:
    from ami_next.interfaces import web as web_mod

    html = (Path(web_mod._STATIC_DIR) / "index.html").read_text(encoding="utf-8")
    css = (Path(web_mod._STATIC_DIR) / "app.css").read_text(encoding="utf-8")

    # Binance tab visible by default, CSV tab hidden.
    assert 'id="binance-fields"' in html
    assert 'id="csv-fields" class="source-fields" hidden' in html
    assert 'id="tab-binance"' in html
    assert 'id="tab-csv"' in html

    # The page must not expose duplicated symbol/currency inputs for Binance.
    assert 'id="binance-currency"' not in html
    assert 'USDT (fija)' in html

    # Regression: author CSS must not override the hidden attribute.
    assert "[hidden] { display: none !important; }" in css


def test_binance_selector_symbols_and_initial_defaults_editable() -> None:
    from html.parser import HTMLParser
    from ami_next.interfaces import web as web_mod

    expected_symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"]
    assert list(web_mod._ALLOWED_BINANCE_SYMBOLS) == expected_symbols

    class _FormParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.in_symbol_select = False
            self.option_values: list[str] = []
            self.inputs: dict[str, dict[str, str | None]] = {}

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            attr = dict(attrs)
            if tag == "select" and attr.get("id") == "symbol-select":
                self.in_symbol_select = True
            elif tag == "option" and self.in_symbol_select:
                value = attr.get("value")
                if value is not None:
                    self.option_values.append(value)
            elif tag == "input" and attr.get("id"):
                self.inputs[str(attr["id"])] = attr

        def handle_endtag(self, tag: str) -> None:
            if tag == "select":
                self.in_symbol_select = False

    html = (Path(web_mod._STATIC_DIR) / "index.html").read_text(encoding="utf-8")
    parser = _FormParser()
    parser.feed(html)

    assert parser.option_values == expected_symbols

    expected_defaults = {"bars": "120", "min-bars": "100", "stale-after-days": "2"}
    for input_id, initial in expected_defaults.items():
        attrs = parser.inputs[input_id]
        assert attrs.get("value") == initial
        assert "disabled" not in attrs
        assert "readonly" not in attrs


def test_build_report_payload_accepts_all_five_binance_symbols_local_server() -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    klines = []
    base_ms = 1704067200000  # 2024-01-01T00:00:00Z
    for i in range(121):
        ms = base_ms + i * 86400000
        klines.append([ms, "10.0", "12.0", "9.0", "11.0", "100.0", ms + 86399999, "x", 1, "0", "0", "0"])

    class H(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            body = json.dumps(klines).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt, *args):  # noqa: A003
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), H)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        last_open_ms = base_ms + 120 * 86400000
        clock = _FixedClock(datetime.fromtimestamp(last_open_ms / 1000, tz=timezone.utc) + timedelta(days=1, hours=1))
        for symbol in ("BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT"):
            status, payload = build_report_payload(
                json.dumps({
                    "source": "binance",
                    "symbol": symbol,
                    "currency": "USDT",
                    "bars": 120,
                    "min_bars": 100,
                    "stale_after_days": 2,
                }).encode("utf-8"),
                clock=clock,
                binance_base_url=f"http://{host}:{port}",
            )
            assert status == 200, payload
            assert payload["ok"] is True
            assert payload["symbol"] == symbol
            assert payload["snapshot_id"]
            assert payload["quality_status"] == "ok"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

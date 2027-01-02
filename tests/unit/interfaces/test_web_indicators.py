"""Pruebas de interfaz web para la seccion de indicadores auxiliares."""

from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from http.client import HTTPConnection
from pathlib import Path
from typing import Any

import pytest

from ami_next.application.ports.clock import Clock
from ami_next.interfaces import web as web_mod
from ami_next.interfaces.web import build_report_payload, create_server


class _FixedClock(Clock):
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now_utc(self) -> datetime:
        return self._now


def _valid_ohlc_csv(n: int) -> str:
    lines = ["open_time_utc,open,high,low,close,volume"]
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    for i in range(n):
        day = (start + timedelta(days=i)).date().isoformat()
        close = 100.0 + i * 0.6 + (i % 7) * 0.4 - 1.2
        op = close - 0.5
        hi = max(op, close) + 2.0
        lo = min(op, close) - 2.0
        lines.append(f"{day},{op:.4f},{hi:.4f},{lo:.4f},{close:.4f},1000")
    return "\n".join(lines) + "\n"


def _body(n_rows: int, *, bars: int | None = None, min_bars: int = 1, symbol: str = "BTCUSDT", currency: str = "USDT") -> dict[str, Any]:
    return {
        "source": "csv",
        "csv_text": _valid_ohlc_csv(n_rows),
        "symbol": symbol,
        "currency": currency,
        "bars": bars if bars is not None else n_rows,
        "min_bars": min_bars,
        "stale_after_days": 5000,
    }


def _request(n_rows: int, **kw: Any) -> tuple[int, dict[str, Any]]:
    body = _body(n_rows, **kw)
    last_day = datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(days=n_rows)
    clock = _FixedClock(last_day + timedelta(hours=1))
    return build_report_payload(json.dumps(body).encode("utf-8"), clock=clock)


def test_payload_incluye_indicadores_y_conserva_formato_de_hash() -> None:
    status, payload = _request(120, bars=120, min_bars=50)
    assert status == 200 and payload["ok"] is True
    assert payload["snapshot_id"] is not None
    assert payload["snapshot_id"].startswith("snap-")
    assert isinstance(payload["content_hash"], str)
    assert payload["content_hash"].startswith("sha256:")
    assert len(payload["content_hash"]) == 71
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", payload["content_hash"]) is not None

    ind = payload["indicators"]
    assert ind["available"] is True
    assert ind["snapshot_id"] == payload["snapshot_id"]
    assert ind["n_bars"] == 120
    assert ind["unavailable_label"] == "no disponible"
    assert ind["precision"] == "decimal"
    for card in ind["cards"]:
        assert card["available"] is True
        assert card["display"] != "no disponible"
        assert card["value"] is not None

    # Solo los 6 indicadores pedidos en tarjetas (sin senales de compra/venta).
    assert [c["key"] for c in ind["cards"]] == ["ema20", "ema50", "sma20", "rsi14", "macd", "volatility_20d"]
    dumped = json.dumps(ind).lower()
    assert "buy" not in dumped and "sell" not in dumped


def test_http_report_incluye_indicadores_limite_de_velas_solicitadas() -> None:
    # CSV con 100 velas, pero se piden bars=20: snapshot e indicadores usan solo 20 cierres.
    body = _body(100, bars=20, min_bars=1)
    # Servidor HTTP real con reloj del sistema y stale_after_days amplio (5000 dias).
    server = create_server(host="127.0.0.1", port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        conn = HTTPConnection("127.0.0.1", port, timeout=5)
        raw = json.dumps(body).encode("utf-8")
        conn.request("POST", "/api/report", body=raw, headers={"Content-Type": "application/json", "Host": f"127.0.0.1:{port}"})
        resp = conn.getresponse()
        payload = json.loads(resp.read().decode("utf-8"))
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert resp.status == 200 and payload["ok"] is True
    assert len(payload["bars"]) == 20
    ind = payload["indicators"]
    assert ind["n_bars"] == 20
    by_key = {c["key"]: c for c in ind["cards"]}
    assert by_key["ema20"]["available"] is True
    assert by_key["sma20"]["available"] is True
    assert by_key["rsi14"]["available"] is True
    assert by_key["volatility_20d"]["available"] is False  # requiere 21 (hay 20)
    assert by_key["volatility_20d"]["display"] == "no disponible"
    assert by_key["macd"]["available"] is False and by_key["macd"]["display"] == "no disponible"
    assert by_key["ema50"]["available"] is False and by_key["ema50"]["display"] == "no disponible"


@pytest.mark.parametrize(
    ("n", "ema50_ok", "macd_ok", "vol_ok"),
    [
        (20, False, False, False),
        (21, False, False, True),
        (33, False, False, True),
        (34, False, True, True),
        (50, True, True, True),
    ],
)
def test_umbrales_en_respuesta_web(n: int, ema50_ok: bool, macd_ok: bool, vol_ok: bool) -> None:
    status, payload = _request(n, bars=n, min_bars=1)
    assert status == 200 and payload["ok"] is True
    by_key = {c["key"]: c for c in payload["indicators"]["cards"]}
    assert by_key["ema50"]["available"] is ema50_ok
    assert by_key["macd"]["available"] is macd_ok
    assert by_key["volatility_20d"]["available"] is vol_ok
    for key in ("ema50", "macd", "volatility_20d"):
        if not by_key[key]["available"]:
            assert by_key[key]["display"] == "no disponible"
            assert by_key[key]["reason"]


def test_error_del_servidor_no_devuelve_indicadores_inventados() -> None:
    body = _body(20, bars=20, min_bars=1)
    body["symbol"] = "BAD SYMBOL"  # simbolo invalido -> 422 de validacion, sin indicadores
    status, payload = build_report_payload(json.dumps(body).encode("utf-8"))
    assert status == 422
    assert payload["ok"] is False
    assert "indicators" not in payload or payload.get("indicators") is None


class _StaticHTMLCheck(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags_by_id: dict[str, tuple[str, dict[str, str | None]]] = {}
        self.indicators_nav_attrs: dict[str, str | None] | None = None
        self.indicators_nav_inner = ""
        self._in_nav_ind = False
        self.soon_items_with_indicators_text: list[str] = []
        self._stack: list[tuple[str, dict[str, str | None]]] = []
        self.texts_by_id: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = dict(attrs)
        self._stack.append((tag, ad))
        if ad.get("id"):
            self.tags_by_id[str(ad["id"])] = (tag, ad)
        if ad.get("id") == "nav-indicators":
            self.indicators_nav_attrs = ad
            self._in_nav_ind = True
        classes = (ad.get("class") or "").split()
        if "soon" in classes:
            self.soon_items_with_indicators_text.append("")  # marcador de bloque soon

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._in_nav_ind:
            self._in_nav_ind = False
        for idx in range(len(self._stack) - 1, -1, -1):
            if self._stack[idx][0] == tag:
                del self._stack[idx:]
                break

    def handle_data(self, data: str) -> None:
        if self._in_nav_ind:
            self.indicators_nav_inner += data
        for _, ad in self._stack:
            if ad.get("id") and ad["id"].startswith("ind-value-"):
                key = str(ad["id"])
                self.texts_by_id[key] = self.texts_by_id.get(key, "") + data


def test_index_html_activa_indicadores_y_expone_controles_y_paneles() -> None:
    html = (Path(web_mod._STATIC_DIR) / "index.html").read_text(encoding="utf-8")
    parser = _StaticHTMLCheck()
    parser.feed(html)

    nav = parser.indicators_nav_attrs
    assert nav is not None
    assert "soon" not in (nav.get("class") or "").split()
    assert nav.get("aria-disabled") is None
    assert nav.get("href") == "#indicadores"
    assert "pronto" not in parser.indicators_nav_inner.lower()

    # Toggles EMA/SMA sobre el grafico de precio, marcados por defecto.
    for tid in ("toggle-ema20", "toggle-ema50", "toggle-sma20"):
        tag, attrs = parser.tags_by_id[tid]
        assert tag == "input"
        assert attrs.get("type") == "checkbox"
        assert "checked" in attrs

    # Seccion, 6 tarjetas con texto inicial exacto, paneles RSI y MACD, tabla de formulas.
    assert "indicadores" in parser.tags_by_id
    assert "rsi-chart" in parser.tags_by_id
    assert "macd-chart" in parser.tags_by_id
    assert "formula" in html.lower()
    assert "inicializacion" in html.lower()
    for key in ("ema20", "ema50", "sma20", "rsi14", "macd", "volatility_20d"):
        assert parser.texts_by_id[f"ind-value-{key}"].strip() == "no disponible"


def test_css_honra_hidden_en_paneles_de_indicadores() -> None:
    css = (Path(web_mod._STATIC_DIR) / "app.css").read_text(encoding="utf-8")
    assert "[hidden]" in css
    assert ".indicator-svg[hidden]" in css
    assert ".indicator-empty[hidden]" in css
    # Sin CDN ni fuentes externas.
    assert "http://" not in css and "https://" not in css


def test_js_es_consumidor_puro_del_dto_sin_formulas_de_indicadores() -> None:
    js = (Path(web_mod._STATIC_DIR) / "app.js").read_text(encoding="utf-8")

    # Funciones de calculo del dominio NO aparecen implementadas en JS.
    for forbidden in (
        "avg_gain",
        "avg_loss",
        "macd_series",
        "ema_series",
        "rsi_series",
        "0.5 *",
        "Math.sqrt",
        "sample_std",
        "simple_returns",
        "Wilder(",
    ):
        assert forbidden not in js, f"posible recalculo en frontend: {forbidden}"

    # Usa los campos ya formateados del DTO del backend y la cadena exacta del contrato.
    assert '"no disponible"' in js
    assert "card.display" in js
    assert "build_indicators" not in js
    # Solo consulta los overlays habilitados y disponibles del DTO.
    assert "dto.available" in js and "dto.series" in js


def test_http_report_csv_incluye_fakeout() -> None:
    # Respuesta HTTP /api/report incluye un evento fakeout (DET-14).
    # 25 barras: swings HIGH en i=5 (100) e i=15 (100.05), resto high=60, low=10, close=50.
    # Nivel equal HIGH ref=100 confirmado en idx 20. Barra 21: high=101 (>100.1), close=50 (<=100.1) => fakeout up.
    lines = ["open_time_utc,open,high,low,close,volume"]
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    for i in range(25):
        day = (start + timedelta(days=i)).date().isoformat()
        if i == 5:
            high = 100.0
        elif i == 15:
            high = 100.05
        else:
            high = 60.0
        low = 10.0
        close = 50.0
        if i == 21:
            high = 101.0
            close = 50.0
        lines.append(f"{day},15,{high},{low},{close},100")
    csv_text = "\n".join(lines) + "\n"

    body = {
        "source": "csv",
        "csv_text": csv_text,
        "symbol": "BTCUSDT",
        "currency": "USD",
        "bars": 25,
        "min_bars": 1,
        "stale_after_days": 5000,
    }
    server = create_server(host="127.0.0.1", port=0, clock=_FixedClock(datetime(2024, 2, 1, tzinfo=timezone.utc)))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        raw = json.dumps(body).encode("utf-8")
        conn.request("POST", "/api/report", body=raw, headers={"Content-Type": "application/json", "Host": f"127.0.0.1:{port}"})
        resp = conn.getresponse()
        payload = json.loads(resp.read().decode("utf-8"))
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert resp.status == 200
    assert payload["ok"] is True
    ind = payload["indicators"]
    assert ind["available"] is True
    assert len(ind["fakeouts"]) >= 1
    fo = ind["fakeouts"][0]
    assert fo["level_type"] == "HIGH"
    assert fo["direction"] == "up"
    assert fo["ref_price"] == "100.0"
    assert fo["date"] == "2024-01-22"
    assert fo["wick_extreme"] == "101.0"
    assert fo["close"] == "50.0"
    assert fo["status"] == "confirmed"
    assert fo["invalidated_date"] is None
    assert "confirmed_date" not in fo


def test_http_report_binance_fake_incluye_swing_points(monkeypatch) -> None:
    # Respuesta HTTP (proveedor falso binance) incluye swing_points no vacios.
    from ami_next.application.ports.market_data_provider import ProviderBar, ProviderBatch

    class _FakeBinance:
        def __init__(self, **kw: Any) -> None:
            pass

        @property
        def provider_id(self) -> str:
            return "binance_spot"

        def fetch_candles(self, request: Any) -> ProviderBatch:
            start = datetime(2024, 1, 1, tzinfo=timezone.utc)
            bars: list[ProviderBar] = []
            for i in range(request.limit):
                day = start + timedelta(days=i)
                high = 100.0 if i == 20 else 60.0
                low = 1.0 if i == 60 else 10.0
                bars.append(
                    ProviderBar(
                        open_time_utc=day,
                        close_time_utc=day + timedelta(days=1),
                        open=__import__("decimal").Decimal("15"),
                        high=__import__("decimal").Decimal(str(high)),
                        low=__import__("decimal").Decimal(str(low)),
                        close=__import__("decimal").Decimal("50"),
                        volume=__import__("decimal").Decimal("100"),
                    )
                )
            return ProviderBatch(
                provider_id="binance_spot",
                license="binance-terms",
                source_type="observed",
                is_simulated=False,
                symbol=request.symbol,
                interval="1d",
                bars=tuple(bars),
                fetched_at_utc=datetime(2024, 6, 1, tzinfo=timezone.utc),
            )

    monkeypatch.setattr(web_mod, "BinanceMarketDataProvider", _FakeBinance)
    server = create_server(host="127.0.0.1", port=0, clock=_FixedClock(datetime(2024, 6, 1, tzinfo=timezone.utc)))
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        body = {
            "source": "binance",
            "symbol": "BTCUSDT",
            "currency": "USD",
            "bars": 120,
            "min_bars": 100,
            "stale_after_days": 3650,
        }
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        raw = json.dumps(body).encode("utf-8")
        conn.request(
            "POST",
            "/api/report",
            body=raw,
            headers={"Content-Type": "application/json", "Host": f"127.0.0.1:{port}"},
        )
        resp = conn.getresponse()
        payload = json.loads(resp.read().decode("utf-8"))
        conn.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert resp.status == 200
    assert payload["ok"] is True
    ind = payload["indicators"]
    assert ind["available"] is True
    assert ind["n_bars"] == 120
    assert len(ind["swing_points"]) >= 2
    p0 = ind["swing_points"][0]
    assert p0["type"] == "HIGH"
    assert p0["price"] == "100.0"
    assert "date" in p0 and "confirmed_date" in p0

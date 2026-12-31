"""Servidor local de la primera pantalla de AMI NEXT (F2).

Solo stdlib. Escucha unicamente en 127.0.0.1. No persiste datos ni usa red
externa. El CSV se procesa en memoria con CsvMarketDataProvider y
MarketDataEngine. La fuente Binance se consulta solo cuando se solicita por API.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from datetime import timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import urlsplit

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import ProviderError
from ami_next.application.services.indicators_service import (
    build_indicators_payload,
)
from ami_next.application.services.market_data_engine import (
    EngineConfig,
    EngineResult,
    IntervalSpec,
    MarketDataEngine,
)
from ami_next.domain.errors import DomainError
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog
from ami_next.infrastructure.clock.system_clock import SystemClock
from ami_next.infrastructure.providers.binance_market_data_provider import (
    BinanceMarketDataProvider,
)
from ami_next.infrastructure.providers.csv_market_data_provider import (
    CsvMarketDataProvider,
)

_INTERVAL = "1d"
_DURATION = timedelta(days=1)
_CONTRACT_VERSION = "0.1.0"
_DEFAULT_PREVIEW_TTL_SECONDS = 21600
_DEFAULT_LICENSE = "unknown"
_MAX_CSV_BYTES = 2_000_000
_MAX_BODY_BYTES = _MAX_CSV_BYTES + 65_536
_STATIC_DIR = Path(__file__).resolve().parent / "static"
_DEFAULT_BINANCE_BASE_URL = "https://api.binance.com"
_ALLOWED_BINANCE_SYMBOLS = (
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "XRPUSDT",
)
# Binance klines max limit is 1000; engine requests bars+1, so max bars = 999.
_MAX_BINANCE_BARS = 999

_ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]"}


class _RequestError(ValueError):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@dataclass(frozen=True, slots=True)
class _ReportRequest:
    source: str
    symbol: str
    currency: str
    bars: int
    min_bars: int
    stale_after_days: float
    csv_text: str | None = None
    license: str = _DEFAULT_LICENSE


def _host_allowed(host_header: str | None) -> bool:
    if not host_header:
        return False
    raw = host_header.strip().lower()
    if raw.startswith("["):
        # [::1]:8000
        if "]" not in raw:
            return False
        host = raw[: raw.index("]") + 1]
    else:
        host = raw.rsplit(":", 1)[0] if ":" in raw else raw
    return host in _ALLOWED_HOSTS


def _expect_str(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise _RequestError(400, f"El campo '{field}' es obligatorio.")
    return value.strip()


def _expect_int(data: dict[str, Any], field: str) -> int:
    value = data.get(field)
    if type(value) is not int:
        raise _RequestError(400, f"El campo '{field}' debe ser un entero.")
    return value


def _expect_number(data: dict[str, Any], field: str) -> float:
    value = data.get(field)
    if type(value) not in (int, float) or type(value) is bool:
        raise _RequestError(400, f"El campo '{field}' debe ser un numero.")
    number = float(value)
    if not math.isfinite(number):
        raise _RequestError(400, f"El campo '{field}' debe ser un numero finito.")
    return number


def _parse_report_request(body: bytes) -> _ReportRequest:
    if len(body) > _MAX_BODY_BYTES:
        raise _RequestError(
            413,
            f"Solicitud demasiado grande (maximo {_MAX_BODY_BYTES} bytes).",
        )
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _RequestError(400, "El cuerpo debe ser JSON UTF-8 valido.") from exc
    if not isinstance(data, dict):
        raise _RequestError(400, "El cuerpo debe ser un objeto JSON.")

    source = data.get("source", "csv")
    if not isinstance(source, str) or source not in ("csv", "binance"):
        raise _RequestError(400, "El campo 'source' debe ser 'csv' o 'binance'.")

    stale_after_days = _expect_number(data, "stale_after_days")
    if stale_after_days <= 0:
        raise _RequestError(400, "El campo 'stale_after_days' debe ser > 0.")

    symbol = _expect_str(data, "symbol")
    if source == "binance" and symbol not in _ALLOWED_BINANCE_SYMBOLS:
        raise _RequestError(
            400,
            "Simbolo no permitido para Binance. Usa: " + ", ".join(_ALLOWED_BINANCE_SYMBOLS),
        )

    bars = _expect_int(data, "bars")
    if source == "binance" and bars > _MAX_BINANCE_BARS:
        raise _RequestError(
            400,
            f"Binance permite maximo {_MAX_BINANCE_BARS} velas por consulta "
            f"(la API acepta hasta 1000 y el motor pide bars+1).",
        )

    csv_text: str | None = None
    if source == "csv":
        raw_csv = data.get("csv_text")
        if not isinstance(raw_csv, str) or not raw_csv:
            raise _RequestError(400, "El campo 'csv_text' es obligatorio.")
        csv_bytes = len(raw_csv.encode("utf-8"))
        if csv_bytes > _MAX_CSV_BYTES:
            raise _RequestError(
                413,
                f"El CSV supera el limite de {_MAX_CSV_BYTES} bytes.",
            )
        csv_text = raw_csv

    return _ReportRequest(
        source=source,
        csv_text=csv_text,
        symbol=symbol,
        currency=_expect_str(data, "currency"),
        bars=bars,
        min_bars=_expect_int(data, "min_bars"),
        stale_after_days=stale_after_days,
        license=_expect_str(data, "license") if data.get("license") else _DEFAULT_LICENSE,
    )


def _serialize_result(result: EngineResult, *, source: str, symbol: str, currency: str) -> dict[str, Any]:
    quality = result.quality
    snapshot = result.snapshot
    payload: dict[str, Any] = {
        "ok": True,
        "source": source,
        "symbol": symbol,
        "currency": currency,
        "provider_id": quality.provenance.provider,
        "source_type": quality.provenance.source_type,
        "is_simulated": quality.is_simulated,
        "fetched_at_utc": quality.provenance.fetched_at_utc.isoformat(),
        "quality_status": quality.quality_status,
        "limitations": list(quality.limitations),
        "bars_used": quality.bars_used,
        "staleness_minutes": quality.staleness_minutes,
        "gaps_detected": quality.gaps_detected,
        "duplicates_removed": quality.duplicates_removed,
        "first_day": None,
        "last_day": None,
        "last_closed_close_time_utc": None,
        "snapshot_id": None,
        "content_hash": None,
        "bars": [],
        "indicators": build_indicators_payload(
            snapshot,
            source=source,
            symbol=symbol,
            currency=currency,
            interval=snapshot.interval if snapshot is not None else _INTERVAL,
        ),
    }
    if snapshot is not None and snapshot.bars:
        payload["first_day"] = snapshot.bars[0].open_time_utc.date().isoformat()
        payload["last_day"] = snapshot.bars[-1].open_time_utc.date().isoformat()
        payload["last_closed_close_time_utc"] = snapshot.bars[-1].close_time_utc.isoformat()
        payload["snapshot_id"] = snapshot.snapshot_id
        payload["content_hash"] = snapshot.content_hash
        payload["bars"] = [
            {
                "open_time_utc": bar.open_time_utc.isoformat(),
                "close_time_utc": bar.close_time_utc.isoformat(),
                "open": format(bar.open, "f"),
                "high": format(bar.high, "f"),
                "low": format(bar.low, "f"),
                "close": format(bar.close, "f"),
                "volume": format(bar.volume, "f"),
            }
            for bar in snapshot.bars
        ]
    return payload


def _run_report(
    req: _ReportRequest,
    *,
    clock: Clock,
    binance_base_url: str = _DEFAULT_BINANCE_BASE_URL,
) -> dict[str, Any]:
    import tempfile

    tmp_path: Path | None = None
    try:
        if req.source == "csv":
            assert req.csv_text is not None
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="",
                suffix=".csv",
                delete=False,
            ) as handle:
                handle.write(req.csv_text)
                tmp_path = Path(handle.name)
            provider = CsvMarketDataProvider(
                tmp_path,
                symbol=req.symbol,
                license=req.license,
                clock=clock,
            )
        else:
            provider = BinanceMarketDataProvider(
                clock=clock,
                symbols=_ALLOWED_BINANCE_SYMBOLS,
                base_url=binance_base_url,
            )

        spec = IntervalSpec(
            interval=_INTERVAL,
            duration=_DURATION,
            min_bars=req.min_bars,
            stale_after=timedelta(days=req.stale_after_days),
            preview_ttl_seconds=_DEFAULT_PREVIEW_TTL_SECONDS,
        )
        config = EngineConfig(specs=(spec,))
        factory = SnapshotFactory(
            contract_version=_CONTRACT_VERSION,
            interval_catalog=IntervalCatalog((_INTERVAL,)),
        )
        engine = MarketDataEngine(provider, clock, factory, config)
        result = engine.build(
            req.symbol,
            _INTERVAL,
            bars=req.bars,
            currency=req.currency,
        )
        return _serialize_result(result, source=req.source, symbol=req.symbol, currency=req.currency)
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass


def build_report_payload(
    body: bytes,
    *,
    clock: Clock | None = None,
    binance_base_url: str = _DEFAULT_BINANCE_BASE_URL,
) -> tuple[int, dict[str, Any]]:
    active_clock = clock if clock is not None else SystemClock()
    try:
        request_obj = _parse_report_request(body)
    except _RequestError as exc:
        return exc.status, {"ok": False, "error": exc.message}

    try:
        payload = _run_report(request_obj, clock=active_clock, binance_base_url=binance_base_url)
        return 200, payload
    except ProviderError as exc:
        return 422, {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "error_kind": "provider",
        }
    except (DomainError, OverflowError, ValueError) as exc:
        return 422, {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "error_kind": "validation",
        }


def _safe_static_path(url_path: str) -> Path | None:
    if not url_path.startswith("/static/"):
        return None
    name = url_path.removeprefix("/static/")
    if not name or "/" in name or "\\" in name or ".." in name:
        return None
    candidate = (_STATIC_DIR / name).resolve()
    root = _STATIC_DIR.resolve()
    if root not in candidate.parents and candidate != root:
        return None
    if not candidate.is_file():
        return None
    return candidate


_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".json": "application/json; charset=utf-8",
}


class AmiNextHandler(BaseHTTPRequestHandler):
    server_version = "AmiNextLocal/0.1"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A003
        # Sin ruido por defecto; los errores siguen en stderr via handle_error.
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _reject_bad_host(self) -> bool:
        if _host_allowed(self.headers.get("Host")):
            return False
        self._send_json(400, {"ok": False, "error": "Host no permitido."})
        return True

    def do_GET(self) -> None:  # noqa: N802
        if self._reject_bad_host():
            return
        path = urlsplit(self.path).path
        if path in ("/", "/index.html"):
            index = _STATIC_DIR / "index.html"
            if not index.is_file():
                self._send_json(404, {"ok": False, "error": "No encontrado."})
                return
            body = index.read_bytes()
            self._send_bytes(200, "text/html; charset=utf-8", body)
            return

        static_path = _safe_static_path(path)
        if static_path is not None:
            content_type = _CONTENT_TYPES.get(
                static_path.suffix.lower(), "application/octet-stream"
            )
            self._send_bytes(200, content_type, static_path.read_bytes())
            return

        self._send_json(404, {"ok": False, "error": "No encontrado."})

    def do_POST(self) -> None:  # noqa: N802
        if self._reject_bad_host():
            return
        path = urlsplit(self.path).path
        if path != "/api/report":
            self._send_json(404, {"ok": False, "error": "No encontrado."})
            return

        content_length_raw = self.headers.get("Content-Length")
        if content_length_raw is None:
            self._send_json(411, {"ok": False, "error": "Falta Content-Length."})
            return
        try:
            content_length = int(content_length_raw)
        except ValueError:
            self._send_json(400, {"ok": False, "error": "Content-Length invalido."})
            return
        if content_length < 0 or content_length > _MAX_BODY_BYTES:
            self._send_json(413, {"ok": False, "error": "Solicitud demasiado grande."})
            return

        body = self.rfile.read(content_length)
        clock = getattr(self.server, "clock", None)
        binance_base_url = getattr(self.server, "binance_base_url", _DEFAULT_BINANCE_BASE_URL)
        status, payload = build_report_payload(
            body, clock=clock, binance_base_url=binance_base_url
        )
        self._send_json(status, payload)


def create_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    clock: Clock | None = None,
    binance_base_url: str = _DEFAULT_BINANCE_BASE_URL,
) -> ThreadingHTTPServer:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("El servidor solo puede enlazarse a localhost.")

    active_clock = clock if clock is not None else SystemClock()

    class _Handler(AmiNextHandler):
        pass

    server = ThreadingHTTPServer((host, port), _Handler)
    server.clock = active_clock  # type: ignore[attr-defined]
    server.binance_base_url = binance_base_url  # type: ignore[attr-defined]
    return server


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ami-next-ui",
        description="Servidor local de la pantalla de AMI NEXT (solo 127.0.0.1).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host local (127.0.0.1).")
    parser.add_argument("--port", default=8765, type=int, help="Puerto local.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        server = create_server(host=args.host, port=args.port)
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    host, port = server.server_address[:2]
    print(f"AMI NEXT UI disponible en http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

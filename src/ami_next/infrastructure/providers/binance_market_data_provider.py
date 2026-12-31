"""Adaptador Binance (spot publico) para velas diarias 1d.

Solo lectura, sin claves. Usa biblioteca estandar. El cierre se convierte a
la convencion P-17 (close_time_utc = open_time_utc + intervalo).
"""

from __future__ import annotations

import json
import socket
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib import error, parse
from urllib.request import Request, urlopen

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    MarketDataProvider,
    ProviderBatch,
    ProviderBar,
    ProviderProtocolError,
    ProviderRateLimited,
    ProviderUnavailable,
    UnsupportedRequest,
)
from ami_next.domain.values.symbol import Symbol

_DAY = timedelta(days=1)
_DEFAULT_BASE_URL = "https://api.binance.com"
_DEFAULT_TIMEOUT_SECONDS = 10.0
_MAX_LIMIT = 1000


def _to_decimal(value: Any, *, field: str, index: int) -> Decimal:
    if type(value) not in (str, int):
        raise ProviderProtocolError(
            f"kline {index}: {field} debe ser texto o entero"
        )
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ProviderProtocolError(
            f"kline {index}: {field} no es decimal valido"
        ) from exc
    if not number.is_finite():
        raise ProviderProtocolError(
            f"kline {index}: {field} no es decimal valido"
        )
    return number


def _to_ms(value: Any, *, field: str, index: int) -> int:
    if type(value) is not int:
        raise ProviderProtocolError(
            f"kline {index}: {field} debe ser entero (ms UTC)"
        )
    if value < 0:
        raise ProviderProtocolError(
            f"kline {index}: {field} debe ser >= 0"
        )
    return value


def _ms_to_utc(ms: int, *, field: str, index: int) -> datetime:
    try:
        return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    except (OverflowError, OSError, ValueError) as exc:
        raise ProviderProtocolError(
            f"kline {index}: {field} fuera de rango"
        ) from exc


class BinanceMarketDataProvider:
    """Proveedor de velas 1d publicas de Binance Spot (solo lectura)."""

    def __init__(
        self,
        *,
        clock: Clock,
        symbols: tuple[str, ...] = (
            "BTCUSDT",
            "ETHUSDT",
            "BNBUSDT",
            "SOLUSDT",
            "XRPUSDT",
        ),
        timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS,
        base_url: str = _DEFAULT_BASE_URL,
        license: str = "Binance public market data; uso sujeto a terminos de Binance",
    ) -> None:
        if type(timeout_seconds) not in (int, float):
            raise ValueError("timeout_seconds debe ser numerico")
        timeout = float(timeout_seconds)
        if timeout <= 0:
            raise ValueError("timeout_seconds debe ser > 0")
        if not base_url or not isinstance(base_url, str):
            raise ValueError("base_url debe ser texto no vacio")
        normalized = base_url.rstrip("/")
        if not (normalized.startswith("https://") or normalized.startswith("http://")):
            raise ValueError("base_url debe usar http o https")
        self._clock = clock
        self._symbols = tuple(Symbol(s).value for s in symbols)
        self._timeout_seconds = timeout
        self._base_url = normalized
        self._license = license

    @property
    def provider_id(self) -> str:
        return "binance_spot"

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        if request.symbol not in self._symbols:
            raise UnsupportedRequest(
                f"symbol no soportado: {request.symbol!r}"
            )
        if request.interval != "1d":
            raise UnsupportedRequest(
                f"interval no soportado: {request.interval!r}"
            )
        if request.limit > _MAX_LIMIT:
            raise UnsupportedRequest(
                f"limit excede maximo de Binance ({_MAX_LIMIT}): {request.limit}"
            )

        payload = self._fetch_payload(request)
        bars = self._parse_payload(payload)
        fetched_at_utc = self._clock.now_utc()
        return ProviderBatch(
            provider_id=self.provider_id,
            license=self._license,
            source_type="observed",
            is_simulated=False,
            symbol=request.symbol,
            interval=request.interval,
            bars=bars,
            fetched_at_utc=fetched_at_utc,
        )

    def _fetch_payload(self, request: CandleRequest) -> Any:
        query = parse.urlencode(
            {
                "symbol": request.symbol,
                "interval": request.interval,
                "limit": str(request.limit),
            }
        )
        url = f"{self._base_url}/api/v3/klines?{query}"
        req_obj = Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "ami-next/0.1"},
            method="GET",
        )
        try:
            with urlopen(req_obj, timeout=self._timeout_seconds) as response:
                raw = response.read()
        except error.HTTPError as exc:
            self._raise_http_error(exc)
        except error.URLError as exc:
            raise ProviderUnavailable(
                f"no se pudo conectar a Binance: {exc.reason}"
            ) from exc
        except (TimeoutError, socket.timeout) as exc:
            raise ProviderUnavailable("timeout al consultar Binance") from exc
        except OSError as exc:
            raise ProviderUnavailable(
                f"error de red al consultar Binance: {exc}"
            ) from exc

        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ProviderProtocolError(
                "respuesta JSON invalida de Binance"
            ) from exc

    def _raise_http_error(self, exc: error.HTTPError) -> None:
        status = exc.code
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")[:200]
        except Exception:
            body = ""
        if status == 429:
            retry_after = None
            header = exc.headers.get("Retry-After") if exc.headers else None
            if header:
                try:
                    retry_after = int(header)
                except ValueError:
                    retry_after = None
            raise ProviderRateLimited(
                "Binance limito la tasa de solicitudes",
                retry_after_seconds=retry_after,
            ) from exc
        if status in (418,):
            raise ProviderRateLimited(
                "Binance bloqueo temporalmente por limite de tasa",
                retry_after_seconds=None,
            ) from exc
        if 400 <= status < 500:
            detail = f" ({body})" if body else ""
            raise ProviderProtocolError(
                f"Binance rechazo la solicitud (HTTP {status}){detail}"
            ) from exc
        detail = f" ({body})" if body else ""
        raise ProviderUnavailable(
            f"Binance no disponible (HTTP {status}){detail}"
        ) from exc

    def _parse_payload(self, payload: Any) -> tuple[ProviderBar, ...]:
        if not isinstance(payload, list):
            raise ProviderProtocolError(
                "respuesta de Binance debe ser una lista de klines"
            )
        bars: list[ProviderBar] = []
        for index, item in enumerate(payload):
            if not isinstance(item, list) or len(item) < 6:
                raise ProviderProtocolError(
                    f"kline {index}: formato invalido"
                )
            open_ms = _to_ms(item[0], field="open_time", index=index)
            open_time = _ms_to_utc(open_ms, field="open_time", index=index)
            # P-17: close_time_utc = open_time_utc + intervalo
            try:
                close_time = open_time + _DAY
            except OverflowError as exc:
                raise ProviderProtocolError(
                    f"kline {index}: open_time fuera de rango soportado"
                ) from exc
            bars.append(
                ProviderBar(
                    open_time_utc=open_time,
                    close_time_utc=close_time,
                    open=_to_decimal(item[1], field="open", index=index),
                    high=_to_decimal(item[2], field="high", index=index),
                    low=_to_decimal(item[3], field="low", index=index),
                    close=_to_decimal(item[4], field="close", index=index),
                    volume=_to_decimal(item[5], field="volume", index=index),
                )
            )
        return tuple(bars)

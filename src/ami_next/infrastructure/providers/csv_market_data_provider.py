"""Adaptador CSV de velas diarias para el puerto MarketDataProvider."""

from __future__ import annotations

import csv
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ami_next.application.ports.clock import Clock
from ami_next.application.ports.market_data_provider import (
    CandleRequest,
    MarketDataProvider,
    ProviderBatch,
    ProviderBar,
    ProviderProtocolError,
    ProviderUnavailable,
    UnsupportedRequest,
)
from ami_next.domain.values.symbol import Symbol

_HEADER = ("open_time_utc", "open", "high", "low", "close", "volume")
_NUMBER_RE = re.compile(r"-?[0-9]+(?:\.[0-9]+)?\Z")
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_DAY = timedelta(days=1)


def _is_empty_row(row: list[str]) -> bool:
    return len(row) == 0 or (len(row) == 1 and row[0].strip() == "")


def _parse_decimal(value: str, *, line_no: int, column: str) -> Decimal:
    if _NUMBER_RE.fullmatch(value) is None:
        raise ProviderProtocolError(
            f"linea {line_no}: {column} no es un decimal valido"
        )
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ProviderProtocolError(
            f"linea {line_no}: {column} no es un decimal valido"
        ) from exc
    if not number.is_finite():
        raise ProviderProtocolError(
            f"linea {line_no}: {column} no es un decimal valido"
        )
    return number


def _parse_open_time(value: str, *, line_no: int) -> datetime:
    if _DATE_RE.fullmatch(value) is None:
        raise ProviderProtocolError(
            f"linea {line_no}: open_time_utc debe tener formato YYYY-MM-DD"
        )
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ProviderProtocolError(
            f"linea {line_no}: open_time_utc debe tener formato YYYY-MM-DD"
        ) from exc
    return parsed.replace(tzinfo=timezone.utc)


class CsvMarketDataProvider:
    """Proveedor de velas 1d desde un archivo CSV local."""

    def __init__(
        self,
        path: str | Path,
        *,
        symbol: str,
        license: str,
        clock: Clock,
    ) -> None:
        self._path = Path(path)
        self._symbol = Symbol(symbol).value
        self._license = license
        self._clock = clock

    @property
    def provider_id(self) -> str:
        return "csv_import"

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        if request.symbol != self._symbol:
            raise UnsupportedRequest(
                f"symbol no soportado: {request.symbol!r}"
            )
        if request.interval != "1d":
            raise UnsupportedRequest(
                f"interval no soportado: {request.interval!r}"
            )

        rows = self._read_rows()
        selected = self._select_rows(rows, request.limit)
        bars = tuple(bar for _, bar, _ in selected)
        fetched_at_utc = self._clock.now_utc()
        return ProviderBatch(
            provider_id=self.provider_id,
            license=self._license,
            source_type="imported",
            is_simulated=False,
            symbol=self._symbol,
            interval="1d",
            bars=bars,
            fetched_at_utc=fetched_at_utc,
        )

    def _read_rows(self) -> list[tuple[int, ProviderBar, datetime]]:
        try:
            with self._path.open("r", encoding="utf-8-sig", newline="") as handle:
                return self._parse_rows(handle)
        except OSError as exc:
            raise ProviderUnavailable(
                f"archivo CSV no legible: {self._path}"
            ) from exc
        except UnicodeDecodeError as exc:
            raise ProviderProtocolError(
                f"archivo CSV no es UTF-8 valido: {self._path}"
            ) from exc
        except csv.Error as exc:
            raise ProviderProtocolError(
                f"archivo CSV ilegible: {self._path}"
            ) from exc

    def _parse_rows(self, handle: object) -> list[tuple[int, ProviderBar, datetime]]:
        reader = csv.reader(handle, strict=True)  # type: ignore[arg-type]
        rows: list[tuple[int, ProviderBar, datetime]] = []
        header_seen = False

        for row in reader:
            line_no = reader.line_num
            if not header_seen:
                if _is_empty_row(row):
                    continue
                if tuple(row) != _HEADER:
                    raise ProviderProtocolError(
                        f"linea {line_no}: cabecera CSV invalida"
                    )
                header_seen = True
                continue

            if _is_empty_row(row):
                continue

            if len(row) != len(_HEADER):
                raise ProviderProtocolError(
                    f"linea {line_no}: fila mal formada"
                )

            data = dict(zip(_HEADER, row))
            open_time = _parse_open_time(data["open_time_utc"], line_no=line_no)
            try:
                close_time = open_time + _DAY
            except OverflowError as exc:
                raise ProviderProtocolError(
                    f"linea {line_no}: open_time_utc fuera de rango soportado"
                ) from exc
            bar = ProviderBar(
                open_time_utc=open_time,
                close_time_utc=close_time,
                open=_parse_decimal(data["open"], line_no=line_no, column="open"),
                high=_parse_decimal(data["high"], line_no=line_no, column="high"),
                low=_parse_decimal(data["low"], line_no=line_no, column="low"),
                close=_parse_decimal(
                    data["close"], line_no=line_no, column="close"
                ),
                volume=_parse_decimal(
                    data["volume"], line_no=line_no, column="volume"
                ),
            )
            rows.append((line_no, bar, open_time))

        if not header_seen:
            raise ProviderProtocolError("linea 1: se esperaba la cabecera CSV")

        return rows

    def _select_rows(
        self,
        rows: list[tuple[int, ProviderBar, datetime]],
        limit: int,
    ) -> list[tuple[int, ProviderBar, datetime]]:
        distinct_days: list[datetime] = []
        seen: set[datetime] = set()
        for _, _, day in rows:
            if day not in seen:
                seen.add(day)
                distinct_days.append(day)
        if len(distinct_days) > limit:
            recent = sorted(distinct_days)[-limit:]
            allowed = set(recent)
        else:
            allowed = set(distinct_days)
        return [row for row in rows if row[2] in allowed]

"""Pruebas del servicio de aplicacion de indicadores auxiliares (DTO para UI)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import pytest

from ami_next.application.ports.clock import Clock
from ami_next.application.services.indicators_service import (
    UNAVAILABLE_TEXT,
    build_indicators_payload,
    resolve_periods_per_year,
)
from ami_next.domain.errors import ValidationError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import (
    MarketSnapshot,
    derive_identity,
)
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog
from ami_next.interfaces.web import build_report_payload

D = Decimal
BASE = datetime(2024, 1, 1, 0, 0, tzinfo=timezone.utc)
CARD_KEYS = ["ema20", "ema50", "sma20", "rsi14", "macd", "volatility_20d"]


class _FixedClock(Clock):
    def __init__(self, now: datetime) -> None:
        self._now = now

    def now_utc(self) -> datetime:
        return self._now


def _candle(i: int, close: str, *, provider: str = "proveedor_prueba", currency: str = "USDT") -> Candle:
    open_time = BASE + timedelta(days=i)
    close_time = open_time + timedelta(days=1)
    c = D(close)
    o = c - D("0.5")
    h = max(o, c) + D("1.25")
    low = min(o, c) - D("1.25")
    return Candle(
        open_time_utc=open_time,
        close_time_utc=close_time,
        available_at_utc=close_time,
        open=o,
        high=h,
        low=low,
        close=c,
        volume=D("100") + D(i),
        currency=currency,
        provider=provider,
        is_simulated=False,
    )


def _snapshot(n: int, *, symbol: str = "BTCUSDT", interval: str = "1d") -> MarketSnapshot:
    bars = tuple(_candle(i, str(D("100") + D((i * 7) % 19) * D("0.5"))) for i in range(n))
    fetched_at = bars[-1].close_time_utc
    provenance = Provenance(
        source_type="imported",
        provider="proveedor_prueba",
        license="test",
        fetched_at_utc=fetched_at,
        is_simulated=False,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=len(bars),
        provenance=provenance,
        is_simulated=False,
    )
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1d",)),
    )
    as_of = fetched_at + timedelta(hours=1)
    return factory.build(
        symbol=symbol,
        interval=interval,
        bars=bars,
        provider="proveedor_prueba",
        provenance=provenance,
        quality=quality,
        as_of_utc=as_of,
        ingested_at_utc=fetched_at,
        is_simulated=False,
        metadata=None,
    )


def _cards_by_key(dto: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {c["key"]: c for c in dto["cards"]}


def test_dto_calcula_solo_con_velas_cerradas_del_snapshot() -> None:
    snap = _snapshot(60)
    dto = build_indicators_payload(snap, source="csv", symbol="BTCUSDT", currency="USDT", interval="1d")

    assert dto["available"] is True
    assert dto["snapshot_id"] == snap.snapshot_id
    assert dto["n_bars"] == 60
    assert dto["last_closed_day"] == snap.bars[-1].open_time_utc.date().isoformat()
    assert dto["periods_per_year"] == 365  # BTCUSDT en 1d -> 365
    assert dto["precision"] == "decimal"
    assert dto["unavailable_label"] == "no disponible"
    assert [c["key"] for c in dto["cards"]] == CARD_KEYS

    by_key = _cards_by_key(dto)
    for key in CARD_KEYS:
        card = by_key[key]
        assert card["available"] is True
        assert card["display"] != UNAVAILABLE_TEXT
        assert card["value"] is not None
        assert card["reason"] == ""
        assert card["n_bars"] == 60

    # Las series expuestas tienen longitud n y los puntos coinciden con value.
    for key, dto_key in (("ema20", "ema20"), ("ema50", "ema50"), ("sma20", "sma20")):
        ov = dto["overlays"][dto_key]
        assert len(ov["series"]) == 60
        assert len(ov["series_display"]) == 60
        assert ov["series"][-1] == by_key[key]["value"]
        assert all(v is not None for v in ov["series"][49:])

    assert len(dto["rsi"]["series"]) == 60
    assert dto["rsi"]["series"][:14] == [None] * 14
    assert dto["rsi"]["series"][-1] == by_key["rsi14"]["value"]

    assert len(dto["macd"]["line_series"]) == 60
    assert dto["macd"]["line_series"][:25] == [None] * 25
    assert dto["macd"]["line_series"][-1] == by_key["macd"]["value"]
    assert dto["macd"]["signal"] == by_key["macd"]["signal"]
    assert dto["macd"]["histogram"] == by_key["macd"]["histogram"]

    # DTO completamente serializable a JSON estandar (sin NaN/Infinity).
    encoded = json.dumps(dto, allow_nan=False)
    assert '"precision": "decimal"' in encoded


def test_dto_sin_snapshot_todos_no_disponible() -> None:
    dto = build_indicators_payload(None, source="csv", symbol="BTCUSDT", currency="USDT", interval="1d")

    assert dto["available"] is False
    assert dto["snapshot_id"] is None
    assert dto["n_bars"] == 0
    assert dto["last_closed_day"] is None
    assert len(dto["cards"]) == 6
    for card in dto["cards"]:
        assert card["available"] is False
        assert card["value"] is None
        assert card["display"] == "no disponible"
        assert card["reason"] == "sin snapshot de velas cerradas"
        assert card["n_bars"] == 0
    assert dto["macd"]["signal"] is None
    assert dto["macd"]["signal_display"] == UNAVAILABLE_TEXT
    assert dto["macd"]["histogram_display"] == UNAVAILABLE_TEXT
    for key in ("ema20", "ema50", "sma20"):
        assert dto["overlays"][key]["series"] == []
        assert dto["overlays"][key]["available"] is False
        assert dto["overlays"][key]["display"] == UNAVAILABLE_TEXT
    assert dto["rsi"]["series"] == []
    assert dto["rsi"]["display"] == UNAVAILABLE_TEXT
    assert dto["macd"]["line_series"] == []
    json.dumps(dto, allow_nan=False)


@pytest.mark.parametrize(
    ("n", "expected"),
    [
        (0, {"ema20": False, "ema50": False, "sma20": False, "rsi14": False, "macd": False, "volatility_20d": False}),
        (3, {"ema20": False, "ema50": False, "sma20": False, "rsi14": False, "macd": False, "volatility_20d": False}),
        (14, {"ema20": False, "ema50": False, "sma20": False, "rsi14": False, "macd": False, "volatility_20d": False}),
        (15, {"ema20": False, "ema50": False, "sma20": False, "rsi14": True, "macd": False, "volatility_20d": False}),
        (19, {"ema20": False, "ema50": False, "sma20": False, "rsi14": True, "macd": False, "volatility_20d": False}),
        (20, {"ema20": True, "ema50": False, "sma20": True, "rsi14": True, "macd": False, "volatility_20d": False}),
        (21, {"ema20": True, "ema50": False, "sma20": True, "rsi14": True, "macd": False, "volatility_20d": True}),
        (33, {"ema20": True, "ema50": False, "sma20": True, "rsi14": True, "macd": False, "volatility_20d": True}),
        (34, {"ema20": True, "ema50": False, "sma20": True, "rsi14": True, "macd": True, "volatility_20d": True}),
        (49, {"ema20": True, "ema50": False, "sma20": True, "rsi14": True, "macd": True, "volatility_20d": True}),
        (50, {"ema20": True, "ema50": True, "sma20": True, "rsi14": True, "macd": True, "volatility_20d": True}),
    ],
)
def test_disponibilidad_por_umbrales_exactos(n: int, expected: dict[str, bool]) -> None:
    snap = _snapshot(n) if n > 0 else None
    dto = build_indicators_payload(snap, source="csv", symbol="BTCUSDT", currency="USDT", interval="1d")
    by_key = _cards_by_key(dto)
    for key, exp in expected.items():
        assert by_key[key]["available"] is exp, f"n={n} {key}"
        if not exp:
            assert by_key[key]["display"] == UNAVAILABLE_TEXT
            assert by_key[key]["value"] is None
            if n == 0:
                assert by_key[key]["reason"] == "sin snapshot de velas cerradas"
            else:
                assert "requiere" in by_key[key]["reason"]


def test_no_modifica_snapshot_ni_su_hash_ni_payload_canonico() -> None:
    snap = _snapshot(80)
    hash_before = snap.content_hash
    id_before = snap.snapshot_id
    payload_before = snap.payload()
    recomputed_before = snap.recomputed_hash

    dto = build_indicators_payload(snap, source="binance", symbol="BTCUSDT", currency="USDT", interval="1d")

    assert dto["snapshot_id"] == id_before
    assert snap.content_hash == hash_before
    assert snap.snapshot_id == id_before
    assert snap.recomputed_hash == recomputed_before
    assert snap.payload() == payload_before
    assert derive_identity(snap.payload()) == (id_before, hash_before)
    assert hash_before.startswith("sha256:") and len(hash_before) == 71
    assert id_before.startswith("snap-")


def test_resolver_periodos_por_ano() -> None:
    assert resolve_periods_per_year("BTCUSDT", "1d", "binance") == 365
    assert resolve_periods_per_year("SOLUSDC", "1d", "csv") == 365
    assert resolve_periods_per_year("BTCUSDT", "1h", "binance") == 252
    assert resolve_periods_per_year("AAPL", "1d", "csv") == 252
    assert resolve_periods_per_year("btcusdt", "1d", "") == 365

    snap = _snapshot(30)
    # Intervalo no diario o simbolo no cripto usa 252 salvo override explicito.
    dto_252 = build_indicators_payload(snap, source="csv", symbol="AAPL", interval="1d")
    assert dto_252["periods_per_year"] == 252
    dto_override = build_indicators_payload(snap, source="csv", symbol="AAPL", interval="1d", periods_per_year=100)
    assert dto_override["periods_per_year"] == 100
    c_vol_252 = _cards_by_key(dto_252)["volatility_20d"]
    c_vol_100 = _cards_by_key(dto_override)["volatility_20d"]
    # Volatilidad proporcional a sqrt(ppy): ratio sqrt(100/252).
    r = D(c_vol_100["value"]) / D(c_vol_252["value"])
    expected_ratio = (D(100) / D(252)).sqrt()
    assert abs(r - expected_ratio) < D("1e-24")


def test_validaciones_del_servicio() -> None:
    with pytest.raises(ValidationError):
        build_indicators_payload("no-es-snapshot")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        build_indicators_payload(None, periods_per_year=0)
    with pytest.raises(ValidationError):
        build_indicators_payload(None, periods_per_year=True)  # type: ignore[arg-type]


def _csv_with_optional_open(open_close: str) -> tuple[str, datetime]:
    # 40 cierres entre 2024-02-01 y 2024-03-11 (cierre de la ultima: 2024-03-12T00:00Z)
    # mas una vela abierta con apertura 2024-03-12T00:00Z y cierre 2024-03-13T00:00Z.
    clock_now = datetime(2024, 3, 12, 12, 0, tzinfo=timezone.utc)
    lines = ["open_time_utc,open,high,low,close,volume"]
    start = datetime(2024, 2, 1, 0, 0, tzinfo=timezone.utc)
    for i in range(40):
        day = (start + timedelta(days=i)).date().isoformat()
        close = D("100") + D(i) * D("0.75") - D(i % 5) * D("0.3")
        op = close - D("0.4")
        hi = max(op, close) + D("2")
        lo = min(op, close) - D("2")
        lines.append(f"{day},{op},{hi},{lo},{close},1000")
    oc = D(open_close)
    oo = D("130")
    ohi = max(oo, oc) + D("1")
    olo = min(oo, oc) - D("1")
    lines.append(f"2024-03-12,{oo},{ohi},{olo},{oc},5000")
    return "\n".join(lines) + "\n", clock_now


def test_vela_abierta_de_preview_nunca_entra_en_indicadores_ni_en_hash() -> None:
    csv_a, now = _csv_with_optional_open("131")
    csv_b, _ = _csv_with_optional_open("99999")
    body_base = {
        "source": "csv",
        "symbol": "BTCUSDT",
        "currency": "USDT",
        "bars": 40,
        "min_bars": 10,
        "stale_after_days": 5,
    }
    body_a = dict(body_base, csv_text=csv_a)
    body_b = dict(body_base, csv_text=csv_b)

    status_a, pa = build_report_payload(json.dumps(body_a).encode("utf-8"), clock=_FixedClock(now))
    status_b, pb = build_report_payload(json.dumps(body_b).encode("utf-8"), clock=_FixedClock(now))

    assert status_a == 200 and status_b == 200
    assert pa["quality_status"] == "ok" and pb["quality_status"] == "ok"
    assert pa["snapshot_id"] is not None
    # Solo las 40 velas cerradas entran en snapshot y en indicadores (no la abierta 2024-03-12).
    assert pa["bars_used"] == 40
    assert len(pa["bars"]) == 40
    assert pa["last_day"] == "2024-03-11"
    assert pa["indicators"]["n_bars"] == 40
    assert pa["indicators"]["last_closed_day"] == "2024-03-11"
    # Cambiar el cierre de la vela abierta de 131 a 99999 no altera ni indicadores ni hash.
    assert pa["indicators"] == pb["indicators"]
    assert pa["snapshot_id"] == pb["snapshot_id"]
    assert pa["content_hash"] == pb["content_hash"]

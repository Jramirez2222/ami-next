"""Vectores dorados del hash canonico v1 (R-021).

Cada vector 1-6 se verifica dos veces:
(A) con la implementacion (canonical_json/content_hash/short_id)
(B) con un calculo independiente en este test (sin importar canonical)
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from ami_next.domain import canonical
from ami_next.domain.canonical import canonical_json, content_hash, short_id
from ami_next.domain.errors import CanonicalizationError, DomainError, SnapshotIntegrityError
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import compose_payload
from ami_next.domain.services.snapshot_factory import SnapshotFactory
from ami_next.domain.values.interval import IntervalCatalog

# --- calculo independiente (B): NO importa ami_next.domain.canonical ---

_HASH_PREFIX = "ami-next.content.v1"


def _hash_independiente(json_esperado: str) -> str:
    body = (_HASH_PREFIX + "\n" + json_esperado).encode("utf-8")
    return "sha256:" + hashlib.sha256(body).hexdigest()


# --- literales congelados (obtenidos una vez con la implementacion) ---

V1_JSON = '{"a":"x","b":1}'
V1_HASH = "sha256:703a7a94bc20c7e63f219af9bccf2e8f3d142d2c4f7b9b6914a6e91f8cc37607"

V2A_JSON = '{"p":"1.10"}'
V2A_HASH = "sha256:17194ff586efe1cc9726b5466aae5325eb5393293e4dfd54150254e5e1ef601b"
V2B_JSON = '{"p":"1.1"}'
V2B_HASH = "sha256:33130c1814cde41e3da6e84252971873e4f705ace674136664258275085be30f"

V3_JSON = '{"p":"100"}'
V3_HASH = "sha256:0a46157a5b7838d339ddf1a06062914ad86c3c75c941fd910cb8312bbcd0c2cc"

V4_JSON = '{"t":"2026-01-02T08:04:05.000006Z"}'
V4_HASH = "sha256:82743f7fc876bc78e8510513fa922adb3c8d77e9b1788b5795aa4a15d6a3e943"

V5_JSON = '{"z":{"a":[],"b":[1,true,null]}}'
V5_HASH = "sha256:a8719913c61831a1046fe2e4dbe4625476e5b5069d28a81aa1d2c173d8d9bdc9"

# "caf\u00e9" escrito con escape ASCII; el caracter real es U+00E9.
V6_JSON = '{"s":"caf\u00e9"}'
V6_HASH = "sha256:7307c3e1954727ac3f80a60076791e4906379829633b0ce1d2516b0ddf6eeaf6"

V7_CONTENT_HASH = "sha256:773e1c98527810ed966afc040f00c2725ca9b179eabb97758396c97ecb0d4dd8"
V7_SNAPSHOT_ID = "snap-773e1c98527810ed"


def test_hash_prefix_congelado() -> None:
    assert canonical.HASH_PREFIX == "ami-next.content.v1"


def test_vector_1_mapping_ordenado() -> None:
    valor = {"b": 1, "a": "x"}
    # (A) implementacion
    assert canonical_json(valor) == V1_JSON
    assert content_hash(valor) == V1_HASH
    # (B) calculo independiente, sin importar canonical
    assert _hash_independiente(V1_JSON) == V1_HASH
    assert _hash_independiente('{"a":"x","b":1}') == content_hash(valor)


def test_vector_2_decimal_escala_distinta() -> None:
    v2a = {"p": Decimal("1.10")}
    v2b = {"p": Decimal("1.1")}
    # (A)
    assert canonical_json(v2a) == V2A_JSON
    assert canonical_json(v2b) == V2B_JSON
    assert content_hash(v2a) == V2A_HASH
    assert content_hash(v2b) == V2B_HASH
    assert V2A_HASH != V2B_HASH
    # (B)
    assert _hash_independiente(V2A_JSON) == V2A_HASH
    assert _hash_independiente(V2B_JSON) == V2B_HASH
    assert _hash_independiente('{"p":"1.10"}') == content_hash(v2a)
    assert _hash_independiente('{"p":"1.1"}') == content_hash(v2b)


def test_vector_3_decimal_misma_representacion() -> None:
    v3a = {"p": Decimal("100")}
    v3b = {"p": Decimal("1E+2")}
    # (A) - misma representacion canonica y mismo hash (documentado en P-08)
    assert canonical_json(v3a) == V3_JSON
    assert canonical_json(v3b) == V3_JSON
    assert content_hash(v3a) == V3_HASH
    assert content_hash(v3b) == V3_HASH
    assert content_hash(v3a) == content_hash(v3b)
    # (B)
    assert _hash_independiente(V3_JSON) == V3_HASH
    assert _hash_independiente('{"p":"100"}') == content_hash(v3a)
    assert _hash_independiente('{"p":"100"}') == content_hash(v3b)


def test_vector_4_datetime_utc_con_offset() -> None:
    valor = {
        "t": datetime(2026, 1, 2, 3, 4, 5, 6, tzinfo=timezone(timedelta(hours=-5)))
    }
    # (A)
    assert canonical_json(valor) == V4_JSON
    assert content_hash(valor) == V4_HASH
    # (B)
    assert _hash_independiente(V4_JSON) == V4_HASH
    assert _hash_independiente('{"t":"2026-01-02T08:04:05.000006Z"}') == content_hash(
        valor
    )


def test_vector_5_anidado_lista_tuple_bool_none() -> None:
    valor = {"z": {"b": [1, True, None], "a": ()}}
    # (A)
    assert canonical_json(valor) == V5_JSON
    assert content_hash(valor) == V5_HASH
    # (B)
    assert _hash_independiente(V5_JSON) == V5_HASH
    assert _hash_independiente('{"z":{"a":[],"b":[1,true,null]}}') == content_hash(
        valor
    )


def test_vector_6_unicode_no_escapado() -> None:
    # La cadena contiene U+00E9 (e con tilde) escrita como escape ASCII.
    valor = {"s": "caf\u00e9"}
    # (A)
    assert canonical_json(valor) == V6_JSON
    assert content_hash(valor) == V6_HASH
    # El JSON canonico debe contener el caracter real, no la secuencia \u00e9 escapada.
    assert "\\u00e9" not in canonical_json(valor)
    assert "caf\u00e9" in canonical_json(valor)
    # (B) - JSON esperado armado a mano con el caracter real via escape \u00e9.
    json_esperado = '{"s":"caf\u00e9"}'
    assert _hash_independiente(json_esperado) == V6_HASH
    assert _hash_independiente(json_esperado) == content_hash(valor)


def _snapshot_vector_7():
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1d",)),
    )
    candle = Candle(
        open_time_utc=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
        close_time_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        available_at_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        open=Decimal("100"),
        high=Decimal("110"),
        low=Decimal("90"),
        close=Decimal("105"),
        volume=Decimal("1000"),
        currency="USDT",
        provider="golden",
        is_simulated=False,
    )
    provenance = Provenance(
        source_type="observed",
        provider="golden",
        license="CC0",
        fetched_at_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        is_simulated=False,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=1,
        provenance=provenance,
        is_simulated=False,
        gaps_detected=0,
        duplicates_removed=0,
        limitations=(),
    )
    return factory.build(
        symbol="BTCUSDT",
        interval="1d",
        bars=(candle,),
        provider="golden",
        provenance=provenance,
        quality=quality,
        as_of_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        ingested_at_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        is_simulated=False,
    )


def test_vector_7_snapshot_completo() -> None:
    snapshot = _snapshot_vector_7()
    # (A) implementacion + literales congelados
    assert snapshot.content_hash == V7_CONTENT_HASH
    assert snapshot.snapshot_id == V7_SNAPSHOT_ID
    # relacion snapshot_id / content_hash
    assert snapshot.snapshot_id == "snap-" + snapshot.content_hash[len("sha256:") :][:16]
    assert len(snapshot.snapshot_id) == 21


# --- commit 2: NFC (R-021) ---


def test_nfc_rechaza_cadena_descompuesta_como_valor() -> None:
    # "cafe" + U+0301 (combining acute accent) = forma descompuesta
    valor = {"s": "cafe\u0301"}
    with pytest.raises(CanonicalizationError, match="NFC"):
        canonical_json(valor)


def test_nfc_rechaza_cadena_descompuesta_como_clave() -> None:
    valor = {"cafe\u0301": "valor"}
    with pytest.raises(CanonicalizationError, match="NFC"):
        canonical_json(valor)


def test_nfc_acepta_compuesta_y_hash_igual_vector_6() -> None:
    valor = {"s": "caf\u00e9"}
    assert canonical_json(valor) == V6_JSON
    assert content_hash(valor) == V6_HASH


def test_nfc_acepta_ascii_y_cadena_vacia() -> None:
    assert canonical_json({"a": "ASCII_only-123", "b": ""}) == '{"a":"ASCII_only-123","b":""}'


def test_surrogate_suelto_sigue_dando_error_de_codificacion() -> None:
    # U+D800 es un surrogate suelto: no codificable en UTF-8.
    valor = {"s": "bad\ud800"}
    with pytest.raises(CanonicalizationError, match="UTF-8"):
        canonical_json(valor)


def test_nfc_metadata_no_nfc_rechazada_por_snapshot_factory() -> None:
    factory = SnapshotFactory(
        contract_version="0.1.0",
        interval_catalog=IntervalCatalog(("1d",)),
    )
    candle = Candle(
        open_time_utc=datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
        close_time_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        available_at_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        open=Decimal("100"),
        high=Decimal("110"),
        low=Decimal("90"),
        close=Decimal("105"),
        volume=Decimal("1000"),
        currency="USDT",
        provider="golden",
        is_simulated=False,
    )
    provenance = Provenance(
        source_type="observed",
        provider="golden",
        license="CC0",
        fetched_at_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
        is_simulated=False,
    )
    quality = QualityReport(
        quality_status="ok",
        staleness_minutes=0,
        bars_used=1,
        provenance=provenance,
        is_simulated=False,
        gaps_detected=0,
        duplicates_removed=0,
        limitations=(),
    )
    with pytest.raises(DomainError) as exc_info:
        factory.build(
            symbol="BTCUSDT",
            interval="1d",
            bars=(candle,),
            provider="golden",
            provenance=provenance,
            quality=quality,
            as_of_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
            ingested_at_utc=datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc),
            is_simulated=False,
            metadata={"note": "cafe\u0301"},
        )
    assert isinstance(exc_info.value, CanonicalizationError)
    assert "NFC" in str(exc_info.value)


def test_nfc_rehydrate_payload_no_nfc_lanza_snapshot_integrity_error() -> None:
    snapshot = _snapshot_vector_7()
    payload = compose_payload(
        symbol=snapshot.symbol,
        interval=snapshot.interval,
        bars=snapshot.bars,
        provider=snapshot.provider,
        provenance=snapshot.provenance,
        quality=snapshot.quality,
        market_ts_utc=snapshot.market_ts_utc,
        ingested_at_utc=snapshot.ingested_at_utc,
        as_of_utc=snapshot.as_of_utc,
        is_simulated=snapshot.is_simulated,
        contract_version=snapshot.contract_version,
        metadata=snapshot.metadata,
    )
    # Alteracion manual: se inserta cadena no NFC en metadata.
    payload_malo = dict(payload)
    payload_malo["metadata"] = {"note": "cafe\u0301"}

    with pytest.raises(SnapshotIntegrityError, match="identidad canonica"):
        SnapshotFactory.rehydrate(
            payload_malo,
            snapshot_id=snapshot.snapshot_id,
            content_hash=snapshot.content_hash,
        )

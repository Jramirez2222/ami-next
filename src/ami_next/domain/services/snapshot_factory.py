"""SnapshotFactory (CMP-34): constructor unico de MarketSnapshot (D-014).

Funcion pura: no accede a reloj, red, disco ni variables de entorno. No repara
datos: si algo no cumple las reglas, falla.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable, Mapping

from ami_next.domain import canonical
from ami_next.domain.errors import (
    CanonicalizationError,
    InsufficientQuality,
    NoData,
    SnapshotIntegrityError,
    SnapshotValidationError,
    ValidationError,
)
from ami_next.domain.freeze import deep_freeze
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.open_candle import OpenCandle
from ami_next.domain.models.preview import (
    MarketPreview,
    compose_preview_payload,
    derive_preview_id,
)
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.models.snapshot import (
    MarketSnapshot,
    compose_payload,
    derive_identity,
    is_valid_contract_version,
)
from ami_next.domain.temporal import require_utc
from ami_next.domain.values.interval import Interval, IntervalCatalog

_CANONICAL_DATETIME_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"
_CANONICAL_DATETIME_PATTERN = re.compile(
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z"
)
_PAYLOAD_KEYS = (
    "symbol",
    "interval",
    "bars",
    "provider",
    "provenance",
    "quality",
    "market_ts_utc",
    "ingested_at_utc",
    "as_of_utc",
    "is_simulated",
    "contract_version",
    "metadata",
)
_CANDLE_KEYS = (
    "open_time_utc",
    "close_time_utc",
    "available_at_utc",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "currency",
    "provider",
    "is_simulated",
)
_PROVENANCE_KEYS = (
    "source_type",
    "provider",
    "license",
    "fetched_at_utc",
    "is_simulated",
)
_QUALITY_KEYS = (
    "quality_status",
    "staleness_minutes",
    "bars_used",
    "provenance",
    "is_simulated",
    "gaps_detected",
    "duplicates_removed",
    "limitations",
)


def _require_exact_keys(
    value: Any, expected_keys: tuple[str, ...], field: str
) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise SnapshotIntegrityError(f"{field}: se exige Mapping")
    if len(value) != len(expected_keys) or any(
        key not in value for key in expected_keys
    ):
        raise SnapshotIntegrityError(
            f"{field}: las claves no coinciden con el contrato"
        )
    return value


def _parse_payload_datetime(value: Any, field: str) -> datetime:
    if type(value) is not str or _CANONICAL_DATETIME_PATTERN.fullmatch(value) is None:
        raise SnapshotIntegrityError(
            f"{field}: datetime fuera del formato canonico"
        )
    try:
        parsed = datetime.strptime(value, _CANONICAL_DATETIME_FORMAT)
    except ValueError as exc:
        raise SnapshotIntegrityError(
            f"{field}: datetime canonico invalido"
        ) from exc
    return parsed.replace(tzinfo=timezone.utc)


def _parse_payload_decimal(value: Any, field: str) -> Decimal:
    if type(value) is not str:
        raise SnapshotIntegrityError(f"{field}: se exige str decimal exacto")
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise SnapshotIntegrityError(f"{field}: Decimal invalido") from exc
    if not number.is_finite():
        raise SnapshotIntegrityError(f"{field}: Decimal no finito")
    if format(number, "f") != value:
        raise SnapshotIntegrityError(
            f"{field}: representacion decimal no canonica"
        )
    return number


def _parse_payload_int(value: Any, field: str) -> int:
    if type(value) is not int:
        raise SnapshotIntegrityError(f"{field}: se exige int de tipo exacto")
    return value


def _parse_payload_optional_int(value: Any, field: str) -> int | None:
    if value is None:
        return None
    return _parse_payload_int(value, field)


class SnapshotFactory:
    """Unico constructor autorizado de C-02 (D-014 / G-11)."""

    def __init__(
        self, *, contract_version: str, interval_catalog: IntervalCatalog
    ) -> None:
        if not is_valid_contract_version(contract_version):
            raise SnapshotValidationError(
                "contract_version: se exige SemVer MAJOR.MINOR.PATCH"
            )
        if type(interval_catalog) is not IntervalCatalog:
            raise SnapshotValidationError(
                "interval_catalog: se exige IntervalCatalog de tipo exacto"
            )
        self._contract_version = contract_version
        self._interval_catalog = interval_catalog

    def build(
        self,
        *,
        symbol: str,
        interval: str,
        bars: Iterable[Candle],
        provider: str,
        provenance: Provenance,
        quality: QualityReport,
        as_of_utc: datetime,
        ingested_at_utc: datetime,
        is_simulated: bool,
        metadata: Mapping[str, Any] | None = None,
    ) -> MarketSnapshot:
        # 1. Materializar y comprobar elementos antes de ordenar.
        items = tuple(bars)
        if not items:
            raise NoData("bars: no puede estar vacio")
        for item in items:
            if type(item) is not Candle:
                raise SnapshotValidationError(
                    "bars: todos los elementos deben ser Candle exactos"
                )

        # 2. Intervalo: forma y pertenencia al catalogo inyectado.
        try:
            Interval.parse(interval, self._interval_catalog)
        except ValidationError as exc:
            raise SnapshotValidationError(str(exc)) from exc

        # 3. Metadata: None -> {}, Mapping -> congelada. ImmutabilityError se propaga.
        if metadata is None:
            metadata_dict: Mapping[str, Any] = {}
        elif isinstance(metadata, Mapping):
            metadata_dict = metadata
        else:
            raise SnapshotValidationError("metadata: se exige Mapping o None")
        frozen_metadata = deep_freeze(metadata_dict)

        # 3b. Tipos de entrada antes de componer o aplicar reglas cruzadas.
        if type(symbol) is not str:
            raise SnapshotValidationError("symbol: se exige str de tipo exacto")
        if type(provider) is not str:
            raise SnapshotValidationError("provider: se exige str de tipo exacto")
        if type(provenance) is not Provenance:
            raise SnapshotValidationError("provenance: se exige Provenance exacto")
        if type(quality) is not QualityReport:
            raise SnapshotValidationError("quality: se exige QualityReport exacto")
        if type(is_simulated) is not bool:
            raise SnapshotValidationError("is_simulated: se exige bool exacto")
        try:
            require_utc(as_of_utc, "as_of_utc")
            require_utc(ingested_at_utc, "ingested_at_utc")
        except ValidationError as exc:
            raise SnapshotValidationError(str(exc)) from exc

        # 4. Calidad insuficiente: error/unknown no producen snapshot oficial.
        if quality.quality_status in ("error", "unknown"):
            raise InsufficientQuality(
                "quality.quality_status no permite construir snapshot oficial"
            )

        # 5. Orden determinista por open_time_utc.
        ordered = tuple(sorted(items, key=lambda candle: candle.open_time_utc))

        # 6. El mercado cierra en la ultima vela ordenada.
        market_ts_utc = ordered[-1].close_time_utc

        # 7. Identidad derivada del payload canonico.
        payload = compose_payload(
            symbol=symbol,
            interval=interval,
            bars=ordered,
            provider=provider,
            provenance=provenance,
            quality=quality,
            market_ts_utc=market_ts_utc,
            ingested_at_utc=ingested_at_utc,
            as_of_utc=as_of_utc,
            is_simulated=is_simulated,
            contract_version=self._contract_version,
            metadata=frozen_metadata,
        )
        snapshot_id, content_hash = derive_identity(payload)

        # 8. Las demas validaciones las aplica MarketSnapshot.
        return MarketSnapshot(
            snapshot_id=snapshot_id,
            symbol=symbol,
            interval=interval,
            bars=ordered,
            provider=provider,
            provenance=provenance,
            quality=quality,
            market_ts_utc=market_ts_utc,
            ingested_at_utc=ingested_at_utc,
            as_of_utc=as_of_utc,
            is_simulated=is_simulated,
            content_hash=content_hash,
            contract_version=self._contract_version,
            metadata=frozen_metadata,
        )

    def build_preview(
        self,
        *,
        symbol: str,
        interval: str,
        open_bar: OpenCandle,
        as_of_utc: datetime,
        ttl_seconds: int,
    ) -> MarketPreview:
        # 1. Tipos de entrada antes de componer.
        if type(symbol) is not str:
            raise SnapshotValidationError("symbol: se exige str de tipo exacto")
        if type(open_bar) is not OpenCandle:
            raise SnapshotValidationError(
                "open_bar: se exige OpenCandle de tipo exacto"
            )
        if type(ttl_seconds) is not int:
            raise SnapshotValidationError("ttl_seconds: se exige int de tipo exacto")
        try:
            require_utc(as_of_utc, "as_of_utc")
        except ValidationError as exc:
            raise SnapshotValidationError(str(exc)) from exc

        # 2. Intervalo: forma y pertenencia al catalogo inyectado.
        try:
            Interval.parse(interval, self._interval_catalog)
        except ValidationError as exc:
            raise SnapshotValidationError(str(exc)) from exc

        # 3. Identidad derivada del payload canonico.
        payload = compose_preview_payload(
            symbol=symbol,
            interval=interval,
            open_bar=open_bar,
            as_of_utc=as_of_utc,
            ttl_seconds=ttl_seconds,
            is_preview=True,
        )
        preview_id = derive_preview_id(payload)

        # 4. Las demas validaciones las aplica MarketPreview.
        try:
            return MarketPreview(
                preview_id=preview_id,
                symbol=symbol,
                interval=interval,
                open_bar=open_bar,
                as_of_utc=as_of_utc,
                ttl_seconds=ttl_seconds,
                is_preview=True,
            )
        except ValidationError as exc:
            if isinstance(exc, SnapshotValidationError):
                raise
            raise SnapshotValidationError(str(exc)) from exc

    @staticmethod
    def rehydrate(
        payload: Mapping[str, Any],
        *,
        snapshot_id: str,
        content_hash: str,
    ) -> MarketSnapshot:
        """Reconstruye un snapshot historico desde su payload canonico."""
        # 1. El payload debe tener exactamente las claves de compose_payload.
        raw_payload = _require_exact_keys(payload, _PAYLOAD_KEYS, "payload")

        # 2. Identidad verificada antes de reconstruir.
        try:
            derived_hash = canonical.content_hash(raw_payload)
            derived_id = canonical.short_id(raw_payload)
        except CanonicalizationError as exc:
            raise SnapshotIntegrityError(
                "payload: no se puede recalcular la identidad canonica"
            ) from exc
        if derived_hash != content_hash:
            raise SnapshotIntegrityError(
                "payload: content_hash no coincide con el payload canonico"
            )
        if derived_id != snapshot_id:
            raise SnapshotIntegrityError(
                "payload: snapshot_id no coincide con el payload canonico"
            )

        # 3. Reconstruccion estricta de tipos.
        raw_bars = raw_payload["bars"]
        if not isinstance(raw_bars, (list, tuple)):
            raise SnapshotIntegrityError("bars: se exige lista de velas")
        bars = []
        for index, raw_bar in enumerate(raw_bars):
            bar = _require_exact_keys(raw_bar, _CANDLE_KEYS, f"bars[{index}]")
            bars.append(
                Candle(
                    open_time_utc=_parse_payload_datetime(
                        bar["open_time_utc"], f"bars[{index}].open_time_utc"
                    ),
                    close_time_utc=_parse_payload_datetime(
                        bar["close_time_utc"], f"bars[{index}].close_time_utc"
                    ),
                    available_at_utc=_parse_payload_datetime(
                        bar["available_at_utc"],
                        f"bars[{index}].available_at_utc",
                    ),
                    open=_parse_payload_decimal(
                        bar["open"], f"bars[{index}].open"
                    ),
                    high=_parse_payload_decimal(
                        bar["high"], f"bars[{index}].high"
                    ),
                    low=_parse_payload_decimal(
                        bar["low"], f"bars[{index}].low"
                    ),
                    close=_parse_payload_decimal(
                        bar["close"], f"bars[{index}].close"
                    ),
                    volume=_parse_payload_decimal(
                        bar["volume"], f"bars[{index}].volume"
                    ),
                    currency=bar["currency"],
                    provider=bar["provider"],
                    is_simulated=bar["is_simulated"],
                )
            )

        raw_provenance = _require_exact_keys(
            raw_payload["provenance"], _PROVENANCE_KEYS, "provenance"
        )
        provenance = Provenance(
            source_type=raw_provenance["source_type"],
            provider=raw_provenance["provider"],
            license=raw_provenance["license"],
            fetched_at_utc=_parse_payload_datetime(
                raw_provenance["fetched_at_utc"], "provenance.fetched_at_utc"
            ),
            is_simulated=raw_provenance["is_simulated"],
        )

        raw_quality = _require_exact_keys(
            raw_payload["quality"], _QUALITY_KEYS, "quality"
        )
        raw_quality_provenance = _require_exact_keys(
            raw_quality["provenance"], _PROVENANCE_KEYS, "quality.provenance"
        )
        quality_provenance = Provenance(
            source_type=raw_quality_provenance["source_type"],
            provider=raw_quality_provenance["provider"],
            license=raw_quality_provenance["license"],
            fetched_at_utc=_parse_payload_datetime(
                raw_quality_provenance["fetched_at_utc"],
                "quality.provenance.fetched_at_utc",
            ),
            is_simulated=raw_quality_provenance["is_simulated"],
        )
        if quality_provenance != provenance:
            raise SnapshotIntegrityError(
                "quality.provenance debe coincidir con provenance"
            )

        raw_limitations = raw_quality["limitations"]
        if not isinstance(raw_limitations, list):
            raise SnapshotIntegrityError("quality.limitations: se exige lista")
        limitations = tuple(raw_limitations)

        quality = QualityReport(
            quality_status=raw_quality["quality_status"],
            staleness_minutes=_parse_payload_int(
                raw_quality["staleness_minutes"], "quality.staleness_minutes"
            ),
            bars_used=_parse_payload_int(raw_quality["bars_used"], "quality.bars_used"),
            provenance=quality_provenance,
            is_simulated=raw_quality["is_simulated"],
            gaps_detected=_parse_payload_optional_int(
                raw_quality["gaps_detected"], "quality.gaps_detected"
            ),
            duplicates_removed=_parse_payload_optional_int(
                raw_quality["duplicates_removed"], "quality.duplicates_removed"
            ),
            limitations=limitations,
        )
        metadata = deep_freeze(raw_payload["metadata"])

        # 4. Construccion directa. D-0xx pendiente: no se valida el intervalo
        # contra catalogo porque se trata de un dato historico.
        return MarketSnapshot(
            snapshot_id=snapshot_id,
            symbol=raw_payload["symbol"],
            interval=raw_payload["interval"],
            bars=tuple(bars),
            provider=raw_payload["provider"],
            provenance=provenance,
            quality=quality,
            market_ts_utc=_parse_payload_datetime(
                raw_payload["market_ts_utc"], "market_ts_utc"
            ),
            ingested_at_utc=_parse_payload_datetime(
                raw_payload["ingested_at_utc"], "ingested_at_utc"
            ),
            as_of_utc=_parse_payload_datetime(
                raw_payload["as_of_utc"], "as_of_utc"
            ),
            is_simulated=raw_payload["is_simulated"],
            content_hash=content_hash,
            contract_version=raw_payload["contract_version"],
            metadata=metadata,
        )

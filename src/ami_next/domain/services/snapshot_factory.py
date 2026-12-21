"""SnapshotFactory (CMP-34): constructor unico de MarketSnapshot (D-014).

Funcion pura: no accede a reloj, red, disco ni variables de entorno. No repara
datos: si algo no cumple las reglas, falla.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Iterable, Mapping

from ami_next.domain.errors import SnapshotValidationError, ValidationError
from ami_next.domain.freeze import deep_freeze
from ami_next.domain.models.candle import Candle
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
            raise SnapshotValidationError("bars: no puede estar vacio")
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

        # 4. Reglas cruzadas [PROPUESTA, decision D-0xx pendiente].
        # Los tipos ya estan garantizados por el bloque 3b.
        if quality.is_simulated != is_simulated:
            raise SnapshotValidationError(
                "quality.is_simulated debe coincidir con is_simulated"
            )
        if (provenance.kind == "simulated") != (is_simulated is True):
            raise SnapshotValidationError(
                "provenance.kind simulated debe coincidir con is_simulated"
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

"""C-02 MarketSnapshot: agregado inmutable con identidad verificada.

La identidad se deriva del payload canonico; no hay campos autorreferentes.
Reglas [PROPUESTA] sujetas a R-021.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from types import MappingProxyType
from typing import Any, Mapping

from ami_next.domain import canonical
from ami_next.domain.errors import (
    LookaheadViolation,
    NoData,
    SnapshotIntegrityError,
    SnapshotNotClosed,
    SnapshotValidationError,
)
from ami_next.domain.freeze import deep_freeze, is_frozen, is_json_native
from ami_next.domain.models.candle import Candle
from ami_next.domain.models.provenance import Provenance
from ami_next.domain.models.quality import QualityReport
from ami_next.domain.temporal import require_utc
from ami_next.domain.values.interval import Interval
from ami_next.domain.values.symbol import Symbol

_SEMVER_PATTERN = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")


def is_valid_contract_version(value: Any) -> bool:
    """Indica si value es un SemVer basico MAJOR.MINOR.PATCH sin prerelease."""
    return type(value) is str and _SEMVER_PATTERN.fullmatch(value) is not None


_IDENTITY_FIELDS = (
    "snapshot_id",
    "symbol",
    "interval",
    "provider",
    "contract_version",
    "content_hash",
)


def compose_payload(
    *,
    symbol: str,
    interval: str,
    bars: tuple[Candle, ...],
    provider: str,
    provenance: Provenance,
    quality: QualityReport,
    market_ts_utc: datetime,
    ingested_at_utc: datetime,
    as_of_utc: datetime,
    is_simulated: bool,
    contract_version: str,
    metadata: Mapping[str, Any],
) -> dict[str, Any]:
    """Compone el cuerpo canonico de C-02, sin snapshot_id ni content_hash."""
    return {
        "symbol": symbol,
        "interval": interval,
        "bars": [bar.to_payload() for bar in bars],
        "provider": provider,
        "provenance": provenance.to_payload(),
        "quality": quality.to_payload(),
        "market_ts_utc": market_ts_utc,
        "ingested_at_utc": ingested_at_utc,
        "as_of_utc": as_of_utc,
        "is_simulated": is_simulated,
        "contract_version": contract_version,
        "metadata": dict(metadata),
    }


def derive_identity(payload: Mapping[str, Any]) -> tuple[str, str]:
    """Deriva (snapshot_id, content_hash) del payload canonico."""
    return canonical.short_id(payload), canonical.content_hash(payload)


@dataclass(frozen=True, slots=True, eq=False)
class MarketSnapshot:
    """Snapshot oficial basado en velas cerradas (C-02), inmutable."""

    snapshot_id: str
    symbol: str
    interval: str
    bars: tuple[Candle, ...]
    provider: str
    provenance: Provenance
    quality: QualityReport
    market_ts_utc: datetime
    ingested_at_utc: datetime
    as_of_utc: datetime
    is_simulated: bool
    content_hash: str
    contract_version: str
    metadata: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({})
    )

    def __post_init__(self) -> None:
        # 1. Campos de identidad textual.
        for name in _IDENTITY_FIELDS:
            if type(getattr(self, name)) is not str:
                raise SnapshotValidationError(
                    f"{name}: se exige str de tipo exacto"
                )

        # 2. Forma de symbol e interval (la pertenencia al catalogo es de parse).
        Symbol(self.symbol)
        Interval(self.interval)

        # 3. Bars: tuple exacta, no vacia, de Candle exactos.
        if type(self.bars) is not tuple:
            raise SnapshotValidationError("bars: se exige tuple de tipo exacto")
        if not self.bars:
            raise NoData("bars: no puede estar vacio")
        for bar in self.bars:
            if type(bar) is not Candle:
                raise SnapshotValidationError(
                    "bars: todos los elementos deben ser Candle exactos"
                )

        # 4. Tipos de procedencia y calidad.
        if type(self.provenance) is not Provenance:
            raise SnapshotValidationError("provenance: se exige Provenance exacto")
        if type(self.quality) is not QualityReport:
            raise SnapshotValidationError("quality: se exige QualityReport exacto")

        # 5. Temporalidad UTC y bool exacto.
        require_utc(self.market_ts_utc, "market_ts_utc")
        require_utc(self.ingested_at_utc, "ingested_at_utc")
        require_utc(self.as_of_utc, "as_of_utc")
        if type(self.is_simulated) is not bool:
            raise SnapshotValidationError("is_simulated: se exige bool exacto")

        # 6. Orden estrictamente creciente y sin solapamiento.
        for anterior, siguiente in zip(self.bars, self.bars[1:]):
            if not siguiente.open_time_utc > anterior.open_time_utc:
                raise SnapshotValidationError(
                    "bars: open_time_utc debe ser estrictamente creciente"
                )
            if siguiente.open_time_utc < anterior.close_time_utc:
                raise SnapshotValidationError(
                    "bars: velas solapadas en el tiempo"
                )

        # 7. Homogeneidad de proveedor, moneda y simulacion.
        primera = self.bars[0]
        for bar in self.bars:
            if bar.provider != self.provider:
                raise SnapshotValidationError(
                    "bars: provider de vela distinto al del snapshot"
                )
            if bar.currency != primera.currency:
                raise SnapshotValidationError(
                    "bars: currency heterogenea entre velas"
                )
            if bar.is_simulated != self.is_simulated:
                raise SnapshotValidationError(
                    "bars: is_simulated de vela distinto al del snapshot"
                )

        # 8. market_ts_utc debe ser el cierre de la ultima vela.
        if self.market_ts_utc != self.bars[-1].close_time_utc:
            raise SnapshotValidationError(
                "market_ts_utc debe coincidir con el cierre de la ultima vela"
            )

        # 8b. Coherencia de procedencia/calidad/simulacion (reglas cruzadas).
        if self.provenance.provider != self.provider:
            raise SnapshotValidationError(
                "provenance.provider debe coincidir con el provider del snapshot"
            )
        if self.quality.provenance != self.provenance:
            raise SnapshotValidationError(
                "quality.provenance debe coincidir con provenance"
            )
        if self.provenance.is_simulated != self.is_simulated:
            raise SnapshotValidationError(
                "provenance.is_simulated debe coincidir con is_simulated"
            )
        if self.quality.is_simulated != self.is_simulated:
            raise SnapshotValidationError(
                "quality.is_simulated debe coincidir con is_simulated"
            )
        if self.provenance.fetched_at_utc > self.ingested_at_utc:
            raise SnapshotValidationError(
                "provenance.fetched_at_utc no puede ser posterior a ingested_at_utc"
            )

        # 9. Anti-lookahead: nada posterior a as_of_utc.
        for bar in self.bars:
            if bar.close_time_utc > self.as_of_utc:
                raise SnapshotNotClosed(
                    "bars: vela cerrada despues de as_of_utc"
                )
            if bar.available_at_utc > self.as_of_utc:
                raise LookaheadViolation(
                    "bars: dato no disponible en as_of_utc (anti-lookahead)"
                )

        # 10. Ingesta posterior o igual al cierre de mercado.
        if self.ingested_at_utc < self.market_ts_utc:
            raise SnapshotValidationError(
                "ingested_at_utc no puede preceder a market_ts_utc"
            )

        # 11. SemVer basico, sin prerelease.
        if not is_valid_contract_version(self.contract_version):
            raise SnapshotValidationError(
                "contract_version: se exige SemVer MAJOR.MINOR.PATCH"
            )

        # 12. Metadata congelada en profundidad y de tipos JSON nativos.
        # Motivo: sin etiquetas de tipo, Decimal("1") y "1" colapsarian en la
        # misma serializacion canonica; metadata es libre y por eso se restringe.
        # El formato definitivo queda para R-021.
        if type(self.metadata) is not MappingProxyType:
            raise SnapshotValidationError(
                "metadata: se exige MappingProxyType de tipo exacto"
            )
        if not is_frozen(self.metadata):
            raise SnapshotValidationError(
                "metadata: debe estar congelada en profundidad"
            )
        if not is_json_native(self.metadata):
            raise SnapshotValidationError(
                "metadata: solo admite tipos JSON nativos (str, int, bool, None, tuple, MappingProxyType)"
            )

        # 12b. Copia propia: elimina cualquier alias mutable externo.
        object.__setattr__(self, "metadata", deep_freeze(self.metadata))

        # 13. Identidad derivada, siempre al final.
        derivado_id, derivado_hash = derive_identity(self.payload())
        if self.snapshot_id != derivado_id:
            raise SnapshotIntegrityError(
                f"snapshot_id no coincide con la identidad derivada: {derivado_id}"
            )
        if self.content_hash != derivado_hash:
            raise SnapshotIntegrityError(
                "content_hash no coincide con el payload canonico"
            )

    def payload(self) -> dict[str, Any]:
        return compose_payload(
            symbol=self.symbol,
            interval=self.interval,
            bars=self.bars,
            provider=self.provider,
            provenance=self.provenance,
            quality=self.quality,
            market_ts_utc=self.market_ts_utc,
            ingested_at_utc=self.ingested_at_utc,
            as_of_utc=self.as_of_utc,
            is_simulated=self.is_simulated,
            contract_version=self.contract_version,
            metadata=self.metadata,
        )

    def recomputed_hash(self) -> str:
        return canonical.content_hash(self.payload())

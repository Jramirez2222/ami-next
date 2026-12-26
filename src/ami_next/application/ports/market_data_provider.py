"""Puerto outbound MarketDataProvider (CMP-45).

Devuelve el lote de velas tal como lo entrega la fuente, sin fallback
silencioso: si la fuente falla se propaga un ProviderError y nunca se
sustituye por otra fuente ni por datos inventados. El adaptador NO decide
calidad, NO filtra velas y NO calcula si una vela esta cerrada; entrega lo
que trajo. El adaptador SI convierte el cierre de su API a la convencion
P-17 (close_time_utc = open_time_utc + intervalo) antes de construir una
ProviderBar.

[PROPUESTA, decision D-0xx pendiente]
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any, Protocol, runtime_checkable

from ami_next.domain.errors import DomainError, ValidationError
from ami_next.domain.models.provenance import PROVENANCE_SOURCE_TYPES
from ami_next.domain.temporal import require_utc
from ami_next.domain.values.interval import Interval
from ami_next.domain.values.symbol import Symbol


class ProviderError(DomainError):
    """Error base de cualquier proveedor de datos de mercado."""


class ProviderUnavailable(ProviderError):
    """Red caida, timeout o respuesta 5xx del proveedor."""


class ProviderRateLimited(ProviderError):
    """El proveedor limito la tasa; expone la espera sugerida en segundos."""

    def __init__(
        self, message: str, *, retry_after_seconds: int | None = None
    ) -> None:
        validated: int | None = None
        if retry_after_seconds is not None:
            if type(retry_after_seconds) is not int:
                raise ValidationError(
                    "retry_after_seconds: se exige int de tipo exacto o None"
                )
            if retry_after_seconds < 0:
                raise ValidationError("retry_after_seconds: debe ser >= 0")
            validated = retry_after_seconds
        super().__init__(message)
        self.retry_after_seconds = validated


class UnsupportedRequest(ProviderError):
    """El simbolo o el intervalo solicitado no esta soportado."""


class ProviderProtocolError(ProviderError):
    """La respuesta del proveedor esta malformada."""


@dataclass(frozen=True, slots=True)
class CandleRequest:
    """Solicitud de velas: valida la forma, no el limite real del proveedor."""

    symbol: str
    interval: str
    limit: int

    def __post_init__(self) -> None:
        # Solo forma de symbol/interval (Symbol/Interval); el limite exacto
        # de cada proveedor lo fija su adaptador, aqui hay un techo unico.
        Symbol(self.symbol)
        Interval(self.interval)
        if type(self.limit) is not int:
            raise ValidationError("limit: se exige int de tipo exacto")
        if not 1 <= self.limit <= 5000:
            raise ValidationError("limit: debe estar entre 1 y 5000")


@dataclass(frozen=True, slots=True)
class ProviderBar:
    """Vela cruda del proveedor con la convencion de cierre P-17.

    Precios y volumen llegan tal como los entrego la fuente; la validacion
    de calidad es del normalizador, no de este puerto.
    """

    open_time_utc: datetime
    close_time_utc: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal

    def __post_init__(self) -> None:
        require_utc(self.open_time_utc, "open_time_utc")
        require_utc(self.close_time_utc, "close_time_utc")
        if not self.open_time_utc < self.close_time_utc:
            raise ValidationError(
                "open_time_utc: debe ser anterior a close_time_utc"
            )
        # NO se valida coherencia OHLC, precios > 0 ni volumen >= 0: eso lo
        # detecta el normalizador y se reporta como calidad (documento 07,
        # seccion 1.4). Aqui solo se exige Decimal de tipo exacto y finito.
        for field in ("open", "high", "low", "close", "volume"):
            value = getattr(self, field)
            if type(value) is not Decimal:
                raise ValidationError(
                    f"{field}: se exige Decimal de tipo exacto"
                )
            if not value.is_finite():
                raise ValidationError(f"{field}: Decimal no finito")


def _require_text(value: Any, field: str) -> str:
    """Exige str de tipo exacto, no vacio y sin espacios en los extremos."""
    if type(value) is not str:
        raise ValidationError(f"{field}: se exige str de tipo exacto")
    if not value:
        raise ValidationError(f"{field}: no puede estar vacio")
    if value.strip() != value:
        raise ValidationError(f"{field}: sin espacios en los extremos")
    return value


@dataclass(frozen=True, slots=True)
class ProviderBatch:
    """Lote de velas tal como lo entrega la fuente, sin ordenar ni deduplicar."""

    provider_id: str
    license: str
    source_type: str
    is_simulated: bool
    symbol: str
    interval: str
    bars: tuple[ProviderBar, ...]
    fetched_at_utc: datetime

    def __post_init__(self) -> None:
        _require_text(self.provider_id, "provider_id")
        _require_text(self.license, "license")
        if type(self.source_type) is not str:
            raise ValidationError("source_type: se exige str de tipo exacto")
        if self.source_type not in PROVENANCE_SOURCE_TYPES:
            raise ValidationError(
                "source_type: fuera del catalogo de procedencia"
            )
        if type(self.is_simulated) is not bool:
            raise ValidationError("is_simulated: se exige bool de tipo exacto")
        if (self.source_type == "simulated") != self.is_simulated:
            raise ValidationError(
                "is_simulated: debe coincidir con source_type"
            )
        Symbol(self.symbol)
        Interval(self.interval)
        # Un lote vacio es valido: quien decide es el motor, no el puerto.
        # El orden y los duplicados se conservan tal cual llegan de la fuente.
        if type(self.bars) is not tuple:
            raise ValidationError("bars: se exige tuple de tipo exacto")
        for index, bar in enumerate(self.bars):
            if type(bar) is not ProviderBar:
                raise ValidationError(
                    f"bars[{index}]: se exige ProviderBar de tipo exacto"
                )
        require_utc(self.fetched_at_utc, "fetched_at_utc")


@runtime_checkable
class MarketDataProvider(Protocol):
    """Contrato outbound de obtencion de velas (CMP-45).

    Devuelve el lote tal como lo entrega la fuente, incluida la vela en curso
    si existe (el normalizador decide que hacer con ella). Solo lanza errores
    ProviderError: nunca inventa datos, no usa fallback a otra fuente ni
    rellena huecos. El instante fetched_at_utc lo toma de un Clock inyectado
    en el adaptador (ami_next.application.ports.clock), nunca de datetime.now.
    """

    @property
    def provider_id(self) -> str:
        """Identificador estable del proveedor."""
        ...

    def fetch_candles(self, request: CandleRequest) -> ProviderBatch:
        """Obtiene el lote para la solicitud; ver el contrato de la clase."""
        ...

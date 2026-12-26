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

from ami_next.domain.errors import DomainError, ValidationError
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

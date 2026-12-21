"""Puerto Clock: fuente de tiempo inyectada."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """Fuente de tiempo inyectada para el dominio y la aplicacion."""

    def now_utc(self) -> datetime:
        """Devuelve el instante actual como datetime con zona horaria y offset UTC.

        La implementacion del sistema vive en infrastructure/ (Paso 10); el
        dominio nunca lee reloj.
        """
        ...

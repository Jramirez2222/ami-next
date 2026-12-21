"""Reloj del sistema: implementacion de Clock para infraestructura."""

from __future__ import annotations

from datetime import datetime, timezone


class SystemClock:
    """Clock real basado en el reloj del sistema, siempre en UTC."""

    def now_utc(self) -> datetime:
        return datetime.now(timezone.utc)

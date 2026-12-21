"""Pruebas de SystemClock."""

from __future__ import annotations

from datetime import datetime, timedelta

from ami_next.application.ports.clock import Clock
from ami_next.infrastructure.clock.system_clock import SystemClock


def test_system_clock_devuelve_datetime_en_utc() -> None:
    instante = SystemClock().now_utc()

    assert isinstance(instante, datetime)
    assert instante.tzinfo is not None
    assert instante.utcoffset() == timedelta(0)


def test_system_clock_cumple_el_puerto_clock() -> None:
    assert isinstance(SystemClock(), Clock)

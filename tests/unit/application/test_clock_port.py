"""Pruebas del puerto Clock."""

from __future__ import annotations

from datetime import datetime, timezone

from ami_next.application.ports.clock import Clock


class FakeClock:
    """Reloj de prueba: vive solo en tests."""

    def __init__(self, instante: datetime) -> None:
        self._instante = instante

    def now_utc(self) -> datetime:
        return self._instante


class _SinReloj:
    pass


def test_fake_clock_cumple_el_protocolo() -> None:
    fake = FakeClock(datetime(2026, 1, 1, tzinfo=timezone.utc))

    assert isinstance(fake, Clock)


def test_objeto_sin_now_utc_no_cumple_el_protocolo() -> None:
    assert isinstance(_SinReloj(), Clock) is False


def test_fake_clock_devuelve_el_instante_utc() -> None:
    instante = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)
    fake = FakeClock(instante)

    assert fake.now_utc() is instante
    assert fake.now_utc().utcoffset().total_seconds() == 0

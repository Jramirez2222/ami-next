"""Pruebas del helper temporal require_utc."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest

from ami_next.domain.errors import ValidationError
from ami_next.domain.temporal import require_utc


class _SubclaseDatetime(datetime):
    pass


def test_acepta_utc() -> None:
    require_utc(datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc), "open_time_utc")


def test_rechaza_sin_zona_horaria() -> None:
    with pytest.raises(ValidationError, match="open_time_utc"):
        require_utc(datetime(2026, 1, 1, 12, 0), "open_time_utc")


def test_rechaza_zona_distinta_de_utc() -> None:
    with pytest.raises(ValidationError, match="close_time_utc"):
        require_utc(
            datetime(2026, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=-5))),
            "close_time_utc",
        )


def test_rechaza_subclase_de_datetime() -> None:
    with pytest.raises(ValidationError, match="available_at_utc"):
        require_utc(
            _SubclaseDatetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
            "available_at_utc",
        )


@pytest.mark.parametrize("valor", [None, "2026-01-01T00:00:00Z", 1, date(2026, 1, 1)])
def test_rechaza_tipos_no_datetime(valor: object) -> None:
    with pytest.raises(ValidationError, match="ts"):
        require_utc(valor, "ts")

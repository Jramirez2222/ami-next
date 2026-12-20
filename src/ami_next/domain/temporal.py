"""Helpers temporales del dominio: exige UTC estricto."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ami_next.domain.errors import ValidationError


def require_utc(value: Any, field: str) -> None:
    """Exige datetime de tipo exacto, con zona horaria y offset cero (UTC)."""
    if type(value) is not datetime:
        raise ValidationError(f"{field}: se exige datetime de tipo exacto")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValidationError(f"{field}: datetime sin zona horaria")
    if value.utcoffset() != timedelta(0):
        raise ValidationError(f"{field}: datetime debe estar en UTC (offset 0)")

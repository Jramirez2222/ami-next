"""Serializacion canonica y hash de contenido (R-033, propuesta sujeta a R-021)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from ami_next.domain.errors import CanonicalizationError

HASH_PREFIX = "ami-next.content.v1"


def _iso_utc(value: datetime) -> str:
    """Convierte un datetime con zona horaria a UTC con microsegundos fijos."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise CanonicalizationError("datetime sin zona horaria")
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def to_canonical(value: Any) -> Any:
    """Convierte un valor de dominio en su representacion canonica."""
    if isinstance(value, Mapping):
        for key in value:
            if type(key) is not str:
                raise CanonicalizationError(
                    f"clave no-string en mapping: {type(key).__name__}"
                )
        return {key: to_canonical(value[key]) for key in sorted(value)}
    if isinstance(value, (list, tuple)):
        return [to_canonical(item) for item in value]
    if isinstance(value, Enum):
        return to_canonical(value.value)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise CanonicalizationError("Decimal no finito")
        # Politica explicita: no se normaliza la escala. Decimal("1.10") y
        # Decimal("1.1") producen representaciones y hashes DISTINTOS.
        return format(value, "f")
    if isinstance(value, datetime):
        return _iso_utc(value)
    if isinstance(value, bool) or value is None or isinstance(value, (int, str)):
        return value
    if isinstance(value, float):
        raise CanonicalizationError("float prohibido en dominio: usar Decimal (G-13)")
    raise CanonicalizationError(f"tipo no canonico: {type(value).__name__}")


def canonical_json(value: Any) -> str:
    """Serializa un valor canonico como JSON determinista."""
    return json.dumps(
        to_canonical(value),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def content_hash(payload: Mapping[str, Any]) -> str:
    """Calcula el hash SHA-256 canonico con prefijo de dominio."""
    body = f"{HASH_PREFIX}\n{canonical_json(payload)}".encode("utf-8")
    return "sha256:" + hashlib.sha256(body).hexdigest()


def short_id(payload: Mapping[str, Any], prefix: str = "snap") -> str:
    """Deriva un identificador corto a partir del hash canonico."""
    digest = content_hash(payload).removeprefix("sha256:")
    return f"{prefix}-{digest[:16]}"

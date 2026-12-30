"""Serializacion canonica y hash de contenido (R-033, propuesta sujeta a R-021).

Formato v1 congelado (prefijo ami-next.content.v1). Cualquier cambio de
serializacion exige prefijo nuevo (v2) y nunca se recalculan hashes v1; los
snapshots v1 se siguen leyendo con el algoritmo v1. Las cadenas deben estar en
NFC. La identidad fuerte es el content_hash completo y snapshot_id son 16
caracteres hex del mismo hash. [PROPUESTA, decision D-0xx pendiente de firma].
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Mapping

from ami_next.domain.errors import CanonicalizationError
from ami_next.domain.limits import MAX_DECIMAL_CHARS, MAX_DEPTH

HASH_PREFIX = "ami-next.content.v1"


def _iso_utc(value: datetime) -> str:
    """Convierte un datetime con zona horaria a UTC con microsegundos fijos."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise CanonicalizationError("datetime sin zona horaria")
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _require_utf8_text(value: str, context: str) -> str:
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise CanonicalizationError(f"{context}: texto no codificable en UTF-8") from exc
    if unicodedata.normalize("NFC", value) != value:
        raise CanonicalizationError(f"{context}: texto no normalizado NFC")
    return value


def to_canonical(value: Any, *, _depth: int = 0) -> Any:
    """Convierte un valor de dominio en su representacion canonica."""
    if _depth > MAX_DEPTH:
        raise CanonicalizationError(
            f"profundidad maxima excedida: {MAX_DEPTH}"
        )
    if isinstance(value, Mapping):
        for key in value:
            if type(key) is not str:
                raise CanonicalizationError(
                    f"clave no-string en mapping: {type(key).__name__}"
                )
            _require_utf8_text(key, "clave")
        return {
            key: to_canonical(value[key], _depth=_depth + 1)
            for key in sorted(value)
        }
    if isinstance(value, (list, tuple)):
        return [to_canonical(item, _depth=_depth + 1) for item in value]
    if isinstance(value, Enum):
        return to_canonical(value.value, _depth=_depth + 1)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise CanonicalizationError("Decimal no finito")
        # Politica explicita: no se normaliza la escala. Decimal("1.10") y
        # Decimal("1.1") producen representaciones y hashes DISTINTOS.
        text = format(value, "f")
        if len(text) > MAX_DECIMAL_CHARS:
            raise CanonicalizationError(
                f"Decimal excede longitud maxima de {MAX_DECIMAL_CHARS} caracteres"
            )
        return text
    if isinstance(value, datetime):
        return _iso_utc(value)
    if isinstance(value, bool) or value is None or isinstance(value, int):
        return value
    if isinstance(value, str):
        return _require_utf8_text(value, "valor")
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

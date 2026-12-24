"""Errores del nucleo de dominio de AMI NEXT."""

from __future__ import annotations


class DomainError(Exception):
    """Raiz de todos los errores de dominio."""


class ValidationError(DomainError):
    """Un valor no cumple una invariante de dominio."""


class ImmutabilityError(DomainError):
    """Se intento introducir estructura mutable en un objeto de dominio."""


class CanonicalizationError(DomainError):
    """Un valor no puede serializarse de forma canonica."""


class SnapshotValidationError(ValidationError):
    """Un snapshot propuesto viola una regla de construccion."""


class NoData(SnapshotValidationError):
    """La serie de barras no contiene datos."""


class SnapshotNotClosed(SnapshotValidationError):
    """Una vela no esta cerrada respecto de as_of_utc."""


class LookaheadViolation(SnapshotValidationError):
    """Un dato no estaba disponible en as_of_utc."""


class InsufficientQuality(SnapshotValidationError):
    """La calidad del dato no permite construir snapshot oficial."""


class SnapshotIntegrityError(DomainError):
    """El hash recalculado no coincide con el almacenado."""

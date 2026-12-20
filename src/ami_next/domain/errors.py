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


class SnapshotIntegrityError(DomainError):
    """El hash recalculado no coincide con el almacenado."""

"""Puerto SnapshotRepository: almacen append-only de snapshots.

[PROPUESTA: DuplicateSnapshotError sin decision registrada]
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ami_next.domain.errors import DomainError
from ami_next.domain.models.snapshot import MarketSnapshot


class DuplicateSnapshotError(DomainError):
    """Ya existe un snapshot con el mismo snapshot_id o content_hash."""


@runtime_checkable
class SnapshotRepository(Protocol):
    """Contrato de almacen append-only para MarketSnapshot.

    No hay update ni delete a proposito: el almacen es append-only.
    """

    def add(self, snapshot: MarketSnapshot) -> None:
        """Guarda un snapshot nuevo.

        add rechaza cualquier objeto que no sea MarketSnapshot (por ejemplo MarketPreview).
        Lanza DuplicateSnapshotError si ya existe el snapshot_id o el
        content_hash. Nunca sobrescribe ni modifica lo almacenado.
        """
        ...

    def get(self, snapshot_id: str) -> MarketSnapshot | None:
        """Devuelve el snapshot o None si no existe.

        Lanza SnapshotIntegrityError si lo almacenado no coincide con su hash.
        Nunca repara en silencio.
        """
        ...

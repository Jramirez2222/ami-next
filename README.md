# AMI NEXT - F1: nucleo de dominio e inmutabilidad

Estado: [PROPUESTA / CONDICIONADO A CIERRE DE F0]. Este directorio contiene solo
el esqueleto (Paso 1 del arranque tecnico de F1). No hay logica de dominio todavia.

## Alcance de F1
Modelos inmutables (C-01..C-05), SnapshotFactory, hash canonico, persistencia
SQLite append-only minima y pruebas. Fuera de alcance: proveedores, detectores,
API, IA, frontend.

## Reglas
- domain/ es Python puro: sin sqlite3, red, disco, reloj ni variables de entorno.
- No instalar dependencias sin decision registrada (G-24).
- No persistir snapshots reales antes de cerrar R-021 (algoritmo de hash).
- Un commit por cambio coherente; git status limpio al cerrar la jornada.

## Pruebas (cuando existan)
    python -m pytest
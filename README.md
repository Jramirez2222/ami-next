# AMI NEXT (ami-next) - F1

## 1. Estado

- Estado: **[PROPUESTA / CONDICIONADO A CIERRE DE F0]**.
- Codigo en ramas locales, sin merge.
- No se persiste ningun snapshot real mientras la decision de canonizacion de hash/identidad (R-021) siga abierta.
- La capa de dominio/modelos implementada en F1 es propuesta tecnica; no habilita operacion real, broker ni trading.

## 2. Alcance de F1 y fuera de alcance

Incluido en F1 (esqueleto tecnico local):
- modelos de dominio inmutables y validaciones;
- identidad/canonizacion de payloads de snapshot/preview;
- factory pura de snapshots/previews;
- puertos minimos (Clock, SnapshotRepository);
- adaptadores minimos (SystemClock, SQLite append-only);
- pruebas unitarias, integracion de persistencia y reglas de arquitectura.

Fuera de alcance de F1:
- proveedores de mercado reales, ingestion HTTP/red;
- detectores, evidencia, escenarios, decision engine;
- API, UI/frontend, chat, workflows LLM;
- ejecucion real, broker, cuentas o dinero real.

## 3. Estructura de carpetas (real)

Arbol leido del disco (`src/` y `tests/`, sin `__pycache__`):

```text
src/
  ami_next/__init__.py
  ami_next/application/__init__.py
  ami_next/application/ports/__init__.py
  ami_next/application/ports/clock.py                      # Puerto Clock (Protocolo)
  ami_next/application/ports/snapshot_repository.py        # Puerto SnapshotRepository append-only
  ami_next/application/services/__init__.py
  ami_next/domain/__init__.py
  ami_next/domain/canonical.py                             # Canonizacion JSON + hash SHA-256 + short_id
  ami_next/domain/errors.py                                # Errores de dominio (Validation/Integrity/etc.)
  ami_next/domain/freeze.py                                # Congelacion profunda de estructuras
  ami_next/domain/models/__init__.py
  ami_next/domain/models/candle.py                         # C-01 Candle cerrada
  ami_next/domain/models/open_candle.py                    # Vela abierta para C-03
  ami_next/domain/models/preview.py                        # C-03 MarketPreview (identidad prev-)
  ami_next/domain/models/provenance.py                     # C-05 Provenance (minimo)
  ami_next/domain/models/quality.py                        # C-04 QualityReport (minimo)
  ami_next/domain/models/snapshot.py                       # C-02 MarketSnapshot (identidad snap-)
  ami_next/domain/ohlcv.py                                 # Validacion OHLCV compartida
  ami_next/domain/services/__init__.py
  ami_next/domain/services/snapshot_factory.py             # Factory pura: build/build_preview/rehydrate
  ami_next/domain/temporal.py                              # Validacion estricta de datetime UTC
  ami_next/domain/values/__init__.py
  ami_next/domain/values/interval.py                       # Interval + IntervalCatalog
  ami_next/domain/values/symbol.py                         # Symbol
  ami_next/infrastructure/__init__.py
  ami_next/infrastructure/clock/__init__.py
  ami_next/infrastructure/clock/system_clock.py            # SystemClock (unico lugar con datetime.now UTC)
  ami_next/infrastructure/persistence/__init__.py
  ami_next/infrastructure/persistence/schema.sql            # Esquema SQLite append-only
  ami_next/infrastructure/persistence/sqlite_connection.py # Apertura/conexion SQLite
  ami_next/infrastructure/persistence/sqlite_snapshot_repository.py # Repositorio SQLite append-only
  ami_next/interfaces/__init__.py

tests/
  architecture/.gitkeep
  architecture/architecture_helpers.py                     # Carga de fuentes para reglas de arquitectura
  architecture/rules.py                                    # Reglas T-27..T-34, T-X1, T-X2
  architecture/test_rules_imports.py
  architecture/test_rules_structure.py
  architecture/test_rules_todo.py
  integration/persistence/.gitkeep
  integration/persistence/test_sqlite_snapshot_repository.py
  unit/application/.gitkeep
  unit/application/test_clock_port.py
  unit/application/test_snapshot_repository_port.py
  unit/application/test_system_clock.py
  unit/domain/.gitkeep
  unit/domain/test_candle.py
  unit/domain/test_canonical.py
  unit/domain/test_freeze.py
  unit/domain/test_interval.py
  unit/domain/test_ohlcv.py
  unit/domain/test_open_candle.py
  unit/domain/test_preview.py
  unit/domain/test_provenance.py
  unit/domain/test_quality.py
  unit/domain/test_snapshot.py
  unit/domain/test_snapshot_factory.py
  unit/domain/test_symbol.py
  unit/domain/test_temporal.py
  unit/test_packaging.py
```

## 4. Modelos y contratos implementados

Todos los items son **[PROPUESTA]** salvo que una decision formal posterior los ratifique.

| Componente | Tipo | Rol | Nota |
|---|---|---|---|
| `Symbol` | value object | Simbolo de mercado validado (forma) | [PROPUESTA] |
| `Interval` / `IntervalCatalog` | value objects | Intervalo + catalogo inyectado | [PROPUESTA]; pertenencia depende de catalogo |
| `Candle` | modelo (C-01) | Vela OHLCV cerrada, inmutable | [PROPUESTA] |
| `OpenCandle` | modelo (C-03) | Vela abierta/observada para preview | [PROPUESTA] |
| `Provenance` | modelo (C-05, minimo) | Procedencia declarada | [PROPUESTA]; campos distintos de C-05 en doc 06 |
| `QualityReport` | modelo (C-04, minimo) | Calidad estructural minima | [PROPUESTA]; campos distintos de C-04 en doc 06 |
| `MarketSnapshot` | agregado (C-02) | Snapshot oficial cerrado, identidad `snap-` | [PROPUESTA] |
| `MarketPreview` | agregado (C-03) | Preview provisional, identidad `prev-` | [PROPUESTA]; no persistible como snapshot |
| `SnapshotFactory` | servicio de dominio | `build()`, `build_preview()`, `rehydrate()` | [PROPUESTA]; factory pura, sin IO/reloj |
| `Clock` | puerto | Contrato de reloj UTC | [PROPUESTA] |
| `SnapshotRepository` | puerto | Contrato append-only de snapshots | [PROPUESTA]; rechaza no-MarketSnapshot |
| `SystemClock` | adaptador | Reloj de sistema UTC | [PROPUESTA] |
| `SqliteSnapshotRepository` | adaptador | Persistencia SQLite append-only | [PROPUESTA]; sin update/delete |

Notas:
- `Provenance` y `QualityReport` son minimos estructurales de F1 y no implementan la semantica completa de C-05/C-04 del documento 06.
- `MarketPreview` no es `MarketSnapshot`, no hereda de el y no se persiste por `SnapshotRepository`.

### Convenciones

- Cierre de vela (C-01): `close_time_utc = open_time_utc + intervalo` (límite exclusivo). Una vela está cerrada cuando `close_time_utc <= ahora`. El proveedor convierte el cierre de su API sumando lo necesario.

## 5. Como ejecutar pruebas (Windows / PowerShell)

Crear entorno virtual (una vez):

```powershell
cd C:\workspace\AQM-ERP\ai-market-intelligence\ami-next
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Ejecutar pruebas (desde `ami-next`, con `.venv`):

```powershell
.\.venv\Scripts\python.exe -m pytest -q --basetemp "$env:TEMP\ami-next-pytest-codex"
```

Resultado observado (2026-12-21, local): `586 passed in 3.25s`.

## 6. Reglas de arquitectura (pruebas)

| Regla | Que verifica |
|---|---|
| T-27 | `domain/` puro: sin imports/llamadas prohibidas (IO, red, frameworks, reloj, entorno). |
| T-28 | `application/` sin infraestructura/frameworks/reloj directo prohibido. |
| T-29 | `infrastructure/` solo importa dominios/puertos permitidos (allowlist). |
| T-30 | Dataclasses de `domain/` con `frozen=True` y `slots=True`. |
| T-31 | Sin tipos mutables prohibidos en campos de modelos/values de `domain/` y sin `float`. |
| T-32 | `MarketSnapshot` y `MarketPreview` solo se construyen en `SnapshotFactory` (fuera de factory: prohibido). |
| T-33 | Sin imports experimentales. |
| T-34 | Comentarios TODO/FIXME/XXX/HACK en src/tests (salvo tests de arquitectura) deben tener referencia trazable. |
| T-X1 | `sqlite3` solo en `infrastructure/persistence/`. |
| T-X2 | Llamadas de reloj/`time.*` solo en `infrastructure/clock/system_clock.py`. |

## 7. Limitaciones conocidas

- `Decimal` no normaliza escala: `Decimal("1.10")` y `Decimal("1.1")` producen hashes distintos (politica explicita).
- `1E+2` equivale a 100 como valor, pero la forma canonica/aceptada depende de la representacion/validacion definida; no hay normalizacion de notacion cientifica.
- Sin normalizacion Unicode para textos (comparacion/forma sensible a la entrada validada).
- `deep_freeze` no detecta ciclos.
- Los triggers SQLite impiden `UPDATE/DELETE` pero no impiden `DROP TABLE`.
- Sin cadena de hashes / auditoria encadenada (reservado para F10).
- Sin medicion de cobertura automatizada (AC-F1-14 pendiente de decision sobre incorporar `pytest-cov`).

## 8. Pendiente de decision

Pendientes registrados como propuestas (etiquetas descriptivas; no numerar como D-0xx definitivos aqui). Viven en el documento de decisiones propuestas, no en el Log 20:

- canonizacion de hash e identidad (R-021 / politica de hash);
- semantica completa de Provenance (C-05) y QualityReport (C-04);
- reglas cruzadas de simulacion/procedencia en factory;
- identidad nomenclatural de C-03 (`preview_id` vs identificador derivado);
- politica de `rehydrate` respecto de catalogo de intervalos y validaciones historicas;
- catalogo definitivo de intervalos (DP-01);
- politica de versionado/contrato y migraciones (incluye esquema SQLite);
- adopcion formal de herramienta de cobertura (`pytest-cov`) y umbral de AC-F1-14;
- error de duplicado de snapshot (nombre/taxonomia definitiva).

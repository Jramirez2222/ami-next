# AMI NEXT F1 — Borrador de decisiones propuestas (P-01 a P-18)

Estado: **BORRADOR / SIN FIRMAR**. Fecha: 2026-12-24. Condicionado al cierre de F0.

Este borrador no registra nada en el Log 20, no modifica los documentos 06, 20, 28, 29, 30 ni 31, y no autoriza más código que el ya escrito. Las etiquetas P-xx son provisionales: los D-0xx definitivos los asigna el Log 20 al firmarse (no se usan D-026 a D-035, reservados a su plantilla).

## 1. Estado de F1 al 2026-12-24

| Paso | Contenido | Estado |
| --- | --- | --- |
| 1 | Esqueleto de `ami-next/` | Hecho (`ef7b242`) |
| 2 y 2b | `errors`, `freeze`, `canonical`; rechazo de claves no-string | Hecho (`083609d`, `52df76c`, `7bafb78`) |
| 3 | `Symbol`, `Interval` con catálogo inyectado | Hecho (`e5d352d`, `9194178`) |
| 4 | `Candle` (C-01) y `require_utc` | Hecho (`34d5e9f`, `4407715`) |
| 5 | `Provenance` (C-05) y `QualityReport` (C-04) | Hecho (`882202f`, `4355147`) |
| 6 | `MarketSnapshot` (C-02) con identidad verificada | Hecho (`f79e352`, `bb71ba0`) |
| 7 y 7b | `SnapshotFactory` y validación de tipos de entrada | Hecho (`2f2ef44`, `418d0e0`, `b256215`, `2e0d3db`) |
| 8 | `OpenCandle`, `MarketPreview` (C-03), `build_preview` y rechazo de previews en el repositorio | Hecho (`6d0cd71` a `fbfd39c`) |
| 9 | Puertos `Clock` y `SnapshotRepository` | Hecho (`19e9612`, `1d05711`) |
| 10 | `rehydrate`, `SystemClock` y repositorio SQLite append-only | Hecho (`4f9f0de`, `7d16b35`, `fe79715`) |
| 11 | Pruebas de arquitectura T-27 a T-34, T-X1 y T-X2 | Hecho (`d70d9ef`, `9d3fa1d`, `41c82db`) |
| 12a | `schema.sql` como dato del paquete, `build_preview` con error único, README | Hecho (hasta `f4853d5`) |
| 12b | Límites del hash canónico, `metadata` solo JSON nativo, validación del repositorio | Hecho (`b07217f`, `793b67d`, `bb7119b`, `602e8f3`) |
| 12c | Alineación de C-04 y C-05 con el contrato 06, errores con nombre y convención de cierre de vela | Hecho (`a0785de`, `64ec5b4`, `2a02ab4`, hashes de este repositorio) |
| 12d | VersionRegistry, Log 20 y Acta de F1 | Pendiente: requiere la firma de la propietaria |

Los hashes de esta tabla son los del repositorio original de AMI v1. En este repositorio (`ami-next`, rama `main`) la historia es la misma, con los mismos 37 commits en el mismo orden, pero con otros hashes; por ejemplo, el último commit (`602e8f3` en v1) es `4f7a50b` aquí.

Suite actual: **660 pruebas en verde**, comprobadas el 2026-12-24 en el repositorio nuevo.

## 2. Decisiones propuestas

| ID | Decisión propuesta | Motivo | Alternativa |
| --- | --- | --- | --- |
| P-01 | F1 alinea C-04 (`QualityReport`) y C-05 (`Provenance`) con el contrato del documento 06. `Provenance`: source_type (observed, simulated, derived, hypothesis o imported), provider, license (obligatoria), fetched_at_utc e is_simulated. `QualityReport`: los siete estados del contrato (ok, delayed, stale, insufficient, error, unknown y anomaly; ya no existe degraded), staleness_minutes, bars_used, provenance anidada, is_simulated y los opcionales gaps_detected, duplicates_removed y limitations. | La auditoría de F1 mostró que los tipos iniciales diferían del contrato. F2 produce estos informes y corregirlos antes es barato: no hay snapshots persistidos reales. | Mantener los tipos propios y registrar la desviación. |
| P-02 | `SnapshotFactory` (CMP-34) vive en `domain/services/`. | La factory es pura y G-07 prohíbe dependencias del dominio hacia infraestructura. | Mantener `engines/snapshot` como dice el documento 04. |
| P-03 | Las reglas cruzadas viven una sola vez en `MarketSnapshot`: `provenance.provider` igual al proveedor del snapshot, `quality.provenance` igual a `provenance`, `is_simulated` igual en snapshot, procedencia y calidad, y `fetched_at_utc` no posterior a `ingested_at_utc`. `Provenance` exige `source_type == "simulated"` si y solo si `is_simulated`. La factory rechaza calidad `error` y `unknown`. | Evita snapshots que se contradicen y cumple el documento 07 §2.3. | Repartir las reglas entre la factory y el snapshot. |
| P-04 | `SnapshotFactory.rehydrate` reconstruye desde el payload guardado, verifica el hash antes y no revalida el intervalo contra el catálogo. `infrastructure/` puede importar `snapshot_factory`, solo para eso (excepción de T-29). | El documento original no definía `_rebuild_snapshot`; así T-32 se mantiene. | Mover `rehydrate` a `domain/models`. |
| P-05 | `DuplicateSnapshotError` vive en `application/ports/`. | La infraestructura puede importar de `application`, pero no al revés. | Ponerla en `domain/errors.py`. |
| P-06 | `pytest` 9.2.0 como dependencia de desarrollo, en un entorno virtual dentro del repositorio. | Las pruebas lo necesitan y G-24 exige decisión para toda dependencia. | Usar solo `unittest`. |
| P-07 | Los pasos 1 a 12b se hicieron en ramas encadenadas sin merge intermedio; la historia se publicó linealizada en el repositorio `ami-next` (rama `main`, 37 commits). | Desvía §9 ("el paso n mergeado antes del n+1"). Cada paso es reversible. | Hacer merge paso a paso. |
| P-08 | Política de `Decimal`: no se normaliza la escala (`1.10` y `1.1` dan hash distinto) y `1E+2` equivale a `100`. | Prueba T-13. Sujeta a R-021; el tamaño de la representación se limita a 80 caracteres (P-15). | Normalizar la escala antes de hashear. |
| P-09 | Reglas provisionales: catálogos `PROVENANCE_KINDS` y `QUALITY_STATUSES`, formato mínimo de `Symbol`, y `IntervalCatalog` inyectado sin catálogo por defecto. | DP-01, DP-04 y F2 siguen pendientes. | Esperar a esas decisiones. |
| P-10 | Un snapshot guardado se lee aunque su intervalo ya no esté en el catálogo vigente. | Es dato histórico. | Revalidar siempre. |
| P-11 | La vela abierta de C-03 es un tipo propio, `OpenCandle`, y no un `Candle` marcado. La coherencia de precios se comparte en `ohlcv.py` (`validate_ohlcv`). | `Candle` exige `available_at >= close_time` (anti-lookahead); una vela en curso no puede cumplirlo y no debe poder entrar en un `MarketSnapshot`. | Añadir `is_preview` a `Candle` y relajar sus reglas. |
| P-12 | `MarketPreview` es una clase aparte, sin herencia de `MarketSnapshot`, con identidad `prev-` sobre un payload propio de C-03. Ventana temporal: `open_time <= as_of < close_time`. `ttl_seconds` es un entero positivo sin tabla por intervalo. `build_preview` falla siempre con `SnapshotValidationError`. | 06 declara `preview_id` y 05 declara `snapshot_id` (derivado); se sigue 06 y la auditoría 23. D-014 (aprobada) exige Snapshot y Preview separados. | Usar el prefijo `snap-` o unificar los dos tipos. |
| P-13 | El repositorio rechaza con `SnapshotValidationError` todo objeto que no sea `MarketSnapshot`, antes de escribir. | Una preview no debe persistirse como snapshot confirmado. | Una tabla o caché aparte para previews. |
| P-14 | `metadata` solo admite tipos nativos de JSON: texto, enteros, booleanos, `None`, tuplas y mapas. `Decimal`, `datetime`, `Enum`, `float` y `bytes` se rechazan. | Sin etiquetas de tipo, `Decimal("1")` y `"1"` se serializan igual y colisionan en el hash. | Etiquetas de tipo en el formato canónico (R-021). |
| P-15 | Límites del hash canónico: profundidad máxima 32 y representación decimal de hasta 80 caracteres. Ciclos, surrogates y decimales enormes terminan en errores de dominio. | Evita `RecursionError`, `UnicodeEncodeError` y cadenas gigantes. Valores provisionales hasta R-021. | Otros límites, o sin límite. |
| P-16 | Errores con nombre, subclases de `SnapshotValidationError`: `SnapshotNotClosed` (vela cerrada después de as_of), `InsufficientQuality` (calidad error o unknown), `LookaheadViolation` (dato no disponible en as_of) y `NoData` (serie vacía). | Son los rechazos que cita el documento 07 §2.3. | Un solo `SnapshotValidationError` genérico. |
| P-17 | Convención de cierre de vela: `close_time_utc` es la apertura más el intervalo (límite exclusivo, velas contiguas) y una vela está cerrada cuando `close_time_utc <= ahora`. El proveedor convierte el cierre de su API a esa convención. | Los documentos 06 y 07 se contradicen (cierre a 23:59:59 frente a apertura más intervalo; `<=` frente a `>`). | Cierre inclusivo (apertura más intervalo menos 1 ms). |
| P-18 | `rehydrate` reconstruye también snapshots históricos con calidad `error` o `unknown`, exige que la procedencia de la calidad sea igual a la del snapshot y no revalida el intervalo contra el catálogo. | Son datos ya guardados: leer no es admitir. | Aplicar siempre las reglas de construcción. |
## 3. Lo que este borrador no decide

- R-021 (algoritmo de hash definitivo): mientras siga abierta, **no se persiste ningún snapshot real**.
- DP-01 a DP-07.
- El productor de C-16 (R-005) ni la ubicación definitiva de CMP-34 (R-010).

## 4. Debilidades conocidas para R-021

- Un `Decimal` y un `str` con el mismo texto producen la misma serialización; igual un `datetime` y su texto ISO. Está contenido: los campos del snapshot tienen tipo fijo y `metadata` solo admite JSON nativo (P-14). El formato definitivo lo decide R-021.
- No hay normalización Unicode en las cadenas.
- Los exponentes positivos de `Decimal` pierden la escala original (`1E+2` pasa a `100`).
- `deep_freeze` deja pasar objetos desconocidos; el snapshot lo compensa exigiendo JSON nativo en `metadata`.
- Los triggers de SQLite no impiden `DROP TABLE`; la auditoría real y la cadena de hashes son de F10.
- La cobertura de pruebas no está medida.

## 5. Criterios de aceptación aún no cerrables

| Criterio | Motivo |
| --- | --- |
| AC-F1-01 | C-04 y C-05 alineados con el contrato 06 (P-01); falta la firma. |
| AC-F1-04 | El código cumple, pero no se cierra mientras R-021 siga abierta. |
| AC-F1-10 y AC-F1-12 | Requieren VersionRegistry y documentación actualizados (paso 12c). |
| AC-F1-11 | Cada desviación del contrato necesita una decisión registrada: P-01 a P-18 siguen sin firmar. |
| AC-F1-14 | Cobertura ≥ 90 % sin medir: exige `pytest-cov`, que necesita su propia decisión (G-24). |
| AC-F1-15 | Ramas de vida ≤ 3 días con merge squash: pendiente por P-07. |

Las condiciones C-01 a C-15 del documento de arranque siguen abiertas.

## 6. Funciones de v1 sin fase en NEXT

La auditoría de v1 encontró doce capacidades que los documentos 03, 04 y 17 no asignan a ninguna fase de NEXT. Cada una necesita una decisión: migrarla con su propia fase, retirarla o mantenerla en v1. Mientras no se decida, v1 sigue siendo el sistema que funciona.

| Función | Dónde está en v1 | Decisión (migrar a NEXT / retirar / mantener en v1) |
| --- | --- | --- |
| Backtesting y métricas | `app/backtesting` | |
| Entrenamiento y registro de modelos de ML | `app/ml` | |
| Estrategias de trading: Fibonacci, doble suelo, ruptura del día previo | `app/trading_engine` | |
| Scanner con consenso, centro de alertas, diario de señales y rendimiento | `app/scanner`, `app/alerts` | |
| Watcher en vivo: supervisor y ticks | `app/watch` | |
| Notificaciones por Telegram | `app/notifications` | |
| Chat con visión de imágenes y adjuntos | `app/chat/vision.py`, `app/chat/uploads.py`, `app/db/attachments.py` | |
| Stream WebSocket de la vela en curso | `app/api/market_stream.py`, `app/providers/binance_spot_ws.py` | |
| Motor de inversión e hipótesis publicadas | `app/investment_engine` | |
| Snapshot del libro de órdenes | `app/analysis/order_book.py` | |
| Interfaz estática (unas 11.000 líneas) | `app/static` | |
| Script suelto de alertas | `backend/vigilante.py` | |

Fuente: auditoría estática de AMI v1 del 2026-12-21. No incluye el trabajo guardado en el stash, que es lo más reciente de v1. Pendientes de añadir tras revisar el README de v1: estimación estadística (`app/stats`), importador de CSV (`app/data/csv_import.py`) y caché local de barras (`app/db/market_data.py`).

## 7. Para firmar

Cada decisión se marca como **Aprobada**, **Rechazada** o **Modificada** por la propietaria antes de pasar al Log 20.

| ID | Resolución | Fecha | Observaciones |
| --- | --- | --- | --- |
| P-01 | | | |
| P-02 | | | |
| P-03 | | | |
| P-04 | | | |
| P-05 | | | |
| P-06 | | | |
| P-07 | | | |
| P-08 | | | |
| P-09 | | | |
| P-10 | | | |
| P-11 | | | |
| P-12 | | | |
| P-13 | | | |
| P-14 | | | |
| P-15 | | | |
| P-16 | | | |
| P-17 | | | |
| P-18 | | | |

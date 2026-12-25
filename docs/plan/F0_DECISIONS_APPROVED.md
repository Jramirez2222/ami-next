# F0 — Decisiones aprobadas (AMI NEXT)
Fecha: 2026-12-23
Estado: BORRADOR FIRMABLE
Propietaria: <NOMBRE O "PENDIENTE">
Aprobador de dominio (DP-03): <NOMBRE O "PENDIENTE DE DESIGNAR">

## Decisiones de alcance y gobernanza (DP-01 a DP-07)

### DP-01 — Multitemporal
Decisión: MVP = solo diario (1d). Intradía (15m/1h/4h) diferido a F7.
Estado: APROBADO
Evidencia: 20_DECISION_LOG.md:41; 01_VISION_AND_SCOPE.md:77-88; AGENTS.md (línea base diaria/sin intradía).

### DP-02 — Contratos canónicos
Decisión: canónicos v0.1 = los 16 contratos + 2 propuestos listados en docs/ami-next/README.md:69-88. Cualquier "aprobado" adicional se cita por nombre + versión.
Estado: APROBADO
Evidencia: docs/ami-next/README.md:24-29,69-88; 20_DECISION_LOG.md:42.

### DP-03 — Aprobador de dominio
Decisión: designar a <NOMBRE O "PENDIENTE"> como aprobador formal de reglas de detectores y datasets REF.
Impacto: sin esta designación ningún detector puede cerrarse (18_ACCEPTANCE_CRITERIA.md:62-75).
Estado: PENDIENTE (firma humana requerida)
Evidencia: README.md:29-31; 20_DECISION_LOG.md:43.

### DP-04 — Ámbito de activos MVP
Decisión: MVP = cripto spot USDT (Binance público) + CSV import. Acciones/índices/FX/oro → fase posterior.
Estado: APROBADO
Evidencia: 20_DECISION_LOG.md:44; README.md:28,280-283.

### DP-05 — Fuente intradía
Decisión: diferido a F7. No bloquea F0-F6.
Estado: APROBADO
Evidencia: 20_DECISION_LOG.md:45.

### DP-06 — Reglas de detectores
Decisión: solo se cierran detectores con regla aprobada por DP-03 + datos reales + tests REF verdes. Prohibido cerrar con fixtures (D-010/D-011).
Estado: APROBADO
Evidencia: 20_DECISION_LOG.md:46; 18_ACCEPTANCE_CRITERIA.md:62-75.

### DP-07 — Stack tecnológico
Decisión: Python 3.11+, FastAPI, SQLite, arquitectura hexagonal (domain/ puro, puertos/adaptadores), monolito modular local. Sin microservicios ni colas (D-021). Sin trading real (D-022).
Estado: APROBADO
Evidencia: 20_DECISION_LOG.md:21-33,47; ami-next/README.md:1-27.

## Decisiones F1 cerradas (implementadas en commit 64ec5b4)

### F1-CANON — Canonización y content_hash
Regla: representación canónica por canonical.to_canonical() + canonical_json(): claves de mapping UTF-8 ordenadas lexicográficamente; listas/tuplas preservan orden; Enum por su valor; datetime solo timezone-aware convertido a UTC en formato fijo YYYY-MM-DDTHH:MM:SS.ffffffZ; Decimal finito como string decimal exacto sin normalizar escala (1.10 ≠ 1.1); int/bool/None/str(UTF-8) admitidos. Se rechaza float, NaN/Infinity, tipos no canónicos, claves no-string, profundidad > MAX_DEPTH, Decimal > MAX_DECIMAL_CHARS.
Hash oficial: content_hash = "sha256:" + SHA256("ami-next.content.v1\n" + canonical_json(payload)) en UTF-8.
Estado: APROBADO
Evidencia: ami-next/src/ami_next/domain/canonical.py:14-105; tests/unit/domain/test_canonical.py.

### F1-IDENT — Identidad derivada
Regla: snapshot_id = "snap-" + sha256(content_hash(payload))[:16]; preview_id = "prev-" + sha256(content_hash(payload))[:16]. SnapshotFactory es el único constructor; rehydrate() solo acepta payload + snapshot_id/content_hash que coincidan exactamente con el hash recalculado y las columnas persistidas.
Estado: APROBADO
Evidencia: ami-next/src/ami_next/domain/services/snapshot_factory.py; domain/models/snapshot.py, preview.py; infrastructure/persistence/sqlite_snapshot_repository.py:71-185.

## Decisiones F1 adicionales

### F1-D3 — Reglas cruzadas simulación/procedencia
Decisión: si is_simulated=True en snapshot/quality/candle, la procedencia no puede declararse observada real; si hay mezcla, falla o se marca mixed según regla explícita aprobada. Prohibido normalizar silenciosamente.
Estado: APROBADO

### F1-D4 — preview_id derivado
Decisión: MarketPreview usa preview_id derivado del payload canónico (prev- + hash corto), igual que snapshot usa snap-. No se asignan IDs manuales.
Estado: APROBADO

### F1-D5 — rehydrate() vs IntervalCatalog
Decisión: rehydrate() valida integridad/hash/forma canónica siempre; la pertenencia a IntervalCatalog activo se aplica solo en build/build_preview, no en rehydrate histórico, salvo migración explícita aprobada.
Estado: APROBADO

### F1-D6 — Catálogo definitivo de intervalos
Decisión: MVP F1/F2 = 1d únicamente (línea base AGENTS). 15m/1h/4h permanecen deshabilitados hasta resolución formal de DP-01/DP-05.
Estado: APROBADO (consistente con DP-01)

### F1-D7 — Versionado/migraciones
Decisión: cambios de contrato = bump SemVer + migración documentada; schema_version solo avanza por migración aprobada; sin migraciones destructivas automáticas. Cambio de contract_version requiere test de compatibilidad/rehydrate.
Estado: APROBADO

### F1-D8 — pytest-cov y umbral AC-F1-14
Decisión: APLAZADO. Adoptar pytest-cov solo tras autorización de dependencia; mientras tanto AC-F1-14 queda NO MEDIDO. Umbral propuesto para cuando se apruebe: 90% domain/ y 80% global F1.
Estado: APLAZADO

### F1-D9 — DuplicateSnapshotError
Decisión: mantener DuplicateSnapshotError como error de aplicación; incluir snapshot_id/content_hash en contexto estructurado (sin secretos); mapear a conflicto en API cuando exista interfaz.
Estado: APROBADO

## Respuestas a dudas abiertas F1

### R-021 — Hash y persistencia real de snapshot
Decisión: diferido a F2. No bloquea F1. En F2 se define formato/normalización definitiva de hash y persistencia real. Estado: ACEPTADO COMO DIFERIDO.

### Coherencia provenance.provider == snapshot.provider
Decisión: aceptar como regla de coherencia de MarketSnapshot. Estado: APROBADO.

### rehydrate() con quality_status=error/unknown
Decisión: aceptar que un payload histórico con quality_status error/unknown pueda rehidratarse, siempre que se valide estructura/identidad/hash/igualdad de provenances. Estado: APROBADO.

## Fuera de MVP (exclusión explícita)
- Order Flow institucional (no definido como motor contractual en AMI NEXT)
- Risk Engine dedicado (riesgo transversal, no motor unificado)
- Alert Engine contractual (Telegram existe en v1 como referencia, no motor NEXT)
- Sistema multiagente (dossier docs/AMI_MULTI_AI_DESIGN/ es referencia, no arquitectura activa)
- Análisis macro (no definido en AMI NEXT)
- Trading real / brokers / órdenes (prohibido por visión y AGENTS.md)

## Firma
Propietaria: ________________  Fecha: __________
Aprobador de dominio: ________  Fecha: __________

# 14 — Persistencia y auditoría · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Objetivo

Una sola fuente de verdad por entidad (P-01): sin duplicación de representaciones oficiales, sin
múltiples fuentes de verdad para la misma entidad.

## 2. Clasificación de entidades

| Entidad | Clasificación | Nota |
|---|---|---|
| `MarketSnapshot` | OFICIAL (persistida) | Inmutable; nunca se actualiza, se versiona. |
| `MarketPreview` | TEMPORAL (cache, TTL) | Reconstruible; no oficial. |
| `AnalysisContext` | OFICIAL | Inmutable tras construcción. |
| `Evidence` | OFICIAL | Append-only por snapshot. |
| `EvidencePolicy` | OFICIAL | Versionada. |
| `MarketScenario` | OFICIAL | — |
| `Decision` | OFICIAL | Append-only; una por análisis. |
| `MultiTimeframeContext` | OFICIAL | — |
| `AnalysisRunManifest` | OFICIAL | Versiones por análisis. |
| Historial de versiones | OFICIAL | Append-only. |
| Registro de auditoría | OFICIAL | Append-only. |
| Configuración | OFICIAL | Versionada. |
| Cache | TEMPORAL | TTL; reconstruible. |
| Indicadores derivados | RECONSTRUIBLE | Derivados del snapshot. |
| Escenarios derivados | RECONSTRUIBLE | Derivados del contexto. |

## 3. Almacén (D-023)

- SQLite como almacén oficial (línea base aprobada).
- Diseño de tablas en Markdown (sin ejecutar migraciones): `snapshots`, `contexts`, `evidences`,
  `policies`, `scenarios`, `decisions`, `mtf_contexts`, `manifests`, `audit_log`, `config`.
- Inmutabilidad: snapshots y decisiones no se actualizan; se crean versiones nuevas.
- Auditoría y decisiones: append-only.
- Escrituras atómicas (herencia [HECHO] `state.json` con `mkstemp` + `os.replace`).

## 4. Historial de versiones

- Qué versiones se registran por análisis: contrato, motor, reglas, detectores (C-16).
- Reconstrucción histórica: dado `analysis_id`, se recuperan snapshot, contexto, evidencias,
  escenarios, decisión y versiones; se recalcula y se compara (reproducibilidad P-06).

## 5. Auditoría de cambios

Campos mínimos del registro: quién, qué, cuándo, versión anterior, motivo, `analysis_id`,
`snapshot_id`, `policy_id` si aplica. Sólo `application/` e `infrastructure/` escriben; lectura
autorizada por rol.

## 6. Correspondencia con persistencia heredada (sólo referencia, no migración)

| AMI v1 (congelado) | AMI NEXT | Nota |
|---|---|---|
| `ami.sqlite3` (analyses/alerts) | SQLite nuevo | Sin migración en bloque (D-003). |
| `scan/state.json` | `snapshots`/`contexts` | Atómico heredado. |
| `signals/journal.jsonl` | `decisions` (append-only) | Herencia de append-only. |
| `alertas_enviadas.json` | fuera de alcance | Alertas legacy no migradas. |

## 7. Retención y purga

- Cache: TTL por intervalo; purga automática.
- Snapshots/decisiones: retención indefinida (investigación y auditoría).
- Secretos: nunca persistidos.
- Evidencias bloqueadas: se registra su estado, no su contenido como dato usable.

## 8. Pruebas, criterios de aceptación y riesgos

- Pruebas: regresión de persistencia, inmutabilidad, reconstrucción histórica.
- Criterios (mínimo 10): una fuente de verdad por entidad, inmutabilidad, append-only para
  auditoría/decisiones, escrituras atómicas, reconstrucción histórica, sin migración de AMI v1,
  cache con TTL, secretos no persistidos, tablas documentadas, versiones registradas por análisis.
- Riesgos: duplicación de representaciones, pérdida de histórico, migración accidental, schema
  drift, purga excesiva.

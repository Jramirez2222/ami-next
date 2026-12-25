# 15 — Seguridad y operación · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Gestión de secretos

- Sólo por nombre/inyección de entorno; nunca en código, logs ni respuestas de API.
- Herencia [HECHO] `docs\SECURITY.md`: secretos sólo por nombre en `.env`
  (`TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`, `MASSIVE_API_KEY`, `TWELVE_DATA_API_KEY`,
  `GEMINI_API_KEY`); valores nunca leídos ni logueados.
- Cero secretos en este expediente y en los repositorios.

## 2. Autenticación y autorización

- Diseño con roles [PROPUESTA]: `viewer` (lectura), `analyst` (análisis/chat), `admin`
  (configuración/políticas). Requiere aprobación (DP-07).
- Endpoints públicos: únicamente `/ami-next/v1/health` (liveness) sin datos sensibles.
- Protección: middleware de auth en `interfaces/api`; las políticas de evidencia no dependen de
  la auth (son del dominio).

## 3. Validación de entradas y límites

- Validación de entrada en la frontera (símbolo, intervalo, `as_of`, paginación).
- Rate limiting por ruta y cliente.
- Timeouts y tamaño máximo de payloads.
- Rechazo de entradas malformadas con error tipado (400/422).

## 4. Logs, auditoría y errores

- Logs estructurados: `event`, `symbol`, `interval`, `snapshot_id`, `analysis_id`, `quality`,
  `duration_ms`, `trace_id`.
- Auditoría: enlace con `14_PERSISTENCE_AND_AUDIT.md` (append-only).
- Gestión de errores: sin fugas de stack ni de secretos; correlación por `trace_id`.

## 5. Salud de servicios

- `/ami-next/v1/health`: liveness/readiness.
- Heartbeat del trabajador de análisis.
- Métricas mínimas: latencia de análisis, tasa de evidencias bloqueadas, freshness de snapshots,
  errores de proveedor.

## 6. Backups y recuperación

- Herencia [HECHO] `docs\OPERATIONS.md`: respaldo verificado
  `C:\workspace\AQM-ERP-backup\ai-market-intelligence\2026-11-18\` (ZIP 6.052.176 B, SHA-256
  `70444F…A7144`, 2842 entradas restauradas, 0 faltantes). **No modificar ese respaldo**
  (regla permanente).
- Plan de backup de la base nueva de AMI NEXT: dump SQLite + verificación por hash.
- Procedimiento de restauración documentado.

## 7. Observabilidad

- Qué medir: latencia de análisis, tasa de evidencias bloqueadas, freshness de snapshots, errores
  de proveedor.
- Sin telemetría a terceros por defecto.

## 8. Seguridad financiera

- Ausencia total de ejecución de órdenes (D-022).
- Superficie que podría inducir ejecución queda fuera de alcance.
- `trading_implemented=False` heredado.

## 9. Compatibilidad con la operación existente de AMI v1

- Procesos en `127.0.0.1:8001` (PID 12868) y `127.0.0.1:8005` (PID 27472) **no tocar**
  [HECHO].
- Tarea programada `AMI Alertas` fuera de alcance.
- `ami-prod` con fixture: incidencia abierta (opciones a/b pendientes) [HECHO].

## 10. Pruebas, criterios de aceptación y riesgos

- Pruebas: auth (roles), rate limit, validación de entrada, logs sin secretos, salud.
- Criterios (mínimo 10): secretos sólo por nombre, auth por rol, rate limit, validación, logs
  estructurados, auditoría append-only, salud, backups verificables, sin ejecución de órdenes,
  compatibilidad con AMI v1.
- Riesgos: endpoints sin auth en red local, secretos duplicados en backups, CORS insuficiente,
  ausencia de audit_log, falta de rate limiting.

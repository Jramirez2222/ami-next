# 13 — API e interfaces y frontend · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Principios

- API nueva e interna de AMI NEXT (D-003); **no toca** la API de AMI v1 [HECHO]
  (`docs\API_CONTRACTS.md`, con inventario desactualizado respecto al código).
- Namespace propio: `/ami-next/v1/...`.
- Consumidores: frontend, chat, IA, clientes externos autorizados.
- Validación en la frontera; errores tipados; paginación; versionado.

## 2. Endpoints nuevos (diseño, no implementación)

| Recurso | Método | Ruta | DTO respuesta | Errores típicos |
|---|---|---|---|---|
| Análisis de mercado | POST | `/ami-next/v1/analysis` | C-09, C-10, C-11 | 400, 422, 503 |
| Consulta de snapshot | GET | `/ami-next/v1/snapshots/{id}` | C-02 | 404 |
| Lista de snapshots | GET | `/ami-next/v1/snapshots` | C-02 (paginado) | 400 |
| Evidencias | GET | `/ami-next/v1/evidences` | C-07 | 400, 404 |
| Estructura | GET | `/ami-next/v1/structure` | C-09 (estructura) | 400 |
| Liquidez | GET | `/ami-next/v1/liquidity` | C-09 (liquidez) | 400 |
| Indicadores | GET | `/ami-next/v1/indicators` | C-09 (indicadores) | 400 |
| Escenarios | GET | `/ami-next/v1/scenarios` | C-10 | 400 |
| Decisiones | GET | `/ami-next/v1/decisions/{id}` | C-11 | 404 |
| Multitemporal | POST | `/ami-next/v1/multi-timeframe` | C-12 | 400, 422 |
| Historial | GET | `/ami-next/v1/history` | C-16, C-09 | 400 |
| Chat | POST | `/ami-next/v1/chat` | DTO chat | 400, 429 |
| Estado del sistema | GET | `/ami-next/v1/health` | — | 503 |

Paginación: `limit`/`offset` para simplicidad y trazabilidad (cursor queda como [PROPUESTA] si se
requiere). Validación de entrada: símbolo, intervalo, `as_of` opcional; límites por ruta.

## 3. Modelo de error

| Código | Causa de dominio |
|---|---|
| 400 | parámetros inválidos |
| 401/403 | autenticación/autorización |
| 404 | recurso ausente |
| 409 | conflicto de versión/estado |
| 422 | validación de contrato (C-nn) |
| 429 | rate limit |
| 503 | proveedor no disponible / calidad insuficiente |
| 504 | timeout |

Cuerpo de error: `{code, message, detail, trace_id, version}`. Sin fugas de stack ni de secretos.

## 4. Versionado de la API

- Ruta versionada (`/ami-next/v1/`) + `VersionRegistry` (D-020).
- Compatibilidad: consumidores toleran campos desconocidos.
- Deprecación documentada; eliminación sólo con aprobación.

## 5. Frontend

Distribución propuesta: panel de activos, gráfico principal, herramientas de estructura, panel de
liquidez, indicadores, panel multitemporal, panel de escenarios, panel de decisión, Chat AMI
permanente, historial de análisis.

El gráfico debe diferenciar visualmente evidencias por estado:

| Estado | Color | Opacidad | Patrón | Etiqueta accesible |
|---|---|---|---|---|
| CONFIRMED | verde sólido | 100% | continuo | "confirmado" |
| PROVISIONAL | azul | 70% | discontinuo | "provisional" |
| EXPERIMENTAL | ámbar | 50% | punteado | "experimental" |
| BLOCKED | gris | 30% | tachado | "bloqueado" |

Regla: el frontend es **consumidor de DTOs**; no recalcula reglas de negocio ni construye
decisiones (§6.M del encargo). Toda anotación pasa por `may_draw` (herencia [HECHO]).

## 6. Deuda técnica D-009

Eliminar reglas duplicadas del frontend queda **fuera de Fase 0** y se documenta como deuda técnica
prioritaria para fase posterior. El frontend actual de AMI v1 duplica lógica de negocio (reglas de
estructura, indicadores); en AMI NEXT esa lógica vive en `domain/` y el frontend sólo consume DTOs.

## 7. Pruebas, criterios de aceptación y riesgos

- Pruebas: API tests (TestClient sin red), frontend DTO tests, tests de errores y paginación.
- Criterios de aceptación (mínimo 12): endpoints documentados, DTOs versionados, errores tipados,
  paginación, versionado, frontend sin lógica de negocio, evidencias diferenciadas visualmente,
  compatibilidad con AMI v1, rate limit, validación de entrada, trace_id, deuda D-009 registrada.
- Riesgos: drift entre API y frontend, versionado inconsistente, fuga de datos bloqueados al
  frontend, sobrecarga por falta de rate limit.

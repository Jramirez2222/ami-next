# 00 — Resumen ejecutivo · AMI NEXT

**Estado: BORRADOR — LISTO PARA REVISIÓN Únicamente cuando se completen las 23 piezas y se
sometan a revisión formal. NO está aprobado para implementación.**
Fecha: 2026-11-27 · Versión 0.1 · Base documental: ver `README.md` §0 (registro de ausencias).

---

## 1. Qué es AMI NEXT

AMI NEXT (Artificial Market Intelligence NEXT) es una **plataforma de inteligencia de mercado**
diseñada para interpretar estructura de precio, identificar liquidez, detectar patrones técnicos,
analizar temporalidades y construir **escenarios explicables** con trazabilidad completa.

No es un chatbot que comenta gráficos ni un generador de señales por indicadores aislados.
Es un **analista estructural de mercado** con un principio rector de flujo único:

```
DATOS → MARKET SNAPSHOT → CONTEXTO COMPARTIDO → DETECTORES
      → VALIDACIÓN DE EVIDENCIAS → ESCENARIOS → DECISIÓN ANALÍTICA
      → INTERFACES Y EXPLICACIÓN
```

Propiedades exigidas por diseño: fuente única de verdad, una única lógica oficial por detector,
política centralizada de evidencias, un único productor de decisiones analíticas, trazabilidad
completa y reproducibilidad histórica.

## 2. Cómo se relaciona con AMI actual

| Afirmación | Clase |
|---|---|
| AMI NEXT es **greenfield, aislada y coexistente** con AMI v1: no sustituye, elimina, modifica ni migra endpoints, contratos, módulos, tests ni funcionalidades de AMI v1. | `[APROBADO]` D-001 |
| AMI v1 permanece intacto en `backend/`; este expediente no lo toca y su auditoría F3.2 **no autoriza** modificarlo. | `[APROBADO]` |
| Los siete contratos inicialmente aprobados serán **nuevos e internos** de AMI NEXT; los contratos heredados quedan **congelados** y no se migran en bloque. | `[APROBADO]` D-003 |
| Sólo se **diseña** la migración del catálogo AUDIT-AI3 existente al nuevo esquema de evidencias. | `[APROBADO]` D-004 |
| El expediente se produce **sin ejecutar ninguna fase de construcción**: no hay código, tests ni carpetas nuevas. | `[HECHO]` |

## 3. Los siete pilares del diseño

1. **Un solo camino de los datos** — un único `MarketSnapshot` inmutable por (símbolo, temporalidad,
   instante), producido por una única `SnapshotFactory`. `MarketPreview` (vela abierta) es
   representación provisional y **no puede** confirmar BOS, CHOCH ni decisiones. (§6.B)
2. **Un solo contexto** — `AnalysisContext` único, versionado, consumido por todos los módulos sin
   reconstrucciones independientes. (§6.C)
3. **Dominio puro** — toda lógica de negocio vive en `domain/`; `engines/` orquesta y aplica
   políticas sin duplicar reglas. (§4.8)
4. **Evidencias gobernadas** — `EvidencePolicyRegistry` central y `EvidenceGate` obligatorio;
   estados `CONFIRMED/PROVISIONAL/EXPERIMENTAL/BLOCKED` y permisos `DRAW/CHAT/ANALYSIS/DECISION`.
   Ningún consumidor accede a evidencias sin pasar por la política. (§4.4, §6.F)
5. **Un solo productor de decisiones** — `DecisionEngine` produce la única `Decision` oficial;
   chat, IA, API y frontend nunca crean decisiones paralelas. (§6.H)
6. **IA subordinada** — la capa de IA explica, resume y responde **sobre contexto validado**; no
   crea evidencias, no altera detectores, no inventa precios, no decide. (§6.J)
7. **Anti-lookahead y reproducibilidad** — cada detector recibe `DetectionInput` con `as_of` y
   `available_bars`; incorporar datos posteriores no puede alterar el resultado histórico de un
   instante. (§8)

## 4. Módulos funcionales diseñados (§6)

| Módulo | Responsabilidad en una línea | Doc. |
|---|---|---|
| A. Market Data Engine | Proveedores, normalización OHLCV, calidad, procedencia, velas cerradas, snapshot. | 07 |
| B. Snapshot Engine | `MarketSnapshot` inmutable + `MarketPreview` provisional; `SnapshotFactory` única. | 07 |
| C. Analysis Context Engine | Contexto común, versionado y compartido por todos los módulos. | 10 |
| D. Technical Analysis Domain | 16 detectores independientes en `domain/`. | 08 |
| E. Indicators Engine | EMA20/50, RSI, MACD, ATR, volumen y justificados; evidencia auxiliar. | 10 |
| F. Evidence Governance | Registro de políticas, compuerta obligatoria, auditoría. | 09 |
| G. Market Scenario Engine | Escenarios ALCISTA/BAJISTA/NEUTRAL con evidencias a favor/en contra. | 10 |
| H. Decision Engine | Único productor oficial de `Decision`. | 10 |
| I. Multi-Timeframe Engine | Contextos por temporalidad y compositor sin mezcla de velas. | 11 |
| J. AI Intelligence Layer | Adaptadores de IA subordinados al motor determinista. | 12 |
| K. Chat AMI | Consulta de contexto y decisiones; distingue confirmado/provisional/experimental/bloqueado. | 12 |
| L. API e interfaces | Contratos y endpoints nuevos; no toca los existentes. | 13 |
| M. Frontend | Visualización de DTOs; evidencias diferenciadas por estado; sin lógica de negocio. | 13 |
| N. Persistence & Audit | Snapshots, contextos, evidencias, decisiones, historial y auditoría. | 14 |
| O. Seguridad y operación | Secretos, auth, límites, logs, salud, backups, observabilidad. | 15 |

## 5. Hallazgos de la revisión previa `[HECHO]`

Se leyó en modo lectura `docs/` de AMI v1, el dossier `docs/AMI_MULTI_AI_DESIGN/` y el código de
`backend/app` (detectores, evidencias, proveedores, calidad). Conclusiones usadas como referencia
del sistema actual:

- **Snapshot v1**: producido por `chat/snapshot.py::build_snapshot`, almacenado en memoria (máx. 32)
  con TTLs 5m=60 s, 15m=300 s, 1h=900 s, 4h/1d=21600 s.
- **Calidad P2** (`engine/quality.py`): sólo `quality_status="ok"` habilita análisis; bloquea
  `delayed, stale, insufficient, error, unknown, anomaly`.
- **Estructura** (`engine/patterns/structure.py`, `ALGORITHM_VERSION=structure-1.1.0`): pivotes con
  ventana 3, BOS por cierre, primer CHOCH, anti-lookahead por tiempo de cierre.
- **AUDIT-AI3** (`backend/app/models/evidence.py`): catálogo de 6 detectores con estados y permisos,
  `evidence_key` determinista de 5 partes, `effective_status` como mínimo entre techo del detector y
  entrada, `may_draw` con 4 requisitos. Ningún detector está `validated`.
- **Conflicto de tendencia** (`engine/trend_conflict.py`): tres fuentes, tabla 3/3→`aligned`,
  2/3→`partial_conflict` (nunca `aligned`), supresión de dirección en `{partial_conflict, conflict,
  insufficient}`.
- **Multi-timeframe**: independencia declarada 1H/1D (velas, indicadores y eventos nunca compartidos).
- **Seguridad**: autenticación **ausente** en AMI v1; CORS no sustituye auth; secretos sólo por
  nombre en `.env`.
- **Discrepancias de documentación detectadas** (referencia, sin modificar nada):
  `TEST_STRATEGY.md` declara 148 ficheros de test y hay 187; `MODULES.md` declara `watch/` como
  DISEÑADO y el código existe; `API_CONTRACTS.md` declara 31 paths y el código registra más rutas.

## 6. Decisiones pendientes que bloqueian (detalle en `20_DECISION_LOG.md`)

| ID | Pendiente | Bloquea |
|---|---|---|
| DP-01 | Ampliación de la línea base «sólo diario, sin intradía» a 15m/1h/4h. | F0, F2 |
| DP-02 | Identidad de los siete contratos inicialmente aprobados (documentos base ausentes). | F0 |
| DP-03 | Designación de la persona responsable del dominio que aprueba resultados esperados. | Cierre de cualquier detector |
| DP-04 | Ámbito de activos de AMI NEXT. | F1, F2 |
| DP-05 | Fuente de datos gratuita y con licencia para 15m/1h/4h. | F2 |
| DP-06 | Reglas exactas de los 16 detectores (el encargo prohíbe inventarlas). | F3, F4 |
| DP-07 | Stack tecnológico concreto (lenguaje, framework, frontend). | F1 |

## 7. Qué NO hace este expediente

- No modifica código, configuraciones, dependencias, bases de datos ni Git de AMI ni de otro proyecto.
- No implementa contratos, módulos ni pruebas ejecutables.
- No crea la estructura de carpetas de `ami-next/` (es un plano documental).
- No declara ninguna fase abierta ni aprobada.
- No declara AMI NEXT aprobado para implementación: eso exige revisión formal y autorización
  expresa de la propietaria del proyecto.

## 8. Clasificación de entrega

**Resultado: BORRADOR.** Faltan las aprobaciones de DP-01…DP-07 y la revisión formal humana para
poder clasificarlo como LISTO PARA REVISIÓN y, posteriormente, APROBADO PARA IMPLEMENTACIÓN.

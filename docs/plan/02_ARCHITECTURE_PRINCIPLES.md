# 02 — Principios de arquitectura · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1
Complementa `03_SYSTEM_ARCHITECTURE.md` (estructura) y precede a `04_COMPONENT_CATALOG.md`.

---

## 1. Principios rectores

| # | Principio | Implicación verificable |
|---|---|---|
| P-01 | **Fuente única de verdad** | Existe exactamente una definición oficial por entidad: snapshot, contexto, evidencia, escenario, decisión. Prohibido mantener dos representaciones «oficiales» de lo mismo. |
| P-02 | **Una lógica oficial por detector** | El código de un detector vive en `domain/` y en ningún otro sitio. `engines/`, `interfaces/` y `frontend/` no reimplementan BOS, CHOCH, FVG ni Liquidity Sweep. |
| P-03 | **Política centralizada de evidencias** | Todo acceso a evidencias pasa por `EvidenceGate` + `EvidencePolicyRegistry`. No existe otra vía. |
| P-04 | **Un único productor de decisiones** | Sólo `DecisionEngine` emite `Decision`. Chat, IA, API y frontend son consumidores. |
| P-05 | **Trazabilidad total** | Toda conclusión declara `analysis_id`, `snapshot_id`, `context_id`, evidencias citadas, versiones y `as_of`. |
| P-06 | **Reproducibilidad histórica** | Mismo snapshot + mismas versiones ⇒ mismo resultado, hoy y dentro de un año (determinismo). |
| P-07 | **Anti-lookahead por construcción** | Ningún detector ve datos posteriores a `as_of`; se demuestra con tests de prefijo (§8). |
| P-08 | **Dominio puro** | `domain/` no importa nada de fuera de sí mismo: ni API, ni frontend, ni base de datos, ni proveedores, ni IA. |
| P-09 | **Prueba sin externos** | El sistema completo es testeable sin proveedores de mercado, servicios en ejecución ni red. |
| P-10 | **Aislamiento de AMI v1** | Nada en AMI NEXT importa de `backend/` de AMI v1; nada de AMI v1 importa de AMI NEXT. Convivencia sin contaminación. |
| P-11 | **Adecuación (sin complejidad innecesaria)** | No se introducen microservicios, colas ni complejidad distribuida sin justificación técnica concreta registrada (D-021). |
| P-12 | **Evidencia antes que opinión** | Indicadores y IA son evidencia auxiliar o explicación; nunca sustituyen a la estructura ni a la política de evidencias. |
| P-13 | **Explicitación de la incertidumbre** | Todo artefacto distingue confirmado / provisional / experimental / bloqueado / no disponible. Nada se presenta como certo si no lo está. |
| P-14 | **Aditividad y no ruptura** | AMI NEXT no reescribe reglas de AMI v1 ni borra su histórico. |

---

## 2. Arquitectura hexagonal (Ports & Adapters)

```
                    ┌──────────────────────────────────────────────┐
   (inbound)        │                  INTERFACES                   │  (inbound)
  HTTP / WS / CLI ──►  api/  chat/  system/      ──►  ports/inbound
                    └──────────────────────────────────────────────┘
                                   │
                                   ▼
                        ┌─────────────────────┐
                        │    APPLICATION       │  casos de uso, EvidenceGate,
                        │  usecases/ gates/ dto│  coordinación, DTOs de salida
                        └─────────────────────┘
                          │                  │
              (usa puertos)│                  │(invoca)
                          ▼                  ▼
              ┌───────────────────┐   ┌──────────────────────────┐
              │      PORTS        │   │        ENGINES           │
              │ inbound / outbound│◄──┤ orquestación + políticas │
              └───────────────────┘   └──────────────────────────┘
                          ▲                  │ (llama a)
        (implementados por)                  ▼
              ┌───────────────────────────────────────────┐
              │                 DOMAIN                    │
              │  reglas puras: detectores, indicadores,   │
              │  evidencias, escenarios, decisiones       │
              └───────────────────────────────────────────┘
                          ▲
                          │ (implementan puertos outbound)
        ┌─────────────────┴──────────────────┐
        │ ADAPTERS (outbound)  PERSISTENCE   │  INFRASTRUCTURE
        │ proveedores, IA      SQLite/cache │  config, secretos, log, DI
        └────────────────────────────────────┘
```

### 2.1 Dependencias permitidas

| Capa | Puede importar |
|---|---|
| `domain/` | Sólo sí mismo (submódulos de `domain/`) y biblioteca estándar. |
| `ports/` | `domain/` (tipos de dominio). |
| `application/` | `domain/`, `ports/`. |
| `engines/` | `domain/`, `application/`, `ports/`. |
| `adapters/` | `ports/`, `domain/` (tipos), `application/` (para invocar casos de uso, sólo en el lado inbound). |
| `persistence/` | `ports/`, `domain/` (tipos). |
| `interfaces/` | `ports/inbound/`, `application/dto/`. **Prohibido** `domain/` directo: sólo DTOs. |
| `infrastructure/` | cualquier capa **sólo como composición** (wiring); no contiene lógica de negocio. |
| `frontend/` | DTOs publicados por la API. Nada más. |

### 2.2 Dependencias prohibidas (las testea la `architecture test suite`)

1. `domain/ → qualquer outro nivel` (incluidos `engines/`, `persistence/`, `interfaces/`, IA).
2. `engines/ → adapters/ | interfaces/ | frontend/` (los motores no saben quién los llama).
3. `engines/ → engines/` **entre motores por importación directa**: la comunicación entre motores es
   por contratos de dominio (`MarketSnapshot`, `AnalysisContext`, `Evidence`, `Decision`).
   Excepción declarada: `ScenarioEngine` y `DecisionEngine` consumen `AnalysisContext` (contrato,
   no módulo).
4. `interfaces/ → domain/` (la capa API no modela reglas; sólo traslada DTOs).
5. Cualquier capa → código de AMI v1 (`backend/app/**`).
6. Cualquier capa → servicios externos **sin** pasar por un puerto definido en `ports/outbound/`.
7. `frontend/ → application/ | domain/` (recalculo de reglas prohibido, §6.M).

> Nota: en el árbol de `README.md` §6 la regla 3 se expresa como «`engines/` nunca importa
> `adapters/`, `interfaces/`, `persistence/`». Esta sección es la formulación canónica.

---

## 3. Reglas por capa

### 3.1 `domain/`
- Contiene la **lógica pura** de negocio: los 16 detectores, fórmulas de indicadores, reglas de
  evidencia, reglas de escenario, reglas de decisión, invariantes.
- Sin E/S, sin reloj de sistema, sin red, sin base de datos, sin logging con efectos, sin IA.
  El tiempo llega como parámetro (`as_of`), la aleatoriedad está prohibida.
- Determinismo obligatorio: mismas entradas ⇒ mismas salidas (P-06).
- Tipos inmutables por convención: estructuras congeladas tras su construcción.

### 3.2 `application/`
- Casos de uso: `RunAnalysis`, `GetSnapshot`, `QueryEvidences`, `GetScenarios`, `GetDecision`,
  `RunMultiTimeframeAnalysis`, `AskChat`, `GetSystemStatus` (nombres de diseño, `[PROPUESTA]`).
- Contiene `EvidenceGate`: el punto único de paso de evidencias a consumidores.
- Coordina vía `ports/`; no implementa algoritmos de dominio.

### 3.3 `ports/`
- `inbound/`: interfaces de entrada que `interfaces/` implementa (adaptadores HTTP/WS/CLI).
- `outbound/`: interfaces de salida que `adapters/`, `persistence/` implementan:
  `MarketDataProvider`, `SnapshotRepository`, `ContextRepository`, `EvidenceRepository`,
  `ScenarioRepository`, `DecisionRepository`, `AuditLog`, `Cache`, `Clock`, `AiProvider`,
  `ConfigProvider`, `RateLimiter` (`[PROPUESTA]` de conjunto; justificación en `04_COMPONENT_CATALOG.md`).
- Un puerto describe **qué** se necesita, nunca **cómo** lo hace un proveedor concreto.

### 3.4 `engines/`
- Orquestan y aplican políticas; **no** reimplementan reglas de dominio (D-012).
- Motores: `MarketDataEngine`, `SnapshotEngine` (con `SnapshotFactory`), `AnalysisContextEngine`,
  `DetectionEngine`, `IndicatorsEngine`, `ScenarioEngine`, `DecisionEngine`, `MultiTimeframeEngine`.
- Entre motores: sólo contratos de dominio; sin estado compartido mutable.
- Cada motor declara entrada, salida, versiones (`RuleVersion`) y pruebas propias.

### 3.5 `interfaces/`
- Exponen casos de uso mediante DTOs versionados; validan entrada, errores, paginación.
- Prohibido: recalcular indicadores, construir escenarios, decidir, inventar precios (§6.L, §6.M).

### 3.6 `persistence/`
- Implementa los puertos de repositorio. Almacén oficial: **SQLite** (D-023); cache temporal con TTL.
- Sin lógica de negocio: si una regla sólo puede expresarse en SQL, está mal ubicada.

### 3.7 `infrastructure/`
- Configuración tipada, gestión de secretos (sólo por nombre/inyección), logging estructurado,
  reloj inyectable, composición de dependencias (un único `container` de arranque).
- Es la **única** capa que sabe cómo se despliega.

### 3.8 `frontend/`
- Consumidor exclusivo de DTOs. Diferencia visualmente `CONFIRMED / PROVISIONAL / EXPERIMENTAL /
  BLOCKED`. Sin cálculo de reglas, sin decisiones, sin construcción de evidencias.
- Deuda técnica conocida (D-009): AMI v1 hoy duplica reglas en el frontend; **fuera de Fase 0**,
  se documenta como deuda prioritaria para fase posterior.

---

## 4. Decisiones obligatorias del encargo (reafirmadas)

| ID | Decisión `[APROBADO]` | Consecuencia de diseño |
|---|---|---|
| D-001 | Convivencia greenfield aislada | Árbol propio `ami-next/`, cero imports cruzados, tests propios. |
| D-003 | Contratos nuevos e internos; heredados congelados | `06_DATA_CONTRACTS.md` diseña C-01…C-14 (+C-15, C-16 propuestos). Ninguna migración en bloque. |
| D-004 | Migración del catálogo AUDIT-AI3 **diseñada, no ejecutada** | Tabla de correspondencia en `09_EVIDENCE_GOVERNANCE.md`. |
| D-005/006/007 | Estados + permisos + `EvidencePolicyRegistry` + `EvidenceGate` | Sección §5 de este documento. |
| D-008 | Structure V2 `BLOCKED`; Structure V1 contexto exclusivamente; FVG sin uso autorizado | Heredados al nuevo esquema; sólo aprobación humana puede cambiarlos. |
| D-009 | Reglas duplicadas del frontend fuera de Fase 0 | Deuda técnica registrada en `19_RISK_REGISTER.md` y `17_IMPLEMENTATION_ROADMAP.md`. |
| D-010 | Fixtures `is_simulated=True` útiles para prueba, insuficientes para cerrar detectores | Criterio de cierre en `18_ACCEPTANCE_CRITERIA.md`. |
| D-011 | Aprobador funcional pendiente de designación | DP-03; bloquea cierre de detectores. |
| D-012 | `domain/` única lógica pura; `engines/` orquesta | Regla 2.1/2.2 + architecture tests. |
| D-013 | `REUSE / REWRITE / ISOLATE / REJECT` por detector; sin trasladar código | Matriz en `08_TECHNICAL_DETECTORS.md` §9. |
| D-014 | Snapshot/Preview separados, inmutabilidad profunda, `SnapshotFactory` única | `07_MARKET_DATA_AND_SNAPSHOTS.md`. |
| D-015 | `AnalysisContext` único y versionado | `10_ANALYSIS_AND_DECISION_ENGINE.md`. |
| D-016 | Un único productor de `Decision` | `10_…` §6; architecture test de productor único. |
| D-017 | IA subordinada | `12_AI_AND_CHAT_DESIGN.md` (contratos C-13/C-14, prohibiciones). |
| D-018 | Snapshot y contexto por temporalidad; compositor sólo combina contextos | `11_MULTI_TIMEFRAME_DESIGN.md`. |
| D-019 | Anti-lookahead obligatorio | `08_…` §7 y `16_TESTING_AND_REFERENCE_DATASETS.md` (caso REF-10). |
| D-020 | `VersionRegistry` + SemVer + versionado por análisis | `06_…` §8; `AnalysisRunManifest` (C-16). |
| D-021 | Sin microservicios ni colas sin justificación | Monolito modular local (D-025 `[PROPUESTA]`). |
| D-022 | Sin operaciones financieras reales | `trading_implemented=False`; ninguna interfaz emite órdenes. |
| D-023 | SQLite como almacén | `14_PERSISTENCE_AND_AUDIT.md`. |
| D-024 | Código en `ami-next/` aislado de `backend/` `[PROPUESTA]` | `README.md` §6. |
| D-025 | Monolito modular con API + trabajador de análisis + SPA `[PROPUESTA]` | `03_SYSTEM_ARCHITECTURE.md` §6. |

---

## 5. Política de evidencias (síntesis normativa)

```
Detector (domain) ──► DetectorOutput ──► DetectionEngine ──► Evidence (estado inicial)
                                                          │
                            EvidencePolicyRegistry ───────┤ (política aplicable)
                                                          ▼
                                                   EvidenceGate  ──► consumidor
                                              (allow | deny | allow_with_restriction)
```

1. Toda evidencia nace con estado inicial **`PROVISIONAL`** o **`EXPERIMENTAL`** (según política
   del detector); **`CONFIRMED` sólo por camino documentado** (validación con datos históricos
   reales + aprobación del responsable del dominio, D-011).
2. `BLOCKED` es irrompible: el gate la devuelve siempre `deny`, sin excepciones ni flags.
3. El permiso solicitado (`DRAW|CHAT|ANALYSIS|DECISION`) debe estar concedido por la política;
   conceder `CHAT` no concede `DECISION`.
4. El **estado efectivo** de una evidencia es `mínimo(estado de la entrada, techo del detector)` —
   regla heredada de AUDIT-AI3 y conservada `[HECHO]` en `backend/app/models/evidence.py`.
5. Todo `deny` queda auditado con motivo; todo `allow` cita `policy_id` y `policy_version`.
6. Ningún consumidor — incluidos IA y frontend — recibe evidencias sin pasar por el gate.

Detalle completo: `09_EVIDENCE_GOVERNANCE.md`.

---

## 6. Qué queda fuera de alcance (no-alcance)

- Trading real, órdenes, conexión a brókers, automatización de ejecución (D-022).
- Modificación de AMI v1: endpoints, contratos, módulos, tests, base de datos, configuración.
- Migración del catálogo AUDIT-AI3 **ejecutada** (sólo se diseña, D-004).
- Eliminación de reglas duplicadas del frontend (deuda técnica, D-009).
- Suscripciones de pago, intradía no autorizado (DP-01), microservicios, colas de mensajes.
- Declaración de detectores cerrados sin aprobación humana (DP-03).

---

## 7. Criterios de aceptación de estos principios

1. La matriz de dependencias §2.1/§2.2 se puede comprobar con una suite de `architecture tests`.
2. Cada principio P-01…P-14 tiene al menos un test o criterio asociado en `16_…`/`18_…`.
3. Ninguna decisión aparece aquí como `APROBADO` sin respaldo en el encargo.
4. Los conflictos con la línea base quedan elevados (DP-01…DP-07) y no resueltos en silencio.

## 8. Riesgos de estos principios

| Riesgo | Mitigación |
|---|---|
| Rigidez excesiva de la puerta de evidencias ⇒ nada usable | Defecto visible por diseño: el gate devuelve `deny` con motivo legible; revisable en F4. |
| Duplicación involuntaria entre `engines/` y `domain/` | Architecture test de importaciones + code review con checklist P-02. |
| Sobreingeniería hexagonal para un sistema local | D-021: sólo capas con responsabilidad real; ninguna cola ni bus de eventos en F0–F11. |

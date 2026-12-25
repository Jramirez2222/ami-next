# 11 — Diseño multitemporal · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Regla central (D-018)

Cada temporalidad (15m, 1h, 4h, 1d) tiene su **propio `MarketSnapshot` y su propio
`AnalysisContext`**. El compositor multitemporal **únicamente combina contextos ya analizados**;
está prohibido mezclar directamente velas de temporalidades distintas.

## 2. Diagrama multitemporal (Mermaid)

```mermaid
flowchart TB
  subgraph TF15["15m"]
    S15["Snapshot 15m"] --> C15["Context 15m"]
  end
  subgraph TF1["1h"]
    S1["Snapshot 1h"] --> C1["Context 1h"]
  end
  subgraph TF4["4h"]
    S4["Snapshot 4h"] --> C4["Context 4h"]
  end
  subgraph TF1D["1d"]
    S1D["Snapshot 1d"] --> C1D["Context 1d"]
  end
  C15 --> COMP["MultiTimeframeEngine<br/>(sólo combina contextos)"]
  C1 --> COMP
  C4 --> COMP
  C1D --> COMP
  COMP --> MTC["MultiTimeframeContext (C-12)"]
  MTC --> IF["Interfaces / Chat / IA"]
  style COMP fill:#ffe0b2
```

## 3. MultiTimeframeContext (C-12)

Campos (ver `06_DATA_CONTRACTS.md`): `context_id`, `contexts` (mapa TF→context_id), `alignment`,
`conflicts`, `hierarchy`, `gaps`, `global_quality`, `as_of_utc`, `versions`.

Productor: `MultiTimeframeEngine`. Consumidores: interfaces, chat, IA.

## 4. Jerarquía temporal

Orden: `1d > 4h > 1h > 15m`. Reglas propuestas [PROPUESTA]:
1. Un TF superior no se confirma por uno inferior.
2. La dirección de un TF superior pesa más en el escenario global.
3. Un conflicto entre TFs se **registra**, no se resuelve en silencio.
4. Si un TF está desactualizado, el global se marca `stale_context`, no se silencia.

## 5. Detecciones obligatorias

| Detección | Semántica | Salida |
|---|---|---|
| Alineación | Los TFs apuntan a la misma dirección. | `aligned` / `partial` / `conflict` / `insufficient` |
| Conflicto | Direcciones opuestas entre TFs. | lista de conflictos |
| Jerarquía temporal | Qué TF manda y por qué. | `hierarchy` |
| Falta de datos | Un TF no tiene suficientes barras. | `gaps` |
| Diferencias de confirmación | Un evento confirmado en un TF no lo está en otro. | lista |
| Desfase temporal | Timestamps de análisis distintos entre TFs. | `as_of` por TF |

## 6. Independencia de datos

- Ningún indicador, pivote, evento ni evidencia cruza de TF.
- Los gaps de sesión (cripto 24/7 vs acciones) se registran por TF.
- Herencia [HECHO]: 1H y 1D nunca comparten velas, indicadores ni eventos
  (`docs\ARCHITECTURE.md` §1.4, `docs\DATA_FLOW.md` §68-72).

## 7. Freshness y desfase

- TTLs heredados [HECHO] `chat/snapshot.py`: 5m=60 s, 15m=300 s, 1h=900 s, 4h/1d=21600 s.
- Cache del proveedor [HECHO]: 5m=30 s, 15m=60 s, 1h=60 s, 4h=300 s, 1d=300 s.
- Si un TF está stale, se marca `stale_context` y no se silencia (no se usa para confirmar).

## 8. Casos de prueba multitemporal (IDs)

- MTF-01: alineación total (4 TFs misma dirección) → `aligned`.
- MTF-02: conflicto 1h vs 1d → `conflict`, sin dirección.
- MTF-03: TF sin datos → `insufficient`, gaps registrados.
- MTF-04: desfase temporal → `as_of` por TF distintos.
- MTF-05: evento confirmado en 15m no confirmado en 1h → diferencia de confirmación.
- MTF-06: anti-lookahead por TF (prefijo).
- MTF-07: no mezcla de velas (verificación de aislamiento).

## 9. Conflicto con la línea base (DP-01)

Las temporalidades 15m/1h/4h requieren ampliar la línea base "sólo diario, sin intradía"
(DP-01/DP-05). Este documento **no resuelve** el conflicto; lo eleva.

## 10. Criterios de aceptación

1. Cada TF tiene su propio snapshot y contexto.
2. El compositor sólo combina contextos ya analizados.
3. No se mezclan velas de distintas temporalidades.
4. Los conflictos se registran, no se resuelven en silencio.
5. El desfase temporal es visible.
6. Los TFs sin datos se marcan `insufficient`.
7. La jerarquía temporal está documentada.
8. Los casos MTF-01..MTF-07 están definidos.
9. El conflicto DP-01 está elevado.
10. No hay confirmación circular entre TFs.

## 11. Riesgos

| Riesgo | Mitigación |
|---|---|
| Mezcla accidental de velas | Invariantes de dominio + tests de aislamiento. |
| Confirmación circular | Regla: TF superior no se confirma por inferior. |
| Desfase malinterpretado | `as_of` por TF + estado visible. |
| TF sin datos silenciado | Marcado `insufficient`, no silencio. |

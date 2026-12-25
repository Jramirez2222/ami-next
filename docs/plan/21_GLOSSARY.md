# 21 — Glosario · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

| Término | Definición |
|---|---|
| AMI NEXT | Artificial Market Intelligence NEXT: plataforma de inteligencia de mercado estructural. |
| AMI v1 | Sistema actual en `backend/`, congelado. |
| AnalysisContext | Contexto común versionado compartido por todos los módulos (C-09). |
| AnalysisRunManifest | Registro de versiones por análisis (C-16). |
| Anti-lookahead | Protección para que ningún detector use datos posteriores a `as_of`. |
| as_of | Instante de análisis del snapshot. |
| BOS | Break of Structure: ruptura de estructura por cierre. |
| CHOCH | Change of Character: cambio de carácter. |
| CONFIRMED | Evidencia validada con datos reales y aprobación humana. |
| Contexto compartido | `AnalysisContext` único consumido por todos los módulos. |
| Cierre de vela | Timestamp en que una vela queda completa (OHLC final). |
| Decision | Decisión analítica oficial, único productor `DecisionEngine` (C-11). |
| DetectionInput | Entrada canónica de un detector (C-06). |
| DetectorOutput | Salida unificada de un detector (C-15). |
| Evidence | Evidencia con estado y permisos (C-07). |
| EvidenceGate | Compuerta obligatoria de evidencias. |
| EvidencePolicyRegistry | Registro central de políticas por detector. |
| EXPERIMENTAL | Evidencia en experimentación. |
| FVG | Fair Value Gap. |
| is_simulated | Marca de datos sintéticos (fixtures). |
| MarketPreview | Vista provisional de vela abierta (C-03). |
| MarketSnapshot | Snapshot oficial de velas cerradas (C-02). |
| MultiTimeframeContext | Composición de contextos por temporalidad (C-12). |
| P2 | Compuerta de calidad: sólo `quality_status="ok"` habilita. |
| Preview | Ver MarketPreview. |
| PROVISIONAL | Evidencia trazable sin permisos de consumo. |
| Provenance | Procedencia y licencia de los datos. |
| Repainting | Recálculo que cambia resultados históricos por usar datos no cerrados. |
| Reproducibilidad | Mismo snapshot + mismas versiones ⇒ mismo resultado. |
| SnapshotFactory | Único constructor de snapshots. |
| Trazabilidad | Capacidad de rastrear toda conclusión a sus fuentes y versiones. |
| VersionRegistry | Registro central de versiones de contratos/motor/reglas. |
| BLOCKED | Estado irrompible de evidencia. |

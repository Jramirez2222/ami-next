# 18 — Criterios de aceptación · AMI NEXT

Estado: BORRADOR · 2026-11-27 · v0.1

---

## 1. Propósito

Criterios verificables y trazables. Ninguno se auto-aprueba: cada uno requiere evidencia (test o
revisión) y, cuando aplica, aprobación humana.

## 2. Criterios globales (mínimo 20)

### Arquitectura y dependencias
1. `domain/` no importa de ningún otro nivel (P-08).
2. `engines/` no contiene segundas implementaciones de BOS, CHOCH, FVG ni Liquidity Sweep (D-012).
3. `interfaces/` no accede a `domain/` directamente.
4. `frontend/` no recalcula reglas ni construye decisiones (§6.M).
5. No hay microservicios ni colas sin justificación registrada (D-021).

### Snapshot
6. Existe una única `SnapshotFactory`.
7. `MarketSnapshot` es profundamente inmutable.
8. `MarketSnapshot` y `MarketPreview` son objetos separados.
9. El preview no confirma BOS/CHOCH ni decisiones.
10. El snapshot sólo contiene velas cerradas.

### Anti-lookahead
11. Ningún detector ve datos posteriores a `as_of` (D-019).
12. El test de prefijo (REF-10) pasa.

### Evidencias
13. `EvidencePolicyRegistry` es el único registro de políticas.
14. `EvidenceGate` es obligatorio para todo consumidor.
15. `BLOCKED` es irrompible.
16. Restricciones heredadas (Structure V2, Structure V1, FVG) se conservan.

### Decisión
17. Existe un único productor de `Decision` (D-016).
18. La decisión explica aceptar/mantener/invalidar/rechazar.

### Multitemporal
19. No se mezclan velas de distintas temporalidades (D-018).
20. Los conflictos se registran, no se resuelven en silencio.

### IA
21. La IA no crea evidencias ni decisiones (D-017).
22. La IA cita identificadores de evidencias existentes y usables.

### Trazabilidad y versionado
23. Toda conclusión declara `analysis_id`, `snapshot_id`, `context_id`, evidencias, versiones, `as_of`.
24. `VersionRegistry` + SemVer están definidos (D-020).

### Persistencia
25. Una sola fuente de verdad por entidad (P-01).
26. Auditoría append-only.

### Seguridad
27. Sin ejecución de órdenes (D-022).
28. Secretos sólo por nombre.

### Pruebas y documentación
29. Los 12 casos REF-01..REF-12 están definidos.
30. El expediente está clasificado correctamente.

## 3. Criterios por fase

| Fase | Criterios clave | Aprobador |
|---|---|---|
| F0 | Expediente aprobado, DP resueltos | propietaria |
| F1 | Dominio puro, snapshot inmutable | propietaria |
| F2 | Calidad bloquea, sin fallback | propietaria |
| F3 | Tests anti-lookahead verdes, reglas aprobadas | responsable dominio |
| F4 | Gate obligatorio, BLOCKED irrompible | propietaria + responsable |
| F5 | Contexto único, indicadores auxiliares | propietaria |
| F6 | Único productor, decisión explicada | propietaria |
| F7 | Sin mezcla, conflictos registrados | propietaria |
| F8 | Frontend sin lógica, evidencias diferenciadas | propietaria |
| F9 | IA no decide, citas válidas | propietaria |
| F10 | Una fuente de verdad, auditoría | propietaria |
| F11 | Todos los criterios globales | propietaria + revisión formal |

## 4. Definición de "detector cerrado"

Un detector se declara cerrado sólo si se cumplen **todas** estas condiciones:
1. Regla exacta aprobada (DP-06 resuelto).
2. Datos históricos **reales** (no sólo fixtures).
3. Resultados esperados aprobados por la persona responsable del dominio (DP-03).
4. Tests de referencia (REF) verdes.
5. Permisos de evidencia asignados por política.
6. Anti-lookahead verificado (REF-10).
7. Repainting evaluado y documentado.
8. Aprobación formal registrada.

Una fixture sintética **no** basta (D-010).

## 5. Definición de "fase completada"

- Todos los entregables de la fase existen.
- Todas las pruebas de la fase pasan.
- Todos los criterios de aceptación de la fase se cumplen.
- La autorización para avanzar ha sido otorgada expresamente.
- No hay condiciones de rechazo activas.

## 6. Escalado de estado del expediente

- **BORRADOR** (estado actual): documentos completos, pendientes de revisión.
- **LISTO PARA REVISIÓN**: revisión formal iniciada, DP resueltos.
- **APROBADO PARA IMPLEMENTACIÓN**: autorización expresa de la propietaria del proyecto.

Hoy el expediente está en **BORRADOR**. No se declara aprobado para implementación únicamente
porque los documentos estén completos.

## 7. Matriz criterio → evidencia → fase

| Criterio | Evidencia de verificación | Fase |
|---|---|---|
| Snapshot inmutable | deep immutability tests | F1 |
| Anti-lookahead | REF-10 (prefijo) | F3 |
| Gate obligatorio | EvidenceGate tests | F4 |
| Único productor de Decision | architecture test | F6 |
| Sin mezcla de TFs | MTF tests | F7 |
| IA no decide | AI context tests | F9 |

## 8. Riesgos de cumplimiento

| Riesgo | Mitigación |
|---|---|
| Criterios ambiguos | Cada criterio es verificable y testeable. |
| Presión por cerrar sin aprobación | Regla D-011/DP-03; no se cierra sin aprobación. |
| Clasificación prematura | Escalado documentado en §6. |

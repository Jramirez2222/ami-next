# AMI NEXT F1 — Guardrails y Definition of Done (reconstrucción desde citas)

Estado: **BORRADOR / SIN RATIFICAR**. Fecha: 2026-12-22.

**Advertencia.** El documento "36 Lecciones y Guardrails" que cita el arranque técnico de F1 **no existe** en el repositorio de AMI v1: una búsqueda de solo lectura en el sistema de archivos, en la historia de git (todas las ramas), en las copias de seguridad y en el stash no encontró ningún archivo `36_*`, ninguna regla `G-xx` ni ninguna Definition of Done. Este documento es una **reconstrucción** hecha a partir de las citas que aparecen en el propio arranque técnico. No sustituye al original, y el texto de cada regla es una formulación de Claude, no una cita literal. Su ratificación por la propietaria es la condición C-12 del arranque.

Si el documento 36 original aparece en otra conversación o archivo, prevalece sobre este.

## 1. Guardrails G-01 a G-29

"Citado como" indica lo que el arranque técnico de F1 dice de la regla. "Verificación" indica cómo se comprueba en el código de F1 hoy.

| ID | Citado como | Verificación en F1 | Estado al 2026-12-22 |
| --- | --- | --- | --- |
| G-01 | `git status` limpio al cerrar cada jornada | Manual (`git status --short`) | Cumple en este repositorio; el documento 28 modificado queda en el repositorio de AMI v1 |
| G-02 | Un commit por cambio coherente | Revisión del historial | Cumple en los commits de F1 |
| G-03 | Ningún commit mezcla refactor y funcionalidad | Revisión del historial | Cumple (por ejemplo, `validate_ohlcv` va en su propio commit) |
| G-04 | `.gitignore` con `*.bak`, `*.log`, `*.sqlite3`, `.env`, `_diag_*`, `pytest-results*` desde el primer commit | Revisión de `.gitignore` | Cumple |
| G-05 | Sin `.bak`, logs ni artefactos de diagnóstico en el repositorio | Revisión del diff | Cumple |
| G-06 | **Sin texto citado** | — | No verificable |
| G-07 | `domain/` no depende de infraestructura (sin sqlite3, red, disco, entorno ni reloj) | Prueba de arquitectura T-27 | Cumple |
| G-08 | `application/` no depende de `infrastructure/` | T-28 | Cumple |
| G-09 | `infrastructure/` no contiene reglas de negocio | T-29 | Cumple con una excepción (P-04) |
| G-10 | Una sola definición de cada concepto | Revisión | Cumple parcialmente (`validate_ohlcv` se extrajo; hay helpers de prueba repetidos) |
| G-11 | Solo la factory construye `MarketSnapshot` | T-32 (ampliada a `MarketPreview`) | Cumple |
| G-12 | Modelos de dominio inmutables (`frozen=True`, `slots=True`) | T-30 | Cumple |
| G-13 | Sin `float`, `set`, `list` ni `dict` mutables en el dominio | T-31 y pruebas de `canonical` y `freeze` | Cumple |
| G-14 | `metadata` es `MappingProxyType` congelado | Pruebas de `MarketSnapshot` | Cumple |
| G-15 | La identidad de un snapshot es su `content_hash`, no `==` ni `hash()` | `eq=False` y pruebas | Cumple |
| G-16 a G-19 | Toda desviación del contrato exige una decisión D-nn antes del merge. G-18 prohíbe codificar antes de cerrar F0 | Proceso | **No cumple aún**: P-01 a P-15 sin firmar; F0 sigue abierta |
| G-20 | `domain/` no toca SQL ni interfaz de usuario | T-27 y T-X1 | Cumple |
| G-21 | Ninguna regla de negocio duplicada | Revisión | Cumple parcialmente (ver G-10) |
| G-22 | Ningún `TODO` sin referencia | T-34 | Cumple |
| G-23 | Ninguna prueba omitida sin justificación | Buscar `skip` y `xfail` en `tests/` | **No verificado** |
| G-24 | Ninguna dependencia nueva sin decisión | `pyproject.toml` | Cumple en runtime (`dependencies = []`); `pytest` en desarrollo pendiente de P-06 |
| G-25 | Ningún cambio de esquema sin plan | `schema.sql` y `schema_version` | Parcial: el esquema es nuevo, sin plan de migración (F10) |
| G-26 | Nada estable en `experimental/` | T-33 | Cumple (solo `.gitkeep`) |
| G-27 | `experimental/` desactivado y nunca importado desde código estable | T-33 | Cumple |
| G-28 y G-29 | Nada experimental en el camino de decisión | — | Sin contenido que verificar en F1 |

Reglas de las que el arranque no cita ningún texto, y que por tanto no se pueden reconstruir: **G-06**, y el detalle propio de G-17, G-19, G-28 y G-29.

## 2. Definition of Done (DoD)

El arranque cita 11 de los 12 puntos de la DoD, solo mediante su tabla de criterios de aceptación AC-F1. La descripción de cada punto se **infiere** de los criterios que lo citan.

| DoD | Descripción inferida | Criterios que lo citan |
| --- | --- | --- |
| 1 | Pruebas verdes del código nuevo | AC-F1-01, 03, 04 |
| 2 | Pruebas significativas: deben fallar si se elimina la regla; cobertura mínima | AC-F1-14 |
| 3 | `git status` limpio al cerrar cada jornada, sin archivos sin seguimiento | AC-F1-07, 08 |
| 4 | Sin `TODO` sin ticket ni secretos | AC-F1-09 |
| 5 | Contratos tocados con versión registrada en el VersionRegistry | AC-F1-10 |
| 6 | Decisión registrada para cada desviación del contrato | AC-F1-11 |
| 7 | Documentación actualizada en el mismo cambio | AC-F1-12 |
| 8 | Arquitectura: factory única, imports y dependencias respetados | AC-F1-02, 05, 13 |
| 9 | Inmutabilidad: sin `float`, `list` ni `dict` mutables | AC-F1-01, 06 |
| 10 | Sin `.bak`, logs ni archivos temporales | AC-F1-09 |
| 11 | **Sin cita en el arranque** | — |
| 12 | Ramas de vida corta con merge squash a la rama principal | AC-F1-15 |

## 3. Incumplimientos y dudas que ya se conocen

1. **G-16 a G-19 / DoD 6:** las decisiones P-01 a P-15 están en el documento de decisiones propuestas, sin firma.
2. **G-18:** el arranque considera una violación escribir código antes de cerrar F0 y sin la autorización C-15. La propietaria autorizó de forma expresa los pasos 1 y 2; los siguientes se hicieron en la misma línea de trabajo, sin una autorización nueva por escrito, y F0 sigue abierta. Conviene que la propietaria lo deje registrado.
3. **G-23:** pendiente de comprobar con `Select-String -Path tests -Pattern "skip|xfail" -Recurse`.
4. **G-24 / P-06:** `pytest` como dependencia de desarrollo sigue sin decisión; medir la cobertura (DoD 2) exigiría `pytest-cov`, otra decisión.

## 4. Para ratificar

| Elemento | Resolución de la propietaria | Fecha | Observaciones |
| --- | --- | --- | --- |
| Guardrails G-01 a G-29, tal como se reconstruyen aquí | | | |
| Definition of Done, puntos 1 a 12 (el 11 sin definir) | | | |
| Redactar los textos sin cita (G-06, G-17, G-19, G-28, G-29, DoD 11) | | | |
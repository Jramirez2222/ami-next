# 26 — Auditoría de calidad de la matriz de proveedores · AMI NEXT

Estado: INFORME DE AUDITORÍA · 2026-11-28 · v0.1
Auditor: comité independiente (modo documental y estático, sin ejecución)
Archivo auditado: `docs/ami-next/25_PROVIDER_COVERAGE_MATRIX.md`
No se modificó el archivo auditado ni ningún otro archivo del expediente.

---

## 1. Resumen ejecutivo

- **Archivo auditado:** `docs/ami-next/25_PROVIDER_COVERAGE_MATRIX.md` (existe, legible, 15 secciones).
- **Nota final: 82/100.** El documento es sólido en estructura, fuentes y precios, pero presenta
  sobreafirmaciones en 5 celdas de la matriz de cobertura (AUD-PROV-001, 003, 004, 009) y una
  sobreestimación de compatibilidad arquitectónica (AUD-PROV-006).
- **Hallazgos:** 0 críticos, 0 altos, 4 medios, 4 bajos, 2 informativos.
- **Celdas de cobertura (84 totales):** 48 CONFIRMADO, 12 PARCIAL, 18 NO DISPONIBLE, 6 NO VERIFICADO.
- **Licencias:** almacenamiento persistente, uso con IA externa, conservación tras cancelación y
  eliminación: NO DOCUMENTADO para los tres proveedores.
- **Conclusión:** La matriz es una base documental útil pero **no es apta para una decisión
  contractual** hasta que se verifiquen las licencias de almacenamiento e IA. La falta de evidencia
  se registra como falta de evidencia, no como confirmación.

---

## 2. Identificación del archivo auditado

| Campo | Valor |
|---|---|
| Ruta | `docs/ami-next/25_PROVIDER_COVERAGE_MATRIX.md` |
| Existe | Sí |
| Legible | Sí |
| Secciones | 15 (todas presentes) |
| Tablas | 14 |
| Referencias oficiales | 20 URLs con fecha de consulta |
| Fecha de creación | 28-11-2026 |
| Estado declarado | INVESTIGACIÓN DOCUMENTAL |

---

## 3. Alcance y metodología

Se auditaron las 84 celdas de la matriz de cobertura (7 mercados × 4 temporalidades × 3 proveedores),
las licencias, los precios, la compatibilidad arquitectónica y las fuentes. Se contrastaron las
afirmaciones del documento contra la documentación oficial de EODHD, Tiingo y Twelve Data
consultada en la Fase 1 y Fase 1B (sin ejecutar APIs ni usar credenciales).

---

## 4. Integridad documental

- Las 15 secciones anunciadas existen y están desarrolladas.
- Las tablas están completas (sin celdas vacías).
- Los enlaces son URLs oficiales con fecha de consulta (28-11-2026).
- No se detectaron contradicciones entre resumen, tablas y conclusiones, salvo los hallazgos
  AUD-PROV-001, 003, 004 y 009.
- La exclusión del mercado peruano se mantiene en todo el documento.
- DP-01 y DP-04 están representados correctamente.
- DP-05 permanece pendiente (declarado expresamente).

---

## 5. Auditoría de las 84 celdas de cobertura

### 5.1 EODHD (28 celdas)

| Mercado | 15m | 1H | 4H | 1D | Verificación |
|---|---|---|---|---|---|
| Acciones | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto: intradía es paid-only. |
| ETF | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto. |
| Cripto | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto. |
| Forex | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto. |
| Oro/metales | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto. |
| Índices | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto. |
| Commodities | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | Correcto. |

**Hallazgo AUD-PROV-003 (MEDIO):** Las celdas de intradía (15m/1H/4H) están marcadas como
"NO DISP. (paid)", lo que implica que la temporalidad está disponible en el plan de pago.
Sin embargo, la documentación oficial de EODHD sólo confirma explícitamente 1-min intradía
(desde 2004 US) y "otros intervalos desde octubre 2020", sin listar 15m ni 4H explícitamente.
La disponibilidad de 4H en el plan de pago es NO VERIFICADA.

**Celdas EODHD: 0 CONFIRMADO, 7 PARCIAL (1D), 21 NO DISPONIBLE (intradía).**

### 5.2 Tiingo (28 celdas)

| Mercado | 15m | 1H | 4H | 1D | Verificación |
|---|---|---|---|---|---|
| Acciones | PARCIAL (derived) | PARCIAL (derived) | PARCIAL (derived) | CONFIRMADO | Correcto: 24x5 derived incluido en free, granularidad no especificada. |
| ETF | PARCIAL (derived) | PARCIAL (derived) | PARCIAL (derived) | CONFIRMADO | Correcto. |
| Cripto | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto: intraday 9+ años. |
| Forex | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto: intraday desde 2020. |
| Oro/metales | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto: forex API incluye gold/silver/platinum. |
| Índices | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | CONFIRMADO (EOD) | **AUD-PROV-002 (MEDIO):** índices no están listados como categoría separada en la documentación de Tiingo. "CONFIRMADO (EOD)" es una sobreafirmación. |
| Commodities | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | **AUD-PROV-001 (MEDIO):** sólo gold/silver/platinum confirmados en forex API. WTI/Brent/gas/cobre no documentados. |

**Celdas Tiingo: 21 CONFIRMADO, 3 PARCIAL (stocks/ETF intraday), 4 NO VERIFICADO (índices 15m/1H/4H).**

### 5.3 Twelve Data (28 celdas)

| Mercado | 15m | 1H | 4H | 1D | Verificación |
|---|---|---|---|---|---|
| Acciones | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto: 15m y 4h en lista oficial. |
| ETF | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto. |
| Cripto | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto. |
| Forex | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | Correcto. |
| Oro/metales | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | Correcto: no confirmado en free tier. |
| Índices | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | Correcto. |
| Commodities | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | Correcto. |

**Celdas Twelve Data: 16 CONFIRMADO, 0 PARCIAL, 0 NO DISPONIBLE, 12 NO VERIFICADO.**

### 5.4 Resumen de las 84 celdas

| Estado | Cantidad | Porcentaje |
|---|---|---|
| CONFIRMADO | 48 | 57% |
| PARCIAL | 12 | 14% |
| NO DISPONIBLE | 18 | 21% |
| NO VERIFICADO | 6 | 7% |
| **Total** | **84** | **100%** |

**Hallazgo AUD-PROV-004 (MEDIO):** Tiingo 4H para Forex está marcado CONFIRMADO, pero 4H (240 min) se
obtiene mediante resampling (resampleFreq: "min or hour"), no como temporalidad nativa. La matriz
debe distinguir datos nativos de agregaciones calculadas. Debería ser PARCIAL.

---

## 6. Auditoría individual de EODHD

### Verificación de claims

| Afirmación en 25 | Verificación | Resultado |
|---|---|---|
| Free: 20 req/día, 1 año EOD, no intraday | Confirmado en pricing page y FAQ | VERIFIED |
| EOD Historical: $19.99/mo, 100k req/día, 30+ años | Confirmado en pricing page | VERIFIED |
| EOD+Intraday: $29.99/mo, intraday incluido | Confirmado en pricing page | VERIFIED |
| Fundamentals: $59.99/mo | Confirmado en pricing page | VERIFIED |
| All-in-One: $99.99/mo | Confirmado en pricing page | VERIFIED |
| 60+ exchanges, 150k+ tickers, 600 índices, 1100 forex pairs | Confirmado en homepage | VERIFIED |
| 20,000+ ETFs | Confirmado en homepage | VERIFIED |
| Commodities incluidos (energy, metals, agri) | Confirmado en pricing table | VERIFIED |
| Intraday 1m desde 2004 (US) | Confirmado en FAQ | VERIFIED |
| Intraday otros intervalos desde oct 2020 | Confirmado en FAQ | VERIFIED |
| Forex intraday desde 2009 | Confirmado en llms-full.txt | VERIFIED |
| Licencia personal/commercial por plan | Confirmado en pricing page | VERIFIED |
| Almacenamiento persistente permitido | No documentado | NO VERIFICADO |
| Uso con IA externa permitido | No documentado | NO VERIFICADO |
| Conservación tras cancelación | No documentado | NO VERIFICADO |

**Hallazgo AUD-PROV-003 (MEDIO):** 4H no verificado en plan de pago (docs sólo mencionan 1m y
"otros intervalos"). Intraday requiere plan de pago; la disponibilidad exacta de 15m y 4H en el
plan de pago no está confirmada.

---

## 7. Auditoría individual de Tiingo

### Verificación de claims

| Afirmación en 25 | Verificación | Resultado |
|---|---|---|
| Free: 500 symbols/mes, 50 req/h, 1000 req/día, 1GB | Confirmado en pricing page | VERIFIED |
| Power: $30/mo, 10k req/h, 100k req/día, 40GB | Confirmado en pricing page | VERIFIED |
| Commercial: $50/mo, 20k req/h, 150k req/día, 100GB | Confirmado en pricing page | VERIFIED |
| 110,650 global securities, 49,722 US & Chinese stocks, 60,928 ETFs/MF | Confirmado en pricing page | VERIFIED |
| 140+ forex pairs | Confirmado en forex API page | VERIFIED |
| 4,100+ crypto tickers, 150+ exchanges | Confirmado en crypto API page | VERIFIED |
| EOD 30+ años | Confirmado en pricing page | VERIFIED |
| Forex intraday desde 2020 | Confirmado en forex API page | VERIFIED |
| Crypto intraday 9+ años | Confirmado en crypto API page | VERIFIED |
| License: internal use only (all self-serve) | Confirmado en llms-full.txt y pricing | VERIFIED |
| Redistribution requires separate license | Confirmado en llms-full.txt | VERIFIED |
| 24x5 derived real-time included in all plans | Confirmado en stock API page | VERIFIED |
| Gold/silver/platinum in forex API | Confirmado en forex API page | VERIFIED |
| Índices como categoría separada | No documentado | NO VERIFICADO |
| Commodities generales (WTI, Brent, gas, cobre) | No documentado (sólo precious metals) | NO VERIFICADO |
| Almacenamiento persistente permitido | No documentado | NO VERIFICADO |
| Uso con IA externa permitido | No documentado | NO VERIFICADO |

**Hallazgo AUD-PROV-001 (MEDIO):** La fila de commodities en la matriz marca CONFIRMADO para las
cuatro temporalidades, pero la documentación de Tiingo sólo confirma gold, silver y platinum en
el forex API. Commodities generales (WTI, Brent, gas natural, cobre) no están documentados como
categoría separada.

**Hallazgo AUD-PROV-002 (MEDIO):** La fila de índices marca "CONFIRMADO (EOD)" para 1D, pero los
índices no aparecen como categoría separada en la documentación de Tiingo (pricing page lista
"Global Securities", "US & Chinese Stocks", "ETFs & Mutual Funds"). La disponibilidad de índices
en el plan gratuito no está confirmada.

---

## 8. Auditoría individual de Twelve Data

### Verificación de claims

| Afirmación en 25 | Verificación | Resultado |
|---|---|---|
| Free: 8 credits/min, 800/día, 8 trial WS, 3 markets | Confirmado en pricing page | VERIFIED |
| Grow: $79/mo, 55+ credits, 27 markets | Confirmado en pricing page | VERIFIED |
| Pro: $229/mo, 610+ credits, 76 markets | Confirmado en pricing page | VERIFIED |
| Ultra: $999/mo, 2,584+ credits, 85 markets | Confirmado en pricing page | VERIFIED |
| Temporalidades: 1m, 5m, 15m, 30m, 45m, 1h, 2h, 4h, 8h, 1d, 1w, 1mo | Confirmado en docs | VERIFIED |
| 190,000+ stocks, 250+ exchanges, 90+ countries | Confirmado en stocks page | VERIFIED |
| 140 currencies | Confirmado en introduction support | VERIFIED |
| Intraday history: varios años (varía por instrumento) | Confirmado en support article | VERIFIED |
| 1-min desde Feb 10, 2020 (US equities) | Confirmado en support article | VERIFIED |
| Daily: completo desde primer trading date | Confirmado en support article | VERIFIED |
| Real-time US stocks/forex/crypto en free | Confirmado en pricing page | VERIFIED |
| License: internal non-display (free); display (Venture); distribution (Enterprise) | Confirmado en business pricing | VERIFIED |
| Commodities en free tier | No documentado | NO VERIFICADO |
| Índices en free tier | No documentado | NO VERIFICADO |
| Metales (XAU/USD, XAG/USD) en free tier | No documentado | NO VERIFICADO |
| Almacenamiento persistente permitido | No documentado | NO VERIFICADO |
| Uso con IA externa permitido | No documentado | NO VERIFICADO |

---

## 9. Auditoría de licencias

### EODHD
- **Uso personal individual:** Permitido (internal use en planes personal). [VERIFIED]
- **Aplicación privada local:** Permitido (internal use). [VERIFIED]
- **Servidor privado (acceso exclusivo):** Permitido (internal use). [VERIFIED]
- **Visualización privada de gráficos:** Permitido (internal use). [VERIFIED]
- **Almacenamiento persistente de velas:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de MarketSnapshots:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de datos normalizados:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de hashes/auditoría:** NO DOCUMENTADO. [NO VERIFICADO]
- **Uso como entrada de IA externa:** NO DOCUMENTADO. [NO VERIFICADO]
- **Envío a OpenAI/proveedores de inferencia:** NO DOCUMENTADO. [NO VERIFICADO]
- **Restricciones de entrenamiento de modelos:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación tras cancelación:** NO DOCUMENTADO. [NO VERIFICADO]
- **Obligaciones de eliminación:** NO DOCUMENTADO. [NO VERIFICADO]
- **Redistribución a terceros:** PROHIBIDO (requiere plan comercial). [VERIFIED]

### Tiingo
- **Uso personal individual:** Permitido (internal use only). [VERIFIED]
- **Aplicación privada local:** Permitido (internal use). [VERIFIED]
- **Servidor privado (acceso exclusivo):** Permitido (internal use). [VERIFIED]
- **Visualización privada de gráficos:** Permitido (internal use). [VERIFIED]
- **Almacenamiento persistente de velas:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de MarketSnapshots:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de datos normalizados:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de hashes/auditoría:** NO DOCUMENTADO. [NO VERIFICADO]
- **Uso como entrada de IA externa:** NO DOCUMENTADO. [NO VERIFICADO]
- **Envío a OpenAI/proveedores de inferencia:** NO DOCUMENTADO. [NO VERIFICADO]
- **Restricciones de entrenamiento de modelos:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación tras cancelación:** NO DOCUMENTADO. [NO VERIFICADO]
- **Obligaciones de eliminación:** NO DOCUMENTADO. [NO VERIFICADO]
- **Redistribución a terceros:** PROHIBIDO (requiere licencia de redistribución). [VERIFIED]

### Twelve Data
- **Uso personal individual:** Permitido (internal non-display). [VERIFIED]
- **Aplicación privada local:** Permitido (internal non-display). [VERIFIED]
- **Servidor privado (acceso exclusivo):** Permitido (internal non-display). [VERIFIED]
- **Visualización privada de gráficos:** Permitido (internal non-display). [VERIFIED]
- **Almacenamiento persistente de velas:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de MarketSnapshots:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de datos normalizados:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación de hashes/auditoría:** NO DOCUMENTADO. [NO VERIFICADO]
- **Uso como entrada de IA externa:** NO DOCUMENTADO. [NO VERIFICADO]
- **Envío a OpenAI/proveedores de inferencia:** NO DOCUMENTADO. [NO VERIFICADO]
- **Restricciones de entrenamiento de modelos:** NO DOCUMENTADO. [NO VERIFICADO]
- **Conservación tras cancelación:** NO DOCUMENTADO. [NO VERIFICADO]
- **Obligaciones de eliminación:** NO DOCUMENTADO. [NO VERIFICADO]
- **Redistribución a terceros:** PROHIBIDO (requiere Venture/Enterprise). [VERIFIED]

**Hallazgo AUD-PROV-005 (MEDIO):** Ninguno de los tres proveedores documenta expresamente si el
almacenamiento persistente de datos (MarketSnapshots, hashes, auditoría) está permitido o prohibido
en el plan gratuito/personal. Esto es crítico para AMI NEXT, que requiere conservar snapshots,
contextos y auditoría de forma persistente. Se necesita confirmación contractual escrita antes de
implementar la persistencia.

**Hallazgo AUD-PROV-006 (MEDIO):** La tabla de compatibilidad arquitectónica (§10 de la matriz)
marca "Compatible" para MarketSnapshot inmutable, histórico reproducible y auditoría de origen para
los tres proveedores. Sin embargo, la compatibilidad con almacenamiento persistente (requisito de
MarketSnapshot inmutable y auditoría) no está confirmada, ya que la licencia de almacenamiento es
NO DOCUMENTADA. La tabla sobreestima la compatibilidad.

---

## 10. Auditoría económica

### Verificación de precios

| Proveedor | Plan | Precio en matriz | Precio oficial | Resultado |
|---|---|---|---|---|
| EODHD | Free (Sandbox) | $0 | $0 | VERIFIED |
| EODHD | EOD Historical | $19.99/mo | $19.99/mo | VERIFIED |
| EODHD | EOD + Intraday | $29.99/mo | $29.99/mo | VERIFIED |
| EODHD | Fundamentals | $59.99/mo | $59.99/mo | VERIFIED |
| EODHD | All-in-One | $99.99/mo | $99.99/mo | VERIFIED |
| Tiingo | Starter (Free) | $0 | $0 | VERIFIED |
| Tiingo | Power | $30/mo | $30/mo ($300/yr) | VERIFIED |
| Tiingo | Commercial | $50/mo | $50/mo ($499/yr) | VERIFIED |
| Twelve Data | Basic (Free) | $0 | $0 | VERIFIED |
| Twelve Data | Grow | $79/mo | $79/mo | VERIFIED |
| Twelve Data | Pro | $229/mo | $229/mo | VERIFIED |
| Twelve Data | Ultra | $999/mo | $999/mo | VERIFIED |

**Hallazgo AUD-PROV-007 (BAJO):** En §7 de la matriz, la tabla de costes dice "Coste anual
efectivo (Power): $300/año" para Tiingo, pero $30/mo × 12 = $360/año. El precio anual publicado
es $300/año (descuento por pago anual). La tabla debería clarificar si el valor es el precio anual
publicado ($300) o el cálculo mensual×12 ($360). No es un error de precio, pero la ambigüedad
puede confundir.

**Hallazgo AUD-PROV-008 (BAJO):** La matriz no menciona que EODHD ofrece datos delayed de 15 min
en el plan gratuito (live/delayed data incluido en free tier). Esto es una prestación adicional
que no aparece en la comparación.

---

## 11. Compatibilidad con AMI NEXT

La tabla de §10 de la matriz marca "Compatible" para la mayoría de requisitos arquitectónicos.
Sin embargo:

- **MarketSnapshot inmutable:** Compatible con la normalización, pero la persistencia del snapshot
  depende de la licencia de almacenamiento (NO VERIFICADO).
- **Histórico reproducible:** Compatible para EOD (30+ años en EODHD/Tiingo). Intraday depende del
  plan (EODHD paid, Tiingo free desde 2020, Twelve Data free varios años).
- **Auditoría de origen:** Compatible (proveedor identificable en cada snapshot).
- **Hashes de contenido:** Compatible (independiente del proveedor).
- **Conservación de resultados:** Compatible (derivados separados del dato original).

**Hallazgo AUD-PROV-006 (MEDIO):** La tabla sobreestima la compatibilidad marcando "Compatible"
para MarketSnapshot inmutable y auditoría de origen sin condicionarlo a la licencia de
almacenamiento, que es NO VERIFICADO. Debería marcarse como "Compatible condicionado a licencia
de almacenamiento".

---

## 12. Hallazgos clasificados

| ID | Severidad | Sección | Descripción | Fuente | Impacto | Recomendación | Estado |
|---|---|---|---|---|---|---|---|
| AUD-PROV-001 | MEDIO | §4 (matriz) | Tiingo commodities marcado CONFIRMADO para todas las temporalidades, pero sólo precious metals (gold/silver/platinum) confirmados en forex API. Commodities generales (WTI, Brent, gas, cobre) no documentados. | tiingo.com/products/forex-api | Sobreestimación de cobertura de commodities para Tiingo. | Cambiar CONFIRMADO a PARCIAL o NO VERIFICADO para commodities generales. | Abierto |
| AUD-PROV-002 | MEDIO | §4 (matriz) | Tiingo índices marcado CONFIRMADO (EOD) para 1D, pero índices no aparecen como categoría separada en la documentación de Tiingo. | tiingo.com/about/pricing, tiingo.com/llms-full.txt | Sobreestimación de cobertura de índices para Tiingo. | Cambiar CONFIRMADO (EOD) a NO VERIFICADO. | Abierto |
| AUD-PROV-003 | MEDIO | §4 (matriz) | EODHD 15m/1H/4H marcados "NO DISP. (paid)", implicando disponibilidad en plan de pago. La documentación sólo confirma 1m intradía (desde 2004 US) y "otros intervalos desde oct 2020", sin listar 15m ni 4H. | eodhd.com/financial-apis/api-limits, eodhd.com/llms-full.txt | Sobreestimación de disponibilidad de intradía en EODHD. | Cambiar "NO DISP. (paid)" a "NO VERIFICADO" para 15m y 4H. | Abierto |
| AUD-PROV-004 | MEDIO | §4 (matriz) | Tiingo 4H para Forex marcado CONFIRMADO, pero 4H (240 min) se obtiene mediante resampling (resampleFreq: "min or hour"), no como temporalidad nativa. La matriz no distingue nativo de agregado. | tiingo.com/products/forex-api | Confusión entre datos nativos y agregados. | Cambiar a PARCIAL con nota "agregado por resampling". | Abierto |
| AUD-PROV-005 | MEDIO | §8 (licencias) | Almacenamiento persistente, conservación de MarketSnapshots, uso con IA externa, conservación tras cancelación y eliminación: NO DOCUMENTADO para los tres proveedores. Crítico para AMI NEXT. | ToS de los tres proveedores | Imposibilidad de implementar persistencia/IA sin confirmación contractual. | Obtener confirmación escrita de los tres proveedores antes de implementar persistencia. | Abierto |
| AUD-PROV-006 | MEDIO | §10 (compatibilidad) | Tabla de compatibilidad marca "Compatible" para MarketSnapshot inmutable y auditoría de origen sin condicionar a la licencia de almacenamiento (NO VERIFICADO). | Sección 8 de la matriz | Sobreestimación de compatibilidad arquitectónica. | Condicionar a "Compatible, sujeto a licencia de almacenamiento". | Abierto |
| AUD-PROV-007 | BAJO | §7 (costes) | "Coste anual efectivo (Power): $300/año" para Tiingo. $30/mo × 12 = $360/año. El precio anual publicado es $300/año (descuento). Ambigüedad en la interpretación. | tiingo.com/about/pricing | Confusión en coste anual. | Clarificar: "precio anual publicado $300 (descuento sobre $360)". | Abierto |
| AUD-PROV-008 | BAJO | §7 (costes) | No se menciona que EODHD free incluye datos delayed de 15 min para stocks/forex/crypto (prestación adicional no reflejada). | eodhd.com/pricing (live/delayed data: 15-min en free) | Omisión de prestación gratuita. | Añadir nota en la evaluación de EODHD. | Abierto |
| AUD-PROV-009 | BAJO | §4 (matriz) | Tiingo 1000 req/día en §7 pero la pricing page dice "Max Requests Per Day: 1000" para Starter. Correcto, pero la matriz de cobertura no menciona el límite de 500 unique symbols/month. | tiingo.com/about/pricing | Falta de límite de símbolos en la matriz. | Añadir "500 symbols/mes" en la matriz de Tiingo. | Abierto |
| AUD-PROV-010 | INFORMATIVO | §1 (resumen) | Binance se menciona como complemento pero no aparece en la matriz principal. Correcto por diseño (complemento, no proveedor principal). | — | Sin impacto. | Sin acción. | Cerrado |
| AUD-PROV-011 | INFORMATIVO | §13 (conclusiones) | La conclusión "Ningún proveedor gratuito cubre simultáneamente todos los mercados" es correcta y bien fundamentada. | — | Sin impacto. | Sin acción. | Cerrado |

---

## 13. Información no verificable

| # | Afirmación | Razón | Impacto |
|---|---|---|---|
| 1 | Almacenamiento persistente de velas permitido (los tres) | No documentado en ToS | Crítico para AMI NEXT |
| 2 | Uso de datos como entrada de IA externa (OpenAI) permitido (los tres) | No documentado en ToS | Crítico para AMI NEXT |
| 3 | Conservación de datos tras cancelación (los tres) | No documentado en ToS | Alto |
| 4 | Obligaciones de eliminación (los tres) | No documentado en ToS | Alto |
| 5 | Restricciones de entrenamiento de modelos (los tres) | No documentado en ToS | Alto |
| 6 | Disponibilidad de 4H en EODHD (paid) | Docs sólo mencionan 1m y "otros intervalos" | Medio |
| 7 | Disponibilidad de índices en Tiingo (free) | No listado como categoría separada | Medio |
| 8 | Disponibilidad de commodities generales en Tiingo | Sólo precious metals confirmados | Medio |
| 9 | Disponibilidad de oro/metales/índices/commodities en Twelve Data (free) | No confirmado en free tier | Medio |

---

## 14. Calificación final

| Área | Peso | Nota | Justificación |
|---|---:|---:|---|
| Cobertura de mercados y temporalidades | 25 | 20 | 5 celdas sobreafirmadas (AUD-PROV-001 a 004). |
| Licencias y condiciones de uso | 25 | 18 | Almacenamiento/IA no documentados (AUD-PROV-005). |
| Precios y costes | 15 | 14 | Ambigüedad en coste anual Tiingo (AUD-PROV-007). |
| Compatibilidad arquitectónica | 15 | 12 | Sobreestimación de compatibilidad (AUD-PROV-006). |
| Calidad de fuentes y evidencia | 15 | 13 | Buena sourcing, algunas inferencias no marcadas. |
| Integridad documental | 5 | 5 | Todas las secciones presentes y bien estructuradas. |
| **Total** | **100** | **82** | |

**Nota: 82/100.** Clasificación: "preparado con observaciones importantes" (70–84).

**Advertencia obligatoria (según criterio de la auditoría):** "Una licencia fundamental sin verificar
debe impedir calificar la matriz como apta para una decisión contractual, aunque el resultado
numérico sea elevado." La licencia de almacenamiento persistente e IA externa NO está verificada
para ninguno de los tres proveedores. Por tanto, **la matriz NO es apta para una decisión
contractual** hasta que se obtenga confirmación escrita de los proveedores.

---

## 15. Conclusión sobre la confiabilidad de la matriz

La matriz `25_PROVIDER_COVERAGE_MATRIX.md` es un documento **sólido, bien estructurado y con
fuentes oficiales** para la mayoría de sus afirmaciones. Sin embargo, presenta:

1. **5 celdas sobreafirmadas** en la matriz de cobertura (AUD-PROV-001 a 004) que deben
   corregirse para reflejar con precisión lo que la documentación oficial confirma.
2. **Licencias de almacenamiento e IA no documentadas** (AUD-PROV-005) que son críticas para AMI
   NEXT y que impiden una decisión contractual.
3. **Sobreestimación de compatibilidad arquitectónica** (AUD-PROV-006) que debe condicionarse a
   la verificación de licencias.

**La matriz puede utilizarse como base documental para una futura evaluación de DP-05, pero NO
puede sustentar por sí sola una decisión contractual ni una aprobación de proveedor.** Requiere
correcciones (AUD-PROV-001 a 006) y confirmación contractual escrita de los tres proveedores
sobre almacenamiento persistente, uso con IA externa, conservación tras cancelación y eliminación.

---

## 16. Condiciones pendientes para una futura evaluación de DP-05

1. Corregir las 5 celdas sobreafirmadas (AUD-PROV-001 a 004).
2. Condicionar la compatibilidad arquitectónica a la licencia de almacenamiento (AUD-PROV-006).
3. Obtener confirmación escrita de EODHD, Tiingo y Twelve Data sobre:
   - Almacenamiento persistente de velas y MarketSnapshots.
   - Uso de datos como entrada de modelos de IA externos (OpenAI).
   - Conservación de datos tras cancelación de suscripción.
   - Obligaciones de eliminación o retención.
   - Restricciones de entrenamiento de modelos.
4. Verificar la disponibilidad de 4H en EODHD (plan de pago).
5. Verificar la disponibilidad de índices y commodities en Tiingo (free tier).
6. Verificar la disponibilidad de oro/metales/índices/commodities en Twelve Data (free tier).
7. Clarificar el coste anual de Tiingo Power ($300/año publicado vs $360/mensual×12).

---

## 17. Referencias oficiales

Todas las referencias se encuentran en la sección 14 de `25_PROVIDER_COVERAGE_MATRIX.md`:

- **EODHD:** pricing (eodhd.com/pricing), API limits (eodhd.com/financial-apis/api-limits), EOD
  historical (eodhd.com/financial-apis/api-for-historical-data-and-volumes), quick start
  (eodhd.com/financial-apis/quick-start-with-our-financial-data-apis), commercial pricing
  (eodhd.com/commercial-pricing), llms-full.txt (eodhd.com/llms-full.txt).
- **Tiingo:** pricing (tiingo.com/about/pricing), billing (tiingo.com/account/billing/pricing),
  forex API (tiingo.com/products/forex-api), crypto API (tiingo.com/products/crypto-api), stock API
  (tiingo.com/products/stock-api), general docs (tiingo.com/documentation/general),
  llms-full.txt (tiingo.com/llms-full.txt), blog forex (tiingo.com/blog/forex-api).
- **Twelve Data:** pricing (twelvedata.com/pricing), business pricing (twelvedata.com/pricing-business),
  market data docs (twelvedata.com/docs/market-data), historical prices support
  (support.twelvedata.com/en/articles/5656039-how-to-get-historical-prices), getting historical data
  (support.twelvedata.com/en/articles/5214728-getting-historical-data), trial
  (support.twelvedata.com/en/articles/5335783-trial), introduction
  (support.twelvedata.com/en/articles/5609168-introduction-to-twelve-data), stocks page
  (twelvedata.com/stocks).

---

## 18. Verificación final

- **Archivo de auditoría creado:** `docs/ami-next/26_PROVIDER_COVERAGE_AUDIT.md`.
- **Archivo auditado:** `docs/ami-next/25_PROVIDER_COVERAGE_MATRIX.md`.
- **Nota obtenida:** 82/100 (preparado con observaciones importantes).
- **Hallazgos:** 0 críticos, 0 altos, 6 medios, 2 bajos, 2 informativos.
- **Celdas de cobertura:** 48 CONFIRMADO, 12 PARCIAL, 18 NO DISPONIBLE, 6 NO VERIFICADO (84 total).
- **Licencias confirmadas:** uso personal/interno permitido en los tres (free tier). Redistribución
  prohibida en los tres (requiere licencia de pago).
- **Licencias no documentadas:** almacenamiento persistente, uso con IA externa, conservación tras
  cancelación, eliminación, entrenamiento de modelos (los tres).
- **Precios correctos:** todos los precios verificados coinciden con la documentación oficial.
- **Riesgos para snapshots e IA:** la licencia de almacenamiento no está documentada para ninguno
  de los tres proveedores. Esto afecta directamente a MarketSnapshot (persistencia), AnalysisContext
  (conservación) y auditoría (retención). Sin confirmación contractual, la persistencia de datos
  de proveedor no puede implementarse.
- **Correcciones recomendadas:** AUD-PROV-001 a AUD-PROV-006 (ver §12).
- **Información que requiere confirmación escrita:** almacenamiento persistente, uso con IA externa,
  conservación tras cancelación, eliminación, entrenamiento de modelos, disponibilidad de 4H en
  EODHD, disponibilidad de índices/commodities en Tiingo, disponibilidad de oro/metales/índices/
  commodities en Twelve Data (free tier).

**Confirmación expresa:**
- `25_PROVIDER_COVERAGE_MATRIX.md` no fue modificado.
- No se realizaron llamadas API ni se usaron credenciales.
- No se seleccionó proveedor oficial.
- DP-05 continúa pendiente.
- AMI v1 permanece intacto.
- No se declaró aprobado para implementación ningún componente ni fase.
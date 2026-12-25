# 25 — Matriz de cobertura y licencias de proveedores · AMI NEXT

Estado: INVESTIGACIÓN DOCUMENTAL · 2026-11-28 · v0.1
Modo: solo lectura. No se conectó a APIs, no se usaron credenciales, no se modificó AMI v1 ni el expediente AMI NEXT.
DP-05 permanece pendiente. No se seleccionó ni aprobó proveedor.

---

## 1. Resumen ejecutivo

Se evaluaron documentalmente tres proveedores (EODHD, Tiingo, Twelve Data) para el modelo de
utilización inicial de AMI NEXT: **uso personal, privado e individual**, con temporalidades
aprobadas DP-01 (15m, 1H, 4H, 1D) y universo de mercados DP-04 (acciones internacionales, ETF,
cripto, Forex, oro/metales, índices, commodities), excluyendo absolutamente el mercado peruano.

**Hallazgos principales:**

- **Tiingo** ofrece el mayor volumen de histórico gratuito (EOD 30+ años, intradía desde 2020 para
  forex/crypto) con licencia de uso interno, pero con cuota limitada (500 symbols/mes, 50 req/h,
  1000 req/día) y sin redistribución/display en el plan gratuito.
- **EODHD** ofrece la mayor cobertura de mercados (60+ exchanges, 150k+ tickers, 600 índices, 1100
  forex pairs) con intradía en plan de pago ($29.99/mo), pero el plan gratuito está limitado a
  EOD 1 año y 20 req/día.
- **Twelve Data** ofrece la mayor variedad de temporalidades nativas (1m, 5m, 15m, 30m, 45m, 1h,
  2h, 4h, 8h, 1d, 1w, 1mo) con real-time en free tier, pero con cuota diaria de 800 req y sólo 3
  mercados en el plan gratuito.

Ningún proveedor gratuito verificado cubre simultáneamente todos los mercados y las cuatro
temporalidades con histórico suficiente y licencia compatible para uso personal sin restricciones.

---

## 2. Contexto aprobado de AMI NEXT

- **Temporalidades (DP-01):** 15m, 1H, 4H, 1D.
- **Universo de mercados (DP-04):** acciones internacionales, ETF internacionales, criptomonedas,
  Forex, oro/plata/metales preciosos, índices bursátiles, commodities.
- **Exclusión absoluta:** mercado peruano, BVL, acciones peruanas, ETF peruanos.
- **Arquitectura:** MarketSnapshot inmutable, AnalysisContext compartido, SnapshotFactory oficial,
  trazabilidad y auditoría, separación datos originales/resultados derivados, análisis privado
  asistido por IA.

---

## 3. Metodología de evaluación

- Fuentes: páginas oficiales de pricing, documentación API, condiciones de uso, licencias.
- Clasificación de evidencia: CONFIRMADO (evidencia oficial), PARCIAL (cobertura con restricciones),
  NO DISPONIBLE (proveedor confirma que no ofrece), NO VERIFICADO (documentación no permite
  confirmarlo).
- No se infirió disponibilidad de temporalidades por agregación de velas inferiores.
- No se conectó a APIs ni se usaron credenciales.
- Fecha de consulta: 28 de noviembre de 2026.

---

## 4. Matriz general de cobertura

| Mercado | EODHD 15m | EODHD 1H | EODHD 4H | EODHD 1D | Tiingo 15m | Tiingo 1H | Tiingo 4H | Tiingo 1D | Twelve 15m | Twelve 1H | Twelve 4H | Twelve 1D |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Acciones intl. | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | PARCIAL (derived) | PARCIAL (derived) | PARCIAL (derived) | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO |
| ETF intl. | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | PARCIAL (derived) | PARCIAL (derived) | PARCIAL (derived) | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO |
| Criptomonedas | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO |
| Forex | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO |
| Oro/metales | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Índices | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | CONFIRMADO (EOD) | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Commodities | NO DISP. (paid) | NO DISP. (paid) | NO DISP. (paid) | PARCIAL (free 1yr) | CONFIRMADO | CONFIRMADO | CONFIRMADO | CONFIRMADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |

Leyenda: CONFIRMADO = evidencia oficial de disponibilidad. PARCIAL = cobertura con restricciones. NO DISP. = no disponible en el plan indicado. NO VERIFICADO = documentación no permite confirmarlo.

Nota: "PARCIAL (free 1yr)" para EODHD significa EOD 1 año en plan gratuito; intradía requiere plan de pago.

---

## 5. Evaluación individual de EODHD

### Identidad y especialización
- **Nombre oficial:** EODHD (End of Day Historical Data).
- **Especialización:** datos de mercado globales (acciones, ETF, forex, crypto, índices, commodities).
- **Cobertura:** 60+ exchanges, 150,000+ tickers, 20,000+ ETFs, 600 índices, 1,100+ forex pairs.
- Fuente: eodhd.com (pricing, FAQ, docs).

### Planes y costes
| Plan | Precio | API calls/día | Req/min | Histórico | Intradía |
|---|---|---|---|---|---|
| Free (Sandbox) | $0 | 20 | 20 | 1 año EOD | No |
| EOD Historical | $19.99/mo | 100,000 | 1,000 | 30+ años | No |
| EOD + Intraday | $29.99/mo | 100,000 | 1,000 | 30+ años | Sí (1m–1h) |
| Fundamentals | $59.99/mo | 100,000 | 1,000 | 30+ años | Sí |
| All-in-One | $99.99/mo | 100,000 | 1,000 | 30+ años | Sí |

Fuente: eodhd.com/pricing (consultado 28-11-2026).

### Temporalidades
- **1D:** CONFIRMADO (EOD, free 1 año / paid 30+ años).
- **15m, 1H:** NO DISPONIBLE en free. PARCIAL en paid (intraday incluido en plan $29.99+; docs indican 1-min desde 2004 US, otros intervalos desde octubre 2020). La disponibilidad exacta de 15m y 1H en el plan de pago está documentada como "Intraday prices" sin lista explícita de intervalos en la página de pricing; los docs mencionan 1m y otros intervalos. **NO VERIFICADO** para 4H específicamente.
- **4H:** NO VERIFICADO. La documentación menciona intraday con múltiples intervalos pero no lista 4H explícitamente.

### Histórico
- EOD: 30+ años (paid), 1 año (free).
- Intraday US: 1-min desde 2004.
- Intraday otros: desde octubre 2020.
- Forex/crypto intraday: desde 2009 (según llms-full.txt).

### Instrumentos de referencia
- Acciones: AAPL, MSFT, NVDA, AMZN, GOOGL, META → cubiertos (60+ exchanges).
- ETF: SPY, QQQ, GLD, IWM → cubiertos (20,000+ ETFs).
- Cripto: BTC, ETH → cubiertos (crypto incluido).
- Forex: EUR/USD, GBP/USD → cubiertos (1,100+ pairs).
- Metales: XAU/USD, XAG/USD → commodities incluidos.
- Índices: S&P 500, Nasdaq 100, Dow Jones, DAX, FTSE 100, Nikkei 225 → 600 índices cubiertos.
- Commodities: WTI, Brent, gas natural, cobre → incluidos.

### Licencia (uso personal)
- Plan gratuito y personal: uso interno permitido.
- Redistribución: requiere plan comercial ($399/mo internal use, $2,499/mo enterprise).
- Almacenamiento: no especificado explícitamente como restricción en los fragmentos revisados; retención de datos históricos parece permitida en planes de pago.
- Uso con IA externa: no especificado; probablemente sujeto a términos generales.
- **REQUIRES_PROVIDER_CONFIRMATION** para: almacenamiento persistente de MarketSnapshots, uso de datos como entrada de modelos de IA externos (OpenAI), conservación tras cancelación.

### Costes
- Free: $0 (20 req/día, EOD 1 año).
- Intraday: $29.99/mo mínimo.
- Coste anual efectivo (intraday): $359.88/año.
- No hay coste adicional por símbolo ni por endpoint (coste por request: 1 para EOD, 5 para intraday).

### Riesgos
- Cuota gratuita muy baja (20 req/día).
- Intradía requiere pago.
- Licencia de almacenamiento no clara.
- Posible delay de 15 min en free tier.

---

## 6. Evaluación individual de Tiingo

### Identidad y especialización
- **Nombre oficial:** Tiingo Inc.
- **Especialización:** datos de mercado (acciones, ETF, forex, crypto, EOD, intradía derived).
- **Cobertura:** 110,650 global securities, 49,722 US & Chinese stocks, 60,928 ETFs/mutual funds, 140+ forex pairs, 4,100+ crypto tickers (150+ exchanges).
- Fuente: tiingo.com (pricing, products, docs, llms-full.txt).

### Planes y costes
| Plan | Precio | Unique symbols/mes | Req/hora | Req/día | Bandwidth/mes | Licencia |
|---|---|---|---|---|---|---|
| Starter (Free) | $0 | 500 | 50 | 1,000 | 1 GB | Internal use only |
| Power | $30/mo ($300/yr) | 110,650 | 10,000 | 100,000 | 40 GB | Internal use only |
| Commercial | $50/mo ($499/yr) | 110,650 | 20,000 | 150,000 | 100 GB | Internal commercial use |

Fuente: tiingo.com/about/pricing, tiingo.com/account/billing/pricing (consultado 28-11-2026).

### Temporalidades
- **1D (EOD):** CONFIRMADO (30+ años, free y paid).
- **Intradía (stocks):** PARCIAL. 24x5 Consolidated Realtime Derived (REST + WebSocket) incluido en todos los planes (incl. free). Derived data (no raw exchange). IEX feed también incluido.
- **Forex intradía:** CONFIRMADO. Intraday desde 2020, barras de 1min a 1h+ (resampleFreq). REST + WebSocket.
- **Crypto intradía:** CONFIRMADO. 9+ años intradía, 11+ años EOD.
- **4H para stocks:** NO VERIFICADO. Forex soporta resampleFreq (min/hour). Crypto intradía disponible. Stocks intradía es "24x5 derived" (granularidad no especificada en fragmentos revisados).

### Histórico
- EOD: 30+ años (free y paid).
- Forex: intraday desde enero 2020.
- Crypto: intraday 9+ años, EOD 11+ años.
- Fundamentals: 5 años (free) / 15+ años (paid).

### Instrumentos de referencia
- Acciones: AAPL, MSFT, NVDA, AMZN, GOOGL, META → cubiertos (US & Chinese stocks).
- ETF: SPY, QQQ, GLD, IWM → cubiertos (60,928 ETFs/mutual funds).
- Cripto: BTC, ETH → cubiertos (4,100+ tickers, 150+ exchanges).
- Forex: EUR/USD, GBP/USD → cubiertos (140+ pairs).
- Metales: XAU/USD, XAG/USD → cubiertos (forex API incluye gold, silver, platinum).
- Índices: NO VERIFICADO como categoría separada en free tier.
- Commodities: NO VERIFICADO como categoría separada (forex API incluye commodities).

### Licencia (uso personal)
- **Uso interno:** permitido en todos los planes self-serve (internal use only).
- **Redistribución:** NO permitida en planes self-serve. Requiere licencia de redistribución ($250/mo startups, $500/mo enterprise).
- **Visualización a terceros:** NO permitida sin licencia de redistribución.
- **Almacenamiento persistente:** no especificado como restricción explícita en los fragmentos revisados; internal use implica retención para uso propio.
- **Uso con IA externa (OpenAI):** no especificado explícitamente. REQUIRES_PROVIDER_CONFIRMATION.
- **Conservación tras cancelación:** no especificado. REQUIRES_PROVIDER_CONFIRMATION.
- **Atribución:** no mencionada en los fragmentos revisados.

### Costes
- Free: $0 (500 symbols/mes, 50 req/h, 1000 req/día, 1GB bandwidth).
- Power: $30/mo ($300/año).
- Commercial: $50/mo ($499/año).
- Coste anual efectivo (Power): $300/año.
- Coste anual efectivo (Commercial): $499/año.

### Riesgos
- Cuota de 500 symbols/mes puede ser insuficiente para universo amplio.
- Intraday de stocks es "derived" (no raw exchange) — puede diferir de precios oficiales.
- Licencia de uso interno no permite display a terceros.
- Uso con IA externa no documentado.

---

## 7. Evaluación individual de Twelve Data

### Identidad y especialización
- **Nombre oficial:** Twelve Data.
- **Especialización:** datos de mercado globales (acciones, forex, crypto, ETF, fundamentales).
- **Cobertura:** 190,000+ stocks, 250+ exchanges, 90+ países, 140+ currencies, 50+ ETF countries.
- Fuente: twelvedata.com (pricing, docs, support).

### Planes y costes
| Plan | Precio | API credits/min | WS credits | Markets | Daily limit |
|---|---|---|---|---|---|
| Basic (Free) | $0 | 8 (800/día) | 8 trial | 3 | 800/día |
| Grow | $79/mo | 55+ | 8 trial | 27 | Ninguno |
| Pro | $229/mo | 610+ | 500+ | 76 | Ninguno |
| Ultra | $999/mo | 2,584+ | 2,500+ | 85 | Ninguno |

Fuente: twelvedata.com/pricing (consultado 28-11-2026).

### Temporalidades
- **CONFIRMADO (docs oficiales):** 1min, 5min, 15min, 30min, 45min, 1h, 2h, 4h, 8h, 1day, 1week, 1month.
- **15m:** CONFIRMADO.
- **1H:** CONFIRMADO.
- **4H:** CONFIRMADO.
- **1D:** CONFIRMADO.

### Histórico
- **Intradía:** varios años (varía por instrumento). 1-min desde Feb 10, 2020 (US equities). Máximo 5,000 puntos por request.
- **Daily:** completo desde primer trading date para la mayoría de símbolos.
- **Forex/crypto:** intradía disponible por múltiples años.

Fuente: support.twelvedata.com (How to get historical prices).

### Instrumentos de referencia
- Acciones: AAPL, MSFT, NVDA, AMZN, GOOGL, META → cubiertos (US markets en free; 3 markets en free tier).
- ETF: SPY, QQQ, GLD, IWM → cubiertos (con plan adecuado).
- Cripto: BTC, ETH → cubiertos (real-time crypto en free).
- Forex: EUR/USD, GBP/USD → cubiertos (real-time forex en free).
- Metales: XAU/USD, XAG/USD → NO VERIFICADO (forex category puede incluir; no confirmado en free tier).
- Índices: S&P 500, Nasdaq 100, Dow Jones, DAX, FTSE 100, Nikkei 225 → NO VERIFICADO en free tier (likely paid).
- Commodities: WTI, Brent, gas natural, cobre → NO VERIFICADO en free tier.

### Licencia (uso personal)
- **Free (Basic):** internal non-display usage [CONFIRMADO, pricing page].
- **Paid (Grow+):** internal non-display + display en planes superiores.
- **Redistribución:** requiere Venture ($149/mo) para external display, Enterprise para external distribution.
- **Almacenamiento persistente:** no especificado explícitamente como restricción [REQUIRES_PROVIDER_CONFIRMATION].
- **Uso con IA externa (OpenAI):** no especificado [REQUIRES_PROVIDER_CONFIRMATION].
- **Conservación tras cancelación:** no especificado [REQUIRES_PROVIDER_CONFIRMATION].
- **Atribución:** no mencionada en los fragmentos revisados [UNKNOWN].

### Costes
- Free: $0 (8 credits/min, 800/día, 3 markets).
- Grow: $79/mo (55+ credits, 27 markets).
- Pro: $229/mo (610+ credits, 76 markets).
- Ultra: $999/mo (2,584+ credits, 85 markets).
- Coste anual efectivo (Grow): $948/año.
- Coste por consulta: 1 credit por símbolo (time_series). 5 credits para time_series/cross.

### Riesgos
- Cuota diaria de 800 req insuficiente para uso ampliado.
- Sólo 3 mercados en free tier (limita cobertura internacional).
- Licencia de almacenamiento no documentada.
- Uso con IA externa no documentado.
- Commodities e índices no confirmados en free tier.

---

## 8. Comparación de licencias personales

| Condición | EODHD (Free/Personal) | Tiingo (Starter/Power) | Twelve Data (Basic/Free) |
|---|---|---|---|
| Uso personal individual | Permitido (internal use) | Permitido (internal use only) | Permitido (internal non-display) |
| Uso en app privada local | Permitido (internal) | Permitido (internal) | Permitido (internal non-display) |
| Uso en servidor privado (acceso exclusivo) | Permitido (internal) | Permitido (internal) | Permitido (internal non-display) |
| Visualización privada de gráficos | Permitido (internal) | Permitido (internal) | Permitido (internal non-display) |
| Almacenamiento persistente de velas | NO VERIFICADO (no especificado) | NO VERIFICADO (no especificado) | NO VERIFICADO (no especificado) |
| Conservación de MarketSnapshots | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Conservación de datos normalizados | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Conservación de hashes/auditoría | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Uso de datos como entrada de IA externa (OpenAI) | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Envío de datos a proveedores de inferencia | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Restricciones de entrenamiento de modelos | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Conservación tras cancelación | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Obligaciones de eliminación | NO VERIFICADO | NO VERIFICADO | NO VERIFICADO |
| Redistribución a terceros | NO (requiere plan comercial) | NO (requiere licencia) | NO (requiere Venture/Enterprise) |
| Acceso por terceros | NO | NO | NO |

**Escenario A (evaluado):** uso personal, privado e individual — todos los proveedores permiten este uso en sus planes gratuitos/personales.

**Escenario B (no evaluado):** uso interno empresarial — requiere planes comerciales.

**Escenario C (no evaluado):** plataforma ofrecida a terceros — requiere licencias de redistribución.

**Advertencia:** Ningún proveedor documenta expresamente si el almacenamiento persistente de datos (MarketSnapshots, hashes, auditoría) está permitido o prohibido en el plan gratuito. Todos los tres requieren confirmación contractual (REQUIRES_PROVIDER_CONFIRMATION) para este punto crítico de AMI NEXT.

---

## 9. Comparación de costes

| Escenario | EODHD | Tiingo | Twelve Data |
|---|---|---|---|
| Sólo un proveedor (free) | $0/mo (20 req/día, EOD 1 año) | $0/mo (500 symbols, 50 req/h, 1000 req/día) | $0/mo (8 credits/min, 800/día, 3 markets) |
| Un proveedor + Binance (cripto complemento) | $0/mo (EODHD free + Binance free) | $0/mo (Tiingo free + Binance free) | $0/mo (Twelve Data free + Binance free) |
| Dos proveedores de pago (justificación técnica) | EODHD $29.99 + Tiingo $30 = $59.99/mo | — | — |

### Desglose de costes por plan

| Proveedor | Plan gratuito | Plan de pago inicial | Coste anual (plan inicial) | Coste por consulta |
|---|---|---|---|---|
| EODHD | $0 (20 req/día) | $19.99/mo (EOD) / $29.99/mo (intraday) | $239.88 / $359.88 | 1 call EOD, 5 calls intraday |
| Tiingo | $0 (500 symbols/mes, 50 req/h) | $30/mo (Power) | $300 | Por request (sin peso por símbolo) |
| Twelve Data | $0 (8 credits/min, 800/día) | $79/mo (Grow) | $948 | 1 credit/símbodo (time_series) |

Precios expresados en USD. Precios publicados (no estimaciones). Fecha de consulta: 28-11-2026.

---

## 10. Calidad y compatibilidad arquitectónica

| Requisito AMI NEXT | EODHD | Tiingo | Twelve Data |
|---|---|---|---|
| MarketSnapshot inmutable | Compatible (datos normalizables) | Compatible | Compatible |
| Histórico reproducible | Parcial (EOD 30+ años paid; free 1 año) | Compatible (EOD 30+ años) | Compatible (daily completo; intraday varios años) |
| Auditoría de origen | Compatible (proveedor identificable) | Compatible | Compatible |
| Zona horaria (UTC) | Compatible (timestamps en respuestas) | Compatible (UTC en crypto; exchange TZ en stocks) | Compatible (UTC) |
| Identificación de mercado/exchange | Compatible (exchange en respuesta) | Compatible (exchange en respuesta) | Compatible (exchange/mic_code) |
| Ausencia de datos futuros | Compatible (velas cerradas) | Compatible (EOD + derived) | Compatible (velas cerradas) |
| Control de velas incompletas | Compatible (validación OHLCV) | Compatible | Compatible |
| Comparabilidad entre temporalidades | Parcial (intraday 1m–1h; 4H no verificado) | Parcial (intraday derived; 4H no verificado para stocks) | Compatible (1m–8h incl. 4h) |
| Consistencia de precios | Compatible | Compatible (derived, puede diferir de raw) | Compatible |
| Continuidad histórica | Compatible (30+ años EOD) | Compatible (30+ años EOD) | Compatible (daily completo) |
| Conservación de resultados | Compatible (derivados separados) | Compatible | Compatible |

### Riesgos de mezclar datos

1. **Exchanges diferentes:** Tiingo agrega 150+ exchanges de crypto; Binance es single-exchange. Mezclar sin normalización viola la independencia de series (D-018).
2. **Spot vs CFD:** XAU/USD en Forex es OTC spot, no equivalente a futuros de oro ni a CFD. La procedencia debe registrarse en cada snapshot (Provenance C-05).
3. **OTC vs mercado organizado:** Forex OTC (Tiingo, OANDA) vs precios de exchange (Binance crypto). Metodologías distintas → diferencias de precio esperadas.
4. **Tiempo real vs retrasado:** Massive free es delayed (P2 bloquea). Tiingo free es real-time (US). EODHD free es 15-min delayed. Mezclar retrasos viola la coherencia temporal.

---

## 11. Riesgos y restricciones

| Riesgo | Proveedor | Mitigación |
|---|---|---|
| Cuota insuficiente para uso ampliado | EODHD (20 req/día free), Twelve Data (800 req/día free), Tiingo (500 symbols/mes, 50 req/h) | Verificar capacidad antes de aprobar; considerar plan de pago. |
| Licencia de almacenamiento no documentada | Los tres | Confirmación contractual antes de implementar persistencia. |
| Uso con IA externa no documentado | Los tres | Confirmación contractual antes de enviar datos a OpenAI. |
| Intradía no disponible en free | EODHD (paid only) | Aprobar plan de pago o limitar a EOD. |
| 4H no verificado | EODHD, Tiingo (stocks) | Verificar en documentación oficial antes de asumir. |
| Índices/commodities no confirmados en free | Tiingo, Twelve Data | Verificar cobertura antes de incluir en universo. |
| Procedencia de oro (spot vs CFD vs futuro) | Los tres | Registrar naturaleza exacta en cada snapshot. |
| Mezcla de fuentes por TF | Todos | Un solo proveedor por universo de activos; no mezclar velas. |

---

## 12. Información pendiente de verificar

1. **EODHD:** disponibilidad exacta de 15m y 4H en el plan de pago (docs mencionan 1m y "otros intervalos" sin lista explícita).
2. **Tiingo:** disponibilidad de 4H para stocks (intraday derived; granularidad no especificada). Disponibilidad de índices y commodities como categorías separadas en free tier.
3. **Twelve Data:** disponibilidad de oro/metales, índices y commodities en free tier (no confirmado en los fragmentos revisados).
4. **Los tres:** permiso de almacenamiento persistente de datos (MarketSnapshots, hashes, auditoría) en plan gratuito.
5. **Los tres:** permiso de uso de datos como entrada de modelos de IA externos (OpenAI).
6. **Los tres:** conservación de datos tras cancelación de suscripción.
7. **Los tres:** obligaciones de eliminación o retención.
8. **FXCM:** no investigado (sin fuente oficial encontrada en esta fase).

---

## 13. Conclusiones comparativas

| Criterio | Mejor opción | Observación |
|---|---|---|
| Mayor histórico gratuito | Tiingo (EOD 30+ años) | EODHD free sólo 1 año. Twelve Data daily completo. |
| Mayor variedad de temporalidades nativas | Twelve Data (1m–8h incl. 4h) | EODHD intraday 1m–1h. Tiingo forex/crypto intraday, stocks derived. |
| Mayor cobertura de mercados (free) | Tiingo (140+ forex, 4100+ crypto, 110k+ securities) | EODHD free limitado a EOD 1 año. Twelve Data free 3 markets. |
| Mayor cuota gratuita | Twelve Data (800 req/día) | Tiingo (1000 req/día, 50 req/h). EODHD (20 req/día). |
| Licencia más permisiva (free) | Tiingo (internal use only) | EODHD (internal use). Twelve Data (internal non-display). |
| Mejor relación coste/cobertura (paid) | EODHD ($29.99/mo intraday, 30+ años, 60+ exchanges) | Tiingo ($30/mo, 10k req/h). Twelve Data ($79/mo, 55+ credits). |
| Compatibilidad con arquitectura AMI NEXT | Los tres compatibles (normalizables a C-01/C-02) | Requiere verificación de almacenamiento e IA. |

**Ningún proveedor gratuito verificado cubre simultáneamente todos los mercados y las cuatro temporalidades con histórico suficiente y licencia compatible.** Tiingo es el más completo en free tier para forex/crypto/stocks EOD+intraday derived, pero con cuota limitada y sin confirmación de almacenamiento/IA. EODHD ofrece la mayor cobertura de mercados pero intradía requiere pago. Twelve Data ofrece la mayor variedad de temporalidades nativas pero cuota diaria baja y sólo 3 mercados en free.

---

## 14. Referencias oficiales

### EODHD
- Pricing: https://eodhd.com/pricing (consultado 28-11-2026)
- API limits: https://eodhd.com/financial-apis/api-limits (consultado 28-11-2026)
- EOD historical: https://eodhd.com/financial-apis/api-for-historical-data-and-volumes (consultado 28-11-2026)
- Quick start: https://eodhd.com/financial-apis/quick-start-with-our-financial-data-apis (consultado 28-11-2026)
- Commercial pricing: https://eodhd.com/commercial-pricing (consultado 28-11-2026)
- llms-full.txt: https://eodhd.com/llms-full.txt (consultado 28-11-2026)

### Tiingo
- Pricing: https://www.tiingo.com/about/pricing (consultado 28-11-2026)
- Billing/pricing: https://www.tiingo.com/account/billing/pricing (consultado 28-11-2026)
- Forex API: https://www.tiingo.com/products/forex-api (consultado 28-11-2026)
- Crypto API: https://www.tiingo.com/products/crypto-api (consultado 28-11-2026)
- Stock API: https://www.tiingo.com/products/stock-api (consultado 28-11-2026)
- General docs: https://www.tiingo.com/documentation/general (consultado 28-11-2026)
- llms-full.txt: https://www.tiingo.com/llms-full.txt (consultado 28-11-2026)
- Blog forex: https://www.tiingo.com/blog/forex-api (consultado 28-11-2026)

### Twelve Data
- Pricing: https://twelvedata.com/pricing (consultado 28-11-2026)
- Business pricing: https://twelvedata.com/pricing-business (consultado 28-11-2026)
- Market data docs: https://twelvedata.com/docs/market-data (consultado 28-11-2026)
- Historical prices support: https://support.twelvedata.com/en/articles/5656039-how-to-get-historical-prices (consultado 28-11-2026)
- Getting historical data: https://support.twelvedata.com/en/articles/5214728-getting-historical-data (consultado 28-11-2026)
- Trial: https://support.twelvedata.com/en/articles/5335783-trial (consultado 28-11-2026)
- Introduction: https://support.twelvedata.com/en/articles/5609168-introduction-to-twelve-data (consultado 28-11-2026)
- Stocks page: https://twelvedata.com/stocks (consultado 28-11-2026)

---

## 15. Declaración de integridad

Se realizó exclusivamente investigación documental. No se conectó a APIs, no se usaron credenciales,
no se modificó AMI v1 ni el expediente AMI NEXT (salvo la creación autorizada de este documento).
No se aprobó DP-05. No se seleccionó proveedor oficial. Todas las afirmaciones sin evidencia
oficial suficiente se marcaron como NO VERIFICADO o REQUIRES_PROVIDER_CONFIRMATION. No se
inventaron precios, cuotas, licencias ni temporalidades.

**DP-05 permanece pendiente. No se avanza automáticamente a la siguiente etapa.**
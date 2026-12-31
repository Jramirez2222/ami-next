(function () {
  "use strict";

  var form = document.getElementById("report-form");
  var tabBinance = document.getElementById("tab-binance");
  var tabCsv = document.getElementById("tab-csv");
  var binanceFields = document.getElementById("binance-fields");
  var csvFields = document.getElementById("csv-fields");
  var symbolSelect = document.getElementById("symbol-select");
  var binanceCurrencyLabel = document.getElementById("binance-currency-label");
  var fileInput = document.getElementById("csv-file");
  var csvSymbol = document.getElementById("csv-symbol");
  var csvCurrency = document.getElementById("csv-currency");
  var barsInput = document.getElementById("bars");
  var minBarsInput = document.getElementById("min-bars");
  var staleInput = document.getElementById("stale-after-days");
  var submitBtn = document.getElementById("submit-btn");
  var formError = document.getElementById("form-error");

  var kpiSource = document.getElementById("kpi-source");
  var kpiLastClosed = document.getElementById("kpi-last-closed");
  var kpiStatus = document.getElementById("kpi-status");
  var kpiBars = document.getElementById("kpi-bars");
  var limitationsEl = document.getElementById("limitations");
  var detailSource = document.getElementById("detail-source");
  var detailLastClosed = document.getElementById("detail-last-closed");
  var detailSnapshot = document.getElementById("detail-snapshot");
  var detailHash = document.getElementById("detail-hash");
  var detailFirst = document.getElementById("detail-first");
  var detailLast = document.getElementById("detail-last");
  var chartMeta = document.getElementById("chart-meta");
  var chartEmpty = document.getElementById("chart-empty");
  var chartEmptyTitle = document.getElementById("chart-empty-title");
  var chartEmptyText = document.getElementById("chart-empty-text");
  var chartWrap = document.getElementById("chart-wrap");
  var priceChart = document.getElementById("price-chart");
  var volumeChart = document.getElementById("volume-chart");
  var chartLegend = document.getElementById("chart-legend");
  var hoverDetail = document.getElementById("hover-detail");

  var MAX_CSV_BYTES = 2000000;
  var currentSource = "binance";
  // Binance inicia con 120/100/2 por decision del propietario (D-0xx pendiente);
  // CSV conserva campos vacios obligatorios. Se guardan ediciones por pestana.
  var commonValuesBySource = {
    binance: { bars: barsInput.value, min_bars: minBarsInput.value, stale_after_days: staleInput.value },
    csv: { bars: "", min_bars: "", stale_after_days: "" }
  };
  var renderedBars = [];
  var chartGeom = null;

  function setText(node, value) { node.textContent = value; }
  function clearNode(node) { while (node.firstChild) { node.removeChild(node.firstChild); } }

  function showError(message) { setText(formError, message); formError.classList.add("show"); }
  function hideError() { setText(formError, ""); formError.classList.remove("show"); }

  function setBusy(busy) {
    submitBtn.disabled = busy;
    var label = submitBtn.querySelector(".btn-label");
    if (label) { setText(label, busy ? "Consultando..." : "Ejecutar analisis"); }
  }

  function makeStatusBadge(status) {
    var badge = document.createElement("span");
    badge.className = "status-badge";
    var normalized = String(status || "").toLowerCase();
    if (normalized === "ok") {
      badge.className += " ok"; setText(badge, "OK");
    } else if (normalized === "delayed" || normalized === "stale" || normalized === "insufficient" || normalized === "anomaly" || normalized === "unknown") {
      badge.className += " warn"; setText(badge, normalized.toUpperCase());
    } else if (normalized === "error") {
      badge.className += " err"; setText(badge, "ERROR");
    } else if (!normalized || normalized === "sin datos") {
      badge.className += " neutral"; setText(badge, "Sin datos");
    } else {
      badge.className += " neutral"; setText(badge, String(status));
    }
    return badge;
  }

  function renderStatus(status) { clearNode(kpiStatus); kpiStatus.appendChild(makeStatusBadge(status)); }

  function renderLimitations(items) {
    clearNode(limitationsEl);
    if (!items || items.length === 0) {
      var li = document.createElement("li");
      li.className = "muted";
      setText(li, "Ninguno.");
      limitationsEl.appendChild(li);
      return;
    }
    items.forEach(function (item) {
      var li = document.createElement("li");
      setText(li, String(item));
      limitationsEl.appendChild(li);
    });
  }

  function showChartEmpty(title, text) {
    setText(chartEmptyTitle, title);
    setText(chartEmptyText, text);
    chartEmpty.hidden = false;
    chartWrap.hidden = true;
    clearNode(priceChart);
    clearNode(volumeChart);
    clearNode(chartLegend);
    setText(chartMeta, "Sin snapshot");
    renderedBars = [];
    chartGeom = null;
    clearNode(hoverDetail);
    var hint = document.createElement("span");
    hint.className = "hover-hint";
    setText(hint, "Detalle de vela: pasa el cursor sobre el grafico.");
    hoverDetail.appendChild(hint);
  }

  function showChart() { chartEmpty.hidden = true; chartWrap.hidden = false; }

  function finiteNumber(value) { var n = Number(value); return Number.isFinite(n) ? n : NaN; }
  function svgEl(name, attrs) {
    var el = document.createElementNS("http://www.w3.org/2000/svg", name);
    Object.keys(attrs || {}).forEach(function (key) { el.setAttribute(key, String(attrs[key])); });
    return el;
  }
  function shortDate(iso) { return String(iso).slice(0, 10); }
  function formatPrice(value) {
    var abs = Math.abs(value);
    if (abs >= 1000) return value.toFixed(2);
    if (abs >= 1) return value.toFixed(4);
    return value.toPrecision(6);
  }
  function formatVolume(value) {
    var abs = Math.abs(value);
    if (abs >= 1000000000) return (value / 1000000000).toFixed(2) + "B";
    if (abs >= 1000000) return (value / 1000000).toFixed(2) + "M";
    if (abs >= 1000) return (value / 1000).toFixed(2) + "K";
    if (abs >= 1) return value.toFixed(2);
    return String(value);
  }

  function renderLegend() {
    clearNode(chartLegend);
    [{ color: "#35c46a", label: "Alza" }, { color: "#ef5f5b", label: "Baja" }, { color: "#7f97ad", label: "Volumen" }].forEach(function (item) {
      var wrap = document.createElement("span");
      wrap.className = "legend-item";
      var swatch = document.createElement("span");
      swatch.className = "legend-swatch";
      swatch.style.backgroundColor = item.color;
      var text = document.createElement("span");
      setText(text, item.label);
      wrap.appendChild(swatch);
      wrap.appendChild(text);
      chartLegend.appendChild(wrap);
    });
  }

  function renderPriceChart(bars) {
    clearNode(priceChart);
    var width = 1200, height = 380;
    priceChart.setAttribute("viewBox", "0 0 1200 380");
    var margin = { top: 18, right: 78, bottom: 30, left: 10 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;
    var highs = bars.map(function (b) { return b.high; });
    var lows = bars.map(function (b) { return b.low; });
    var maxPrice = Math.max.apply(null, highs);
    var minPrice = Math.min.apply(null, lows);
    if (maxPrice === minPrice) { var pad = Math.abs(maxPrice) * 0.01 || 1; maxPrice += pad; minPrice -= pad; }
    else { var padding = (maxPrice - minPrice) * 0.08; maxPrice += padding; minPrice -= padding; }
    function yFor(price) { return margin.top + ((maxPrice - price) / (maxPrice - minPrice)) * plotH; }

    for (var g = 0; g <= 5; g += 1) {
      var p = minPrice + ((maxPrice - minPrice) * g) / 5;
      var y = yFor(p);
      priceChart.appendChild(svgEl("line", { x1: margin.left, y1: y.toFixed(2), x2: margin.left + plotW, y2: y.toFixed(2), stroke: "#1c2f44", "stroke-width": "1" }));
      var label = svgEl("text", { x: margin.left + plotW + 8, y: (y + 4).toFixed(2), fill: "#7f97ad", "font-size": "11", "font-family": "Consolas, monospace" });
      label.textContent = formatPrice(p);
      priceChart.appendChild(label);
    }

    var n = bars.length;
    var slot = plotW / n;
    var bodyWidth = Math.max(2, Math.min(18, slot * 0.62));
    var labelEvery = Math.max(1, Math.ceil(n / 8));

    bars.forEach(function (bar, i) {
      var xCenter = margin.left + (i + 0.5) * slot;
      var up = bar.close >= bar.open;
      var color = up ? "#35c46a" : "#ef5f5b";
      var yHigh = yFor(bar.high);
      var yLow = yFor(bar.low);
      var yOpen = yFor(bar.open);
      var yClose = yFor(bar.close);
      var top = Math.min(yOpen, yClose);
      var bottom = Math.max(yOpen, yClose);
      var bodyH = Math.max(1, bottom - top);
      priceChart.appendChild(svgEl("line", { x1: xCenter.toFixed(2), y1: yHigh.toFixed(2), x2: xCenter.toFixed(2), y2: yLow.toFixed(2), stroke: color, "stroke-width": "1" }));
      priceChart.appendChild(svgEl("rect", { x: (xCenter - bodyWidth / 2).toFixed(2), y: top.toFixed(2), width: bodyWidth.toFixed(2), height: bodyH.toFixed(2), fill: color, "fill-opacity": up ? "0.72" : "0.9", stroke: color, "stroke-width": "1", rx: "1" }));
      if (i % labelEvery === 0 || i === n - 1) {
        var t = svgEl("text", { x: xCenter.toFixed(2), y: (height - 6).toFixed(2), fill: "#7f97ad", "font-size": "10", "text-anchor": "middle", "font-family": "Consolas, monospace" });
        t.textContent = shortDate(bar.open_time_utc);
        priceChart.appendChild(t);
      }
    });

    return { width: width, margin: margin, plotW: plotW, n: n, slot: slot };
  }

  function renderVolumeChart(bars, geom) {
    clearNode(volumeChart);
    var width = 1200, height = 140;
    volumeChart.setAttribute("viewBox", "0 0 1200 140");
    var margin = { top: 12, right: 78, bottom: 24, left: 10 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;
    var maxVol = Math.max.apply(null, bars.map(function (b) { return b.volume; }));
    if (!Number.isFinite(maxVol) || maxVol <= 0) { maxVol = 1; }
    function yFor(v) { return margin.top + ((maxVol - v) / maxVol) * plotH; }
    for (var g = 0; g <= 2; g += 1) {
      var v = (maxVol * g) / 2;
      var y = yFor(v);
      volumeChart.appendChild(svgEl("line", { x1: margin.left, y1: y.toFixed(2), x2: margin.left + plotW, y2: y.toFixed(2), stroke: "#1c2f44", "stroke-width": "1" }));
      var label = svgEl("text", { x: margin.left + plotW + 8, y: (y + 4).toFixed(2), fill: "#7f97ad", "font-size": "10", "font-family": "Consolas, monospace" });
      label.textContent = formatVolume(v);
      volumeChart.appendChild(label);
    }
    var n = bars.length;
    var slot = plotW / n;
    var bodyWidth = Math.max(2, Math.min(18, slot * 0.62));
    bars.forEach(function (bar, i) {
      var xCenter = margin.left + (i + 0.5) * slot;
      var up = bar.close >= bar.open;
      var color = up ? "#35c46a" : "#ef5f5b";
      var y = yFor(bar.volume);
      var h = Math.max(1, margin.top + plotH - y);
      volumeChart.appendChild(svgEl("rect", { x: (xCenter - bodyWidth / 2).toFixed(2), y: y.toFixed(2), width: bodyWidth.toFixed(2), height: h.toFixed(2), fill: color, "fill-opacity": "0.45" }));
    });
  }

  function setHoverDetail(bar) {
    clearNode(hoverDetail);
    if (!bar) {
      var hint = document.createElement("span");
      hint.className = "hover-hint";
      setText(hint, "Detalle de vela: pasa el cursor sobre el grafico.");
      hoverDetail.appendChild(hint);
      return;
    }
    var parts = [
      "Fecha: " + shortDate(bar.open_time_utc),
      "O: " + bar.open,
      "H: " + bar.high,
      "L: " + bar.low,
      "C: " + bar.close,
      "V: " + bar.volume,
      "Cierre UTC: " + bar.close_time_utc
    ];
    setText(hoverDetail, parts.join("  |  "));
  }

  function handleChartHover(evt) {
    if (!chartGeom || !renderedBars.length) return;
    var svg = evt.currentTarget;
    var rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    var x = (evt.clientX - rect.left) * (chartGeom.width / rect.width);
    var idx = Math.floor((x - chartGeom.margin.left) / chartGeom.slot);
    if (idx < 0 || idx >= renderedBars.length) { setHoverDetail(null); return; }
    setHoverDetail(renderedBars[idx]);
  }

  function renderChart(bars, symbol, currency) {
    var parsed = [];
    for (var i = 0; i < bars.length; i += 1) {
      var b = bars[i];
      var item = {
        open_time_utc: b.open_time_utc,
        close_time_utc: b.close_time_utc,
        open: finiteNumber(b.open),
        high: finiteNumber(b.high),
        low: finiteNumber(b.low),
        close: finiteNumber(b.close),
        volume: finiteNumber(b.volume),
        openStr: String(b.open),
        highStr: String(b.high),
        lowStr: String(b.low),
        closeStr: String(b.close),
        volumeStr: String(b.volume)
      };
      if (!item.open_time_utc || !Number.isFinite(item.open) || !Number.isFinite(item.high) || !Number.isFinite(item.low) || !Number.isFinite(item.close) || !Number.isFinite(item.volume)) {
        showChartEmpty("Grafico no disponible", "El snapshot contiene valores no validos para dibujar.");
        return;
      }
      parsed.push(item);
    }
    if (parsed.length === 0) { showChartEmpty("Sin grafico", "No hay velas en el snapshot."); return; }

    chartGeom = renderPriceChart(parsed);
    renderVolumeChart(parsed, chartGeom);
    renderedBars = parsed.map(function (b) {
      return { open_time_utc: b.open_time_utc, close_time_utc: b.close_time_utc, open: b.openStr, high: b.highStr, low: b.lowStr, close: b.closeStr, volume: b.volumeStr };
    });
    renderLegend();
    showChart();
    setText(chartMeta, symbol + " / " + currency + " - " + parsed.length + " velas (snapshot)");
    setHoverDetail(null);
  }

  function describeSource(payload) {
    var provider = payload.provider_id || "-";
    var st = payload.source_type || "-";
    var sim = payload.is_simulated ? "simulado" : "no simulado";
    return provider + " | " + st + " | " + sim;
  }

  function renderResult(payload) {
    renderStatus(payload.quality_status || "unknown");
    setText(kpiBars, payload.bars_used != null ? String(payload.bars_used) : "-");
    setText(kpiSource, describeSource(payload));
    var lastClosed = payload.last_day || (payload.last_closed_close_time_utc ? shortDate(payload.last_closed_close_time_utc) : "-");
    setText(kpiLastClosed, lastClosed);
    setText(detailSource, describeSource(payload) + (payload.fetched_at_utc ? " | fetched: " + payload.fetched_at_utc : ""));
    setText(detailLastClosed, payload.last_day ? (payload.last_day + (payload.last_closed_close_time_utc ? " (cierre: " + payload.last_closed_close_time_utc + ")" : "")) : "-");
    setText(detailSnapshot, payload.snapshot_id || "-");
    setText(detailHash, payload.content_hash || "-");
    setText(detailFirst, payload.first_day || "-");
    setText(detailLast, payload.last_day || "-");
    renderLimitations(payload.limitations || []);

    var bars = Array.isArray(payload.bars) ? payload.bars : [];
    if (payload.snapshot_id && bars.length > 0) {
      renderChart(bars, String(payload.symbol || ""), String(payload.currency || ""));
    } else {
      var reasonText = (payload.limitations && payload.limitations.length)
        ? "No hay snapshot para graficar. Revisa los motivos del informe."
        : "No hay snapshot para graficar.";
      showChartEmpty("Sin grafico", reasonText);
      setText(kpiLastClosed, payload.last_day || "-");
      setText(detailLastClosed, payload.last_day || "-");
    }
  }

  function renderErrorPayload(payload, statusCode) {
    var msg = "Error al procesar la solicitud.";
    if (payload && typeof payload === "object" && typeof payload.error === "string" && payload.error) {
      msg = payload.error;
    }
    renderStatus("error");
    setText(kpiBars, "-");
    setText(kpiSource, "-");
    setText(kpiLastClosed, "-");
    setText(detailSource, "-");
    setText(detailLastClosed, "-");
    setText(detailSnapshot, "-");
    setText(detailHash, "-");
    setText(detailFirst, "-");
    setText(detailLast, "-");
    renderLimitations([msg]);
    showChartEmpty("Sin grafico", "No se genero snapshot por un error.");
    showError(msg + (statusCode ? " (HTTP " + statusCode + ")" : ""));
  }

  function resetBeforeRun() { hideError(); }

  function readFileAsText(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result || "")); };
      reader.onerror = function () { reject(new Error("No se pudo leer el archivo.")); };
      reader.readAsText(file, "UTF-8");
    });
  }

  function getCommonPayload() {
    var barsRaw = barsInput.value.trim();
    var minBarsRaw = minBarsInput.value.trim();
    var staleRaw = staleInput.value.trim();
    if (!barsRaw) throw new Error("Las velas solicitadas son obligatorias.");
    if (!minBarsRaw) throw new Error("El minimo de velas es obligatorio.");
    if (!staleRaw) throw new Error("La antiguedad maxima es obligatoria.");
    var bars = Number(barsRaw);
    var minBars = Number(minBarsRaw);
    var staleAfterDays = Number(staleRaw);
    if (!Number.isInteger(bars)) throw new Error("Las velas solicitadas deben ser un entero.");
    if (!Number.isInteger(minBars)) throw new Error("El minimo de velas debe ser un entero.");
    if (!Number.isFinite(staleAfterDays)) throw new Error("La antiguedad maxima debe ser un numero.");
    if (staleAfterDays <= 0) throw new Error("La antiguedad maxima debe ser mayor que 0.");
    return { bars: bars, min_bars: minBars, stale_after_days: staleAfterDays };
  }

  async function buildPayload() {
    var common = getCommonPayload();
    if (currentSource === "binance") {
      var symbol = symbolSelect.value.trim();
      if (!symbol) throw new Error("Selecciona un activo.");
      return {
        source: "binance",
        symbol: symbol,
        currency: "USDT",
        bars: common.bars,
        min_bars: common.min_bars,
        stale_after_days: common.stale_after_days
      };
    }

    var file = fileInput.files && fileInput.files[0];
    if (!file) throw new Error("Selecciona un archivo CSV.");
    if (file.size > MAX_CSV_BYTES) throw new Error("El CSV supera el limite de " + MAX_CSV_BYTES + " bytes.");
    var csvText = await readFileAsText(file);
    var byteLen = new TextEncoder().encode(csvText).length;
    if (byteLen > MAX_CSV_BYTES) throw new Error("El CSV supera el limite de " + MAX_CSV_BYTES + " bytes.");
    var csvSym = csvSymbol.value.trim();
    var csvCur = csvCurrency.value.trim();
    if (!csvSym) throw new Error("El simbolo es obligatorio.");
    if (!csvCur) throw new Error("La moneda es obligatoria.");
    return {
      source: "csv",
      csv_text: csvText,
      symbol: csvSym,
      currency: csvCur,
      bars: common.bars,
      min_bars: common.min_bars,
      stale_after_days: common.stale_after_days
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();
    resetBeforeRun();
    var payload;
    try {
      payload = await buildPayload();
    } catch (err) {
      showError(err && err.message ? err.message : "Datos invalidos.");
      return;
    }

    setBusy(true);
    try {
      var response = await fetch("/api/report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      var data = null;
      try { data = await response.json(); } catch (_) { data = null; }
      if (!response.ok) { renderErrorPayload(data, response.status); return; }
      if (data && data.ok) { renderResult(data); return; }
      renderErrorPayload(data || { error: "Respuesta invalida del servidor." }, response.status);
    } catch (err) {
      renderErrorPayload({ error: "No se pudo conectar con el servidor local." }, 0);
    } finally {
      setBusy(false);
    }
  }

  function setSource(source) {
    if (source !== currentSource && commonValuesBySource[currentSource]) {
      commonValuesBySource[currentSource] = {
        bars: barsInput.value,
        min_bars: minBarsInput.value,
        stale_after_days: staleInput.value
      };
    }
    currentSource = source;
    var savedCommon = commonValuesBySource[source];
    if (savedCommon) {
      barsInput.value = savedCommon.bars;
      minBarsInput.value = savedCommon.min_bars;
      staleInput.value = savedCommon.stale_after_days;
    }
    var isBinance = source === "binance";
    tabBinance.classList.toggle("active", isBinance);
    tabCsv.classList.toggle("active", !isBinance);
    tabBinance.setAttribute("aria-selected", isBinance ? "true" : "false");
    tabCsv.setAttribute("aria-selected", !isBinance ? "true" : "false");
    binanceFields.hidden = !isBinance;
    csvFields.hidden = isBinance;
    // Binance API max 1000 y el motor pide bars+1 => maximo 999 velas.
    barsInput.max = isBinance ? "999" : "4999";
    hideError();
  }

  tabBinance.addEventListener("click", function () { setSource("binance"); });
  tabCsv.addEventListener("click", function () { setSource("csv"); });
  form.addEventListener("submit", function (event) { handleSubmit(event); });
  priceChart.addEventListener("mousemove", handleChartHover);
  volumeChart.addEventListener("mousemove", handleChartHover);
  priceChart.addEventListener("mouseleave", function () { setHoverDetail(null); });
  volumeChart.addEventListener("mouseleave", function () { setHoverDetail(null); });

  renderStatus("Sin datos");
  setText(kpiBars, "-");
  setText(kpiSource, "-");
  setText(kpiLastClosed, "-");
  setText(detailSource, "-");
  setText(detailLastClosed, "-");
  setText(detailSnapshot, "-");
  setText(detailHash, "-");
  setText(detailFirst, "-");
  setText(detailLast, "-");
  renderLimitations([]);
  showChartEmpty("Sin grafico", "Ejecuta un analisis para generar un snapshot.");
  setSource("binance");
})();

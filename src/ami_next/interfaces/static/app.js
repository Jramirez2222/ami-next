(function () {
  "use strict";

  var form = document.getElementById("report-form");
  var fileInput = document.getElementById("csv-file");
  var symbolInput = document.getElementById("symbol");
  var currencyInput = document.getElementById("currency");
  var barsInput = document.getElementById("bars");
  var minBarsInput = document.getElementById("min-bars");
  var staleInput = document.getElementById("stale-after-days");
  var submitBtn = document.getElementById("submit-btn");
  var formError = document.getElementById("form-error");

  var kpiStatus = document.getElementById("kpi-status");
  var kpiBars = document.getElementById("kpi-bars");
  var kpiFirst = document.getElementById("kpi-first");
  var kpiLast = document.getElementById("kpi-last");
  var limitationsEl = document.getElementById("limitations");
  var detailSnapshot = document.getElementById("detail-snapshot");
  var detailHash = document.getElementById("detail-hash");
  var chartMeta = document.getElementById("chart-meta");
  var chartEmpty = document.getElementById("chart-empty");
  var chartEmptyTitle = document.getElementById("chart-empty-title");
  var chartEmptyText = document.getElementById("chart-empty-text");
  var chartWrap = document.getElementById("chart-wrap");
  var priceChart = document.getElementById("price-chart");
  var volumeChart = document.getElementById("volume-chart");
  var chartLegend = document.getElementById("chart-legend");

  var MAX_CSV_BYTES = 2000000;

  function setText(node, value) {
    node.textContent = value;
  }

  function clearNode(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function showError(message) {
    setText(formError, message);
    formError.classList.add("show");
  }

  function hideError() {
    setText(formError, "");
    formError.classList.remove("show");
  }

  function setBusy(busy) {
    submitBtn.disabled = busy;
    var label = submitBtn.querySelector(".btn-label");
    if (label) {
      setText(label, busy ? "Procesando..." : "Procesar CSV");
    }
  }

  function makeStatusBadge(status) {
    var badge = document.createElement("span");
    badge.className = "status-badge";
    var normalized = String(status || "").toLowerCase();
    if (normalized === "ok") {
      badge.className += " ok";
      setText(badge, "OK");
    } else if (normalized === "delayed" || normalized === "stale" || normalized === "insufficient" || normalized === "anomaly" || normalized === "unknown") {
      badge.className += " warn";
      setText(badge, normalized.toUpperCase());
    } else if (normalized === "error") {
      badge.className += " err";
      setText(badge, "ERROR");
    } else if (!normalized || normalized === "sin datos") {
      badge.className += " neutral";
      setText(badge, "Sin datos");
    } else {
      badge.className += " neutral";
      setText(badge, String(status));
    }
    return badge;
  }

  function renderStatus(status) {
    clearNode(kpiStatus);
    kpiStatus.appendChild(makeStatusBadge(status));
  }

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
  }

  function showChart() {
    chartEmpty.hidden = true;
    chartWrap.hidden = false;
  }

  function finiteNumber(value) {
    var n = Number(value);
    return Number.isFinite(n) ? n : NaN;
  }

  function svgEl(name, attrs) {
    var el = document.createElementNS("http://www.w3.org/2000/svg", name);
    Object.keys(attrs || {}).forEach(function (key) {
      el.setAttribute(key, String(attrs[key]));
    });
    return el;
  }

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

  function shortDate(iso) {
    // iso like 2024-01-01T00:00:00+00:00 or date
    return String(iso).slice(0, 10);
  }

  function renderLegend() {
    clearNode(chartLegend);
    var items = [
      { color: "#35c46a", label: "Alza" },
      { color: "#ef5f5b", label: "Baja" },
      { color: "#7f97ad", label: "Volumen" }
    ];
    items.forEach(function (item) {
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
    var width = 960;
    var height = 360;
    var margin = { top: 18, right: 72, bottom: 28, left: 10 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;

    var highs = bars.map(function (b) { return b.high; });
    var lows = bars.map(function (b) { return b.low; });
    var maxPrice = Math.max.apply(null, highs);
    var minPrice = Math.min.apply(null, lows);
    if (!Number.isFinite(maxPrice) || !Number.isFinite(minPrice)) {
      return;
    }
    if (maxPrice === minPrice) {
      var pad = Math.abs(maxPrice) * 0.01 || 1;
      maxPrice += pad;
      minPrice -= pad;
    } else {
      var padding = (maxPrice - minPrice) * 0.08;
      maxPrice += padding;
      minPrice -= padding;
    }

    function yFor(price) {
      return margin.top + ((maxPrice - price) / (maxPrice - minPrice)) * plotH;
    }

    // grid
    var gridLines = 5;
    for (var g = 0; g <= gridLines; g += 1) {
      var p = minPrice + ((maxPrice - minPrice) * g) / gridLines;
      var y = yFor(p);
      priceChart.appendChild(svgEl("line", {
        x1: margin.left, y1: y.toFixed(2), x2: margin.left + plotW, y2: y.toFixed(2),
        stroke: "#1c2f44", "stroke-width": "1"
      }));
      var label = svgEl("text", {
        x: margin.left + plotW + 8, y: (y + 4).toFixed(2),
        fill: "#7f97ad", "font-size": "11", "font-family": "Consolas, monospace"
      });
      label.textContent = formatPrice(p);
      priceChart.appendChild(label);
    }

    var n = bars.length;
    var slot = plotW / n;
    var bodyWidth = Math.max(2, Math.min(18, slot * 0.62));
    // x labels: up to 6
    var labelEvery = Math.max(1, Math.ceil(n / 6));

    bars.forEach(function (bar, i) {
      var xCenter = margin.left + (i + 0.5) * slot;
      var open = bar.open;
      var close = bar.close;
      var high = bar.high;
      var low = bar.low;
      var up = close >= open;
      var color = up ? "#35c46a" : "#ef5f5b";
      var yHigh = yFor(high);
      var yLow = yFor(low);
      var yOpen = yFor(open);
      var yClose = yFor(close);
      var top = Math.min(yOpen, yClose);
      var bottom = Math.max(yOpen, yClose);
      var bodyH = Math.max(1, bottom - top);

      // wick
      priceChart.appendChild(svgEl("line", {
        x1: xCenter.toFixed(2), y1: yHigh.toFixed(2),
        x2: xCenter.toFixed(2), y2: yLow.toFixed(2),
        stroke: color, "stroke-width": "1"
      }));
      // body
      priceChart.appendChild(svgEl("rect", {
        x: (xCenter - bodyWidth / 2).toFixed(2),
        y: top.toFixed(2),
        width: bodyWidth.toFixed(2),
        height: bodyH.toFixed(2),
        fill: up ? "#35c46a" : "#ef5f5b",
        "fill-opacity": up ? "0.75" : "0.9",
        stroke: color,
        "stroke-width": "1",
        rx: "1"
      }));

      if (i % labelEvery === 0 || i === n - 1) {
        var t = svgEl("text", {
          x: xCenter.toFixed(2),
          y: (height - 6).toFixed(2),
          fill: "#7f97ad",
          "font-size": "10",
          "text-anchor": "middle",
          "font-family": "Consolas, monospace"
        });
        t.textContent = shortDate(bar.open_time_utc);
        priceChart.appendChild(t);
      }
    });
  }

  function renderVolumeChart(bars) {
    clearNode(volumeChart);
    var width = 960;
    var height = 140;
    var margin = { top: 12, right: 72, bottom: 22, left: 10 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;

    var volumes = bars.map(function (b) { return b.volume; });
    var maxVol = Math.max.apply(null, volumes);
    if (!Number.isFinite(maxVol) || maxVol <= 0) {
      maxVol = 1;
    }

    function yFor(v) {
      return margin.top + ((maxVol - v) / maxVol) * plotH;
    }

    // grid
    for (var g = 0; g <= 2; g += 1) {
      var v = (maxVol * g) / 2;
      var y = yFor(v);
      volumeChart.appendChild(svgEl("line", {
        x1: margin.left, y1: y.toFixed(2), x2: margin.left + plotW, y2: y.toFixed(2),
        stroke: "#1c2f44", "stroke-width": "1"
      }));
      var label = svgEl("text", {
        x: margin.left + plotW + 8, y: (y + 4).toFixed(2),
        fill: "#7f97ad", "font-size": "10", "font-family": "Consolas, monospace"
      });
      label.textContent = formatVolume(v);
      volumeChart.appendChild(label);
    }

    var n = bars.length;
    var slot = plotW / n;
    var bodyWidth = Math.max(2, Math.min(18, slot * 0.62));

    bars.forEach(function (bar, i) {
      var xCenter = margin.left + (i + 0.5) * slot;
      var vol = bar.volume;
      var up = bar.close >= bar.open;
      var color = up ? "#35c46a" : "#ef5f5b";
      var y = yFor(vol);
      var h = Math.max(1, margin.top + plotH - y);
      volumeChart.appendChild(svgEl("rect", {
        x: (xCenter - bodyWidth / 2).toFixed(2),
        y: y.toFixed(2),
        width: bodyWidth.toFixed(2),
        height: h.toFixed(2),
        fill: color,
        "fill-opacity": "0.45",
        stroke: "none"
      }));
    });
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
        volume: finiteNumber(b.volume)
      };
      if (!item.open_time_utc || !Number.isFinite(item.open) || !Number.isFinite(item.high) ||
          !Number.isFinite(item.low) || !Number.isFinite(item.close) || !Number.isFinite(item.volume)) {
        showChartEmpty("Grafico no disponible", "El snapshot contiene valores no validos para dibujar.");
        return;
      }
      parsed.push(item);
    }

    if (parsed.length === 0) {
      showChartEmpty("Sin grafico", "No hay velas en el snapshot.");
      return;
    }

    renderPriceChart(parsed);
    renderVolumeChart(parsed);
    renderLegend();
    showChart();
    setText(chartMeta, symbol + " / " + currency + " - " + parsed.length + " velas");
  }

  function renderResult(payload) {
    renderStatus(payload.quality_status || "unknown");
    setText(kpiBars, payload.bars_used != null ? String(payload.bars_used) : "-");
    setText(kpiFirst, payload.first_day || "-");
    setText(kpiLast, payload.last_day || "-");
    setText(detailSnapshot, payload.snapshot_id || "-");
    setText(detailHash, payload.content_hash || "-");
    renderLimitations(payload.limitations || []);

    var bars = Array.isArray(payload.bars) ? payload.bars : [];
    if (payload.snapshot_id && bars.length > 0) {
      renderChart(bars, String(payload.symbol || ""), String(payload.currency || ""));
    } else {
      var reasonText = (payload.limitations && payload.limitations.length)
        ? "No hay snapshot para graficar. Revisa los motivos del informe."
        : "No hay snapshot para graficar.";
      showChartEmpty("Sin grafico", reasonText);
    }
  }

  function renderErrorPayload(payload, statusCode) {
    var status = "error";
    var limitations = [];
    var msg = "Error al procesar la solicitud.";
    if (payload && typeof payload === "object") {
      if (typeof payload.error === "string" && payload.error) {
        msg = payload.error;
      }
      if (payload.error_kind === "provider" || payload.error_kind === "validation") {
        limitations.push(msg);
      } else {
        limitations.push(msg);
      }
    } else {
      limitations.push(msg);
    }

    renderStatus(status);
    setText(kpiBars, "-");
    setText(kpiFirst, "-");
    setText(kpiLast, "-");
    setText(detailSnapshot, "-");
    setText(detailHash, "-");
    renderLimitations(limitations);
    showChartEmpty("Sin grafico", "No se genero snapshot por un error.");
    showError(msg + (statusCode ? " (HTTP " + statusCode + ")" : ""));
  }

  function resetBeforeRun() {
    hideError();
  }

  function readFileAsText(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result || "")); };
      reader.onerror = function () { reject(new Error("No se pudo leer el archivo.")); };
      reader.readAsText(file, "UTF-8");
    });
  }

  function getFormPayload(csvText) {
    var symbol = symbolInput.value.trim();
    var currency = currencyInput.value.trim();
    var barsRaw = barsInput.value.trim();
    var minBarsRaw = minBarsInput.value.trim();
    var staleRaw = staleInput.value.trim();

    if (!symbol) throw new Error("El simbolo es obligatorio.");
    if (!currency) throw new Error("La moneda es obligatoria.");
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

    return {
      csv_text: csvText,
      symbol: symbol,
      currency: currency,
      bars: bars,
      min_bars: minBars,
      stale_after_days: staleAfterDays
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();
    resetBeforeRun();

    var file = fileInput.files && fileInput.files[0];
    if (!file) {
      showError("Selecciona un archivo CSV.");
      return;
    }
    if (file.size > MAX_CSV_BYTES) {
      showError("El CSV supera el limite de " + MAX_CSV_BYTES + " bytes.");
      return;
    }

    var csvText;
    try {
      csvText = await readFileAsText(file);
    } catch (err) {
      showError(err && err.message ? err.message : "No se pudo leer el archivo.");
      return;
    }

    // client-side size check on decoded text bytes
    try {
      var byteLen = new TextEncoder().encode(csvText).length;
      if (byteLen > MAX_CSV_BYTES) {
        showError("El CSV supera el limite de " + MAX_CSV_BYTES + " bytes.");
        return;
      }
    } catch (_) {
      // TextEncoder should exist in modern browsers; server still enforces limit.
    }

    var payload;
    try {
      payload = getFormPayload(csvText);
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
      try {
        data = await response.json();
      } catch (_) {
        data = null;
      }

      if (!response.ok) {
        renderErrorPayload(data, response.status);
        return;
      }

      // success (report emitted). Server uses 200 for report (including degraded/invalid quality).
      if (data && data.ok) {
        // attach form context for chart meta (server doesn't echo symbol/currency)
        data.symbol = payload.symbol;
        data.currency = payload.currency;
        renderResult(data);
        if (data.quality_status && String(data.quality_status).toLowerCase() !== "ok") {
          // no form error; quality shown in panel. keep UI calm.
          hideError();
        }
        return;
      }

      renderErrorPayload(data || { error: "Respuesta invalida del servidor." }, response.status);
    } catch (err) {
      renderErrorPayload({ error: "No se pudo conectar con el servidor local." }, 0);
    } finally {
      setBusy(false);
    }
  }

  form.addEventListener("submit", function (event) {
    handleSubmit(event);
  });

  // Initial state
  renderStatus("Sin datos");
  setText(kpiBars, "-");
  setText(kpiFirst, "-");
  setText(kpiLast, "-");
  setText(detailSnapshot, "-");
  setText(detailHash, "-");
  renderLimitations([]);
  showChartEmpty("Sin grafico", "Carga un CSV valido para generar un snapshot.");
})();

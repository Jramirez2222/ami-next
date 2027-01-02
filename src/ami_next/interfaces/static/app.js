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
  var overlayStatus = document.getElementById("overlay-status");
  var hoverDetail = document.getElementById("hover-detail");

  var indicatorsMeta = document.getElementById("indicators-meta");
  var rsiPanelValue = document.getElementById("rsi-panel-value");
  var rsiEmpty = document.getElementById("rsi-empty");
  var rsiChart = document.getElementById("rsi-chart");
  var macdPanelValues = document.getElementById("macd-panel-values");
  var macdEmpty = document.getElementById("macd-empty");
  var macdChart = document.getElementById("macd-chart");
  var navIndicators = document.getElementById("nav-indicators");
  var navAnalisis = document.getElementById("nav-analisis");
  var navLiquidez = document.getElementById("nav-liquidez");
  var navEstructura = document.getElementById("nav-estructura");

  var toggleSwings = document.getElementById("toggle-swings");
  var overlayToggles = {
    ema20: document.getElementById("toggle-ema20"),
    ema50: document.getElementById("toggle-ema50"),
    sma20: document.getElementById("toggle-sma20")
  };

  var MAX_CSV_BYTES = 2000000;
  var UNAVAILABLE_TEXT = "no disponible";
  var currentSource = "binance";
  // Binance inicia con 120/100/2 por decision del propietario (D-0xx pendiente);
  // CSV conserva campos vacios obligatorios. Se guardan ediciones por pestana.
  var commonValuesBySource = {
    binance: { bars: barsInput.value, min_bars: minBarsInput.value, stale_after_days: staleInput.value },
    csv: { bars: "", min_bars: "", stale_after_days: "" }
  };
  var renderedBars = [];
  var parsedChartBars = [];
  var chartGeom = null;
  var lastIndicatorsDto = null;
  var lastSourceDescription = "";

  function setText(node, value) { if (node) node.textContent = value; }
  function clearNode(node) { if (node) { while (node.firstChild) { node.removeChild(node.firstChild); } } }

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
    setText(overlayStatus, "");
    setText(chartMeta, "Sin snapshot");
    renderedBars = [];
    parsedChartBars = [];
    chartGeom = null;
    setHoverDetail(null, -1);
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

  function isOverlayEnabled(key) {
    var box = overlayToggles[key];
    return Boolean(box && box.checked);
  }

  function activeOverlayDrawList(indicatorsDto) {
    var out = [];
    var overlays = indicatorsDto && indicatorsDto.overlays ? indicatorsDto.overlays : {};
    ["ema20", "ema50", "sma20"].forEach(function (key) {
      var dto = overlays[key];
      var enabled = isOverlayEnabled(key);
      if (!enabled || !dto || !dto.available || !Array.isArray(dto.series)) return;
      var numeric = dto.series.map(function (v) { return v === null || v === undefined ? NaN : finiteNumber(v); });
      out.push({ key: key, label: dto.label || key.toUpperCase(), color: dto.color || "#60a5fa", values: numeric });
    });
    return out;
  }

  function renderOverlayStatus(indicatorsDto) {
    if (!overlayStatus) return;
    var notes = [];
    var overlays = indicatorsDto && indicatorsDto.overlays ? indicatorsDto.overlays : null;
    ["ema20", "ema50", "sma20"].forEach(function (key) {
      if (!isOverlayEnabled(key)) return;
      var dto = overlays ? overlays[key] : null;
      if (!dto || !dto.available) {
        var label = dto && dto.label ? dto.label : key.toUpperCase();
        var reason = dto && dto.reason ? dto.reason : "sin snapshot de velas cerradas";
        notes.push(label + ": " + UNAVAILABLE_TEXT + " (" + reason + ")");
      }
    });
    setText(overlayStatus, notes.join("  |  "));
  }

  function renderLegend(overlaysToDraw) {
    clearNode(chartLegend);
    var items = [{ color: "#35c46a", label: "Alza" }, { color: "#ef5f5b", label: "Baja" }, { color: "#7f97ad", label: "Volumen" }];
    (overlaysToDraw || []).forEach(function (o) { items.push({ color: o.color, label: o.label }); });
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

  function renderPriceChart(bars, overlaysToDraw) {
    clearNode(priceChart);
    var width = 1200, height = 380;
    priceChart.setAttribute("viewBox", "0 0 1200 380");
    var margin = { top: 18, right: 78, bottom: 30, left: 10 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;
    var maxPrice = Math.max.apply(null, bars.map(function (b) { return b.high; }));
    var minPrice = Math.min.apply(null, bars.map(function (b) { return b.low; }));
    (overlaysToDraw || []).forEach(function (o) {
      o.values.forEach(function (v) {
        if (Number.isFinite(v)) {
          if (v > maxPrice) maxPrice = v;
          if (v < minPrice) minPrice = v;
        }
      });
    });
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

    (overlaysToDraw || []).forEach(function (o) {
      var points = [];
      for (var i = 0; i < o.values.length && i < n; i += 1) {
        var v = o.values[i];
        if (!Number.isFinite(v)) continue;
        var x = margin.left + (i + 0.5) * slot;
        points.push(x.toFixed(2) + "," + yFor(v).toFixed(2));
      }
      if (points.length >= 2) {
        priceChart.appendChild(svgEl("polyline", {
          points: points.join(" "),
          fill: "none",
          stroke: o.color,
          "stroke-width": "2",
          "stroke-opacity": "0.95",
          "stroke-linejoin": "round",
          "vector-effect": "non-scaling-stroke",
          "class": "overlay-line",
          "data-indicator": o.key
        }));
      }
    });

    // Marcadores de puntos swing (solo dibujo, datos del DTO; sin recalculo)
    if (toggleSwings && toggleSwings.checked && lastIndicatorsDto && Array.isArray(lastIndicatorsDto.swing_points)) {
      var swingMap = {};
      lastIndicatorsDto.swing_points.forEach(function (pt) {
        if (pt && pt.date) swingMap[pt.date] = pt;
      });
      bars.forEach(function (bar, i) {
        var key = barDateKey(bar);
        var pt = swingMap[key];
        if (!pt) return;
        var xCenter = margin.left + (i + 0.5) * slot;
        if (pt.type === "HIGH") {
          var tipY = yFor(bar.high) - 10;
          var baseY = tipY - 8;
          var hw = Math.max(3, Math.min(6, slot * 0.2));
          priceChart.appendChild(svgEl("polygon", {
            points: xCenter.toFixed(2) + "," + tipY.toFixed(2) + " " + (xCenter - hw).toFixed(2) + "," + baseY.toFixed(2) + " " + (xCenter + hw).toFixed(2) + "," + baseY.toFixed(2),
            fill: "#f59e0b",
            stroke: "#f59e0b",
            "stroke-width": "1"
          }));
        } else if (pt.type === "LOW") {
          var tipY2 = yFor(bar.low) + 10;
          var baseY2 = tipY2 + 8;
          var hw2 = Math.max(3, Math.min(6, slot * 0.2));
          priceChart.appendChild(svgEl("polygon", {
            points: xCenter.toFixed(2) + "," + tipY2.toFixed(2) + " " + (xCenter - hw2).toFixed(2) + "," + baseY2.toFixed(2) + " " + (xCenter + hw2).toFixed(2) + "," + baseY2.toFixed(2),
            fill: "#22d3ee",
            stroke: "#22d3ee",
            "stroke-width": "1"
          }));
        }
      });
    }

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

  function seriesDisplayAt(seriesDisplay, idx) {
    if (!Array.isArray(seriesDisplay) || idx < 0 || idx >= seriesDisplay.length) return UNAVAILABLE_TEXT;
    var val = seriesDisplay[idx];
    return val === null || val === undefined || val === "" ? UNAVAILABLE_TEXT : String(val);
  }

  function setHoverDetail(bar, idx) {
    clearNode(hoverDetail);
    if (!bar && (idx === undefined || idx < 0)) {
      var hint = document.createElement("span");
      hint.className = "hover-hint";
      setText(hint, "Detalle de vela: pasa el cursor sobre el grafico.");
      hoverDetail.appendChild(hint);
      return;
    }
    var parts = [];
    if (bar) {
      parts = [
        "Fecha: " + shortDate(bar.open_time_utc),
        "O: " + bar.open,
        "H: " + bar.high,
        "L: " + bar.low,
        "C: " + bar.close,
        "V: " + bar.volume,
        "Cierre UTC: " + bar.close_time_utc
      ];
    }
    var dto = lastIndicatorsDto;
    if (dto && dto.available && idx !== undefined && idx >= 0) {
      var ov = dto.overlays || {};
      var ema20 = ov.ema20 || {};
      var ema50 = ov.ema50 || {};
      var sma20 = ov.sma20 || {};
      var rsi = dto.rsi || {};
      var macd = dto.macd || {};
      parts.push("EMA20: " + (isOverlayEnabled("ema20") ? seriesDisplayAt(ema20.series_display, idx) : "oculta"));
      parts.push("EMA50: " + (isOverlayEnabled("ema50") ? seriesDisplayAt(ema50.series_display, idx) : "oculta"));
      parts.push("SMA20: " + (isOverlayEnabled("sma20") ? seriesDisplayAt(sma20.series_display, idx) : "oculta"));
      parts.push("RSI14: " + seriesDisplayAt(rsi.series_display, idx));
      parts.push("MACD L/S/H: " + seriesDisplayAt(macd.line_series_display, idx) + " / " + seriesDisplayAt(macd.signal_series_display, idx) + " / " + seriesDisplayAt(macd.histogram_series_display, idx));
    } else {
      parts.push("Indicadores: " + UNAVAILABLE_TEXT);
    }
    var swingPt = bar ? swingPointForBar(bar) : null;
    if (swingPt) {
      var swingLabel = swingPt.type === "HIGH" ? "Máximo" : "Mínimo";
      parts.push("Punto: " + swingLabel + " " + swingPt.price + " (confirma " + swingPt.confirmed_date + ")");
    }
    setText(hoverDetail, parts.join("  |  "));
  }

  function barDateKey(bar) {
    var iso = String((bar && bar.open_time_utc) || "");
    var interval = (lastIndicatorsDto && lastIndicatorsDto.interval) || "1d";
    if (interval === "1d") return iso.slice(0, 10);
    var d = new Date(iso);
    if (isNaN(d.getTime())) return iso.slice(0, 10);
    function pad(n) { return String(n).padStart(2, "0"); }
    return d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate()) + " " + pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes()) + " UTC";
  }

  function swingPointForBar(bar) {
    if (!lastIndicatorsDto || !Array.isArray(lastIndicatorsDto.swing_points)) return null;
    var key = barDateKey(bar);
    if (!key) return null;
    for (var i = 0; i < lastIndicatorsDto.swing_points.length; i += 1) {
      var p = lastIndicatorsDto.swing_points[i];
      if (p && p.date === key) return p;
    }
    return null;
  }

  function handleChartHover(evt) {
    if (!chartGeom || !renderedBars.length) return;
    var svg = evt.currentTarget;
    var rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    var x = (evt.clientX - rect.left) * (chartGeom.width / rect.width);
    var idx = Math.floor((x - chartGeom.margin.left) / chartGeom.slot);
    if (idx < 0 || idx >= renderedBars.length) { setHoverDetail(null, -1); return; }
    setHoverDetail(renderedBars[idx], idx);
  }

  function panelBarCount() {
    if (renderedBars.length) return renderedBars.length;
    if (lastIndicatorsDto && lastIndicatorsDto.n_bars) return lastIndicatorsDto.n_bars;
    return 0;
  }

  function handlePanelHover(evt) {
    var n = panelBarCount();
    if (!n) { setHoverDetail(null, -1); return; }
    var svg = evt.currentTarget;
    var rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    var x = (evt.clientX - rect.left) * (1200 / rect.width);
    var plotW = 1200 - 10 - 78;
    var slot = plotW / n;
    var idx = Math.floor((x - 10) / slot);
    if (idx < 0 || idx >= n) { setHoverDetail(null, -1); return; }
    setHoverDetail(renderedBars[idx] || null, idx);
  }

  function renderRsiPanel(rsiDto) {
    clearNode(rsiChart);
    if (!rsiDto || !rsiDto.available) {
      rsiChart.hidden = true;
      rsiEmpty.hidden = false;
      setText(rsiPanelValue, rsiDto && rsiDto.display ? rsiDto.display : UNAVAILABLE_TEXT);
      var reason = rsiDto && rsiDto.reason ? rsiDto.reason : "sin snapshot de velas cerradas";
      setText(rsiEmpty, UNAVAILABLE_TEXT + " — " + reason);
      return;
    }
    rsiEmpty.hidden = true;
    rsiChart.hidden = false;
    setText(rsiPanelValue, "RSI14: " + rsiDto.display);

    var width = 1200, height = 200;
    rsiChart.setAttribute("viewBox", "0 0 1200 200");
    var margin = { left: 10, right: 78, top: 12, bottom: 24 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;
    var n = panelBarCount() || rsiDto.n_bars || rsiDto.series.length;
    var slot = plotW / n;
    function yFor(v) { return margin.top + ((100 - v) / 100) * plotH; }

    [100, 70, 50, 30, 0].forEach(function (level) {
      var y = yFor(level);
      var ref = level === 70 || level === 30 || level === 50;
      rsiChart.appendChild(svgEl("line", {
        x1: margin.left, y1: y.toFixed(2), x2: margin.left + plotW, y2: y.toFixed(2),
        stroke: level === 50 ? "#2a425c" : "#21344a",
        "stroke-width": "1",
        "stroke-dasharray": ref ? "5 4" : "none"
      }));
      var label = svgEl("text", { x: margin.left + plotW + 8, y: (y + 4).toFixed(2), fill: "#7f97ad", "font-size": "10" });
      label.textContent = String(level);
      rsiChart.appendChild(label);
    });

    var points = [];
    rsiDto.series.forEach(function (v, i) {
      if (v === null || v === undefined || i >= n) return;
      var num = finiteNumber(v);
      if (!Number.isFinite(num)) return;
      var x = margin.left + (i + 0.5) * slot;
      points.push(x.toFixed(2) + "," + yFor(num).toFixed(2));
    });
    if (points.length >= 2) {
      rsiChart.appendChild(svgEl("polyline", {
        points: points.join(" "),
        fill: "none",
        stroke: "#60a5fa",
        "stroke-width": "2",
        "stroke-linejoin": "round",
        "vector-effect": "non-scaling-stroke",
        "data-series": "rsi14"
      }));
    }
  }

  function renderMacdPanel(macdDto) {
    clearNode(macdChart);
    if (!macdDto || !macdDto.available) {
      macdChart.hidden = true;
      macdEmpty.hidden = false;
      setText(macdPanelValues, "Linea: " + UNAVAILABLE_TEXT + " | Senal: " + UNAVAILABLE_TEXT + " | Histograma: " + UNAVAILABLE_TEXT);
      var reason = macdDto && macdDto.reason ? macdDto.reason : "sin snapshot de velas cerradas";
      setText(macdEmpty, UNAVAILABLE_TEXT + " — " + reason);
      return;
    }
    macdEmpty.hidden = true;
    macdChart.hidden = false;
    setText(
      macdPanelValues,
      "Linea: " + macdDto.display + " | Senal: " + macdDto.signal_display + " | Histograma: " + macdDto.histogram_display
    );

    var width = 1200, height = 240;
    macdChart.setAttribute("viewBox", "0 0 1200 240");
    var margin = { left: 10, right: 78, top: 12, bottom: 22 };
    var plotW = width - margin.left - margin.right;
    var plotH = height - margin.top - margin.bottom;
    var n = panelBarCount() || macdDto.n_bars || macdDto.line_series.length;
    var slot = plotW / n;
    var bound = 0;
    [macdDto.line_series, macdDto.signal_series, macdDto.histogram_series].forEach(function (arr) {
      (arr || []).forEach(function (v) {
        if (v === null || v === undefined) return;
        var num = Math.abs(finiteNumber(v));
        if (Number.isFinite(num) && num > bound) bound = num;
      });
    });
    if (!(bound > 0)) bound = 1;
    function yFor(v) { return margin.top + ((bound - v) / (2 * bound)) * plotH; }
    var yZero = yFor(0);

    macdChart.appendChild(svgEl("line", { x1: margin.left, y1: yZero.toFixed(2), x2: margin.left + plotW, y2: yZero.toFixed(2), stroke: "#35506d", "stroke-width": "1" }));
    [bound, 0, -bound].forEach(function (lvl) {
      var label = svgEl("text", { x: margin.left + plotW + 8, y: (yFor(lvl) + 4).toFixed(2), fill: "#7f97ad", "font-size": "10" });
      label.textContent = formatPrice(lvl);
      macdChart.appendChild(label);
    });

    var barW = Math.max(1, Math.min(12, slot * 0.55));
    macdDto.histogram_series.forEach(function (v, i) {
      if (v === null || v === undefined || i >= n) return;
      var num = finiteNumber(v);
      if (!Number.isFinite(num)) return;
      var x = margin.left + (i + 0.5) * slot - barW / 2;
      var y = yFor(num);
      var h = Math.max(1, Math.abs(y - yZero));
      macdChart.appendChild(svgEl("rect", {
        x: x.toFixed(2),
        y: Math.min(y, yZero).toFixed(2),
        width: barW.toFixed(2),
        height: h.toFixed(2),
        fill: num >= 0 ? "#35c46a" : "#ef5f5b",
        "fill-opacity": "0.5",
        "data-series": "macd-histogram"
      }));
    });

    [["line_series", "macd-line", "#60a5fa"], ["signal_series", "macd-signal", "#f2b24a"]].forEach(function (spec) {
      var arr = macdDto[spec[0]] || [];
      var pts = [];
      for (var i = 0; i < arr.length && i < n; i += 1) {
        if (arr[i] === null || arr[i] === undefined) continue;
        var num = finiteNumber(arr[i]);
        if (!Number.isFinite(num)) continue;
        var x = margin.left + (i + 0.5) * slot;
        pts.push(x.toFixed(2) + "," + yFor(num).toFixed(2));
      }
      if (pts.length >= 2) {
        macdChart.appendChild(svgEl("polyline", {
          points: pts.join(" "),
          fill: "none",
          stroke: spec[2],
          "stroke-width": "1.8",
          "stroke-linejoin": "round",
          "vector-effect": "non-scaling-stroke",
          "data-series": spec[1]
        }));
      }
    });
  }

  function renderIndicatorCards(indDto) {
    var byKey = {};
    if (indDto && Array.isArray(indDto.cards)) {
      indDto.cards.forEach(function (card) { if (card && card.key) byKey[card.key] = card; });
    }
    var keys = ["ema20", "ema50", "sma20", "rsi14", "macd", "volatility_20d"];
    keys.forEach(function (key) {
      var card = byKey[key] || null;
      var available = Boolean(card && card.available);
      var root = document.querySelector('[data-indicator-card="' + key + '"]');
      if (root) root.classList.toggle("is-missing", !available);
      var valueNode = document.getElementById("ind-value-" + key);
      setText(valueNode, available ? card.display : UNAVAILABLE_TEXT);
      setText(document.getElementById("ind-reason-" + key), available ? "" : (card && card.reason ? card.reason : "sin snapshot de velas cerradas"));
      var metaText = card ? ("min. " + card.required_bars + " velas cerradas · disponibles: " + (card.n_bars != null ? card.n_bars : 0)) : ("min. " + UNAVAILABLE_TEXT);
      if (key === "macd") metaText += " · valor = linea MACD";
      if (key === "volatility_20d" && indDto && indDto.periods_per_year) metaText += " · anualizacion " + indDto.periods_per_year + " dias";
      setText(document.getElementById("ind-meta-" + key), metaText);
      if (key === "macd") {
        setText(document.getElementById("ind-signal-macd"), "Senal: " + (available ? card.signal_display : UNAVAILABLE_TEXT));
        setText(document.getElementById("ind-hist-macd"), "Histograma: " + (available ? card.histogram_display : UNAVAILABLE_TEXT));
      }
    });
  }

  function renderIndicators(indDto, sourceDescription) {
    lastIndicatorsDto = indDto && typeof indDto === "object" ? indDto : null;
    lastSourceDescription = sourceDescription || "";
    var swingPoints = lastIndicatorsDto && Array.isArray(lastIndicatorsDto.swing_points)
      ? lastIndicatorsDto.swing_points
      : [];
    if (typeof window.updateSwingPoints === "function") {
      window.updateSwingPoints(swingPoints);
    }
    var equalLevels = lastIndicatorsDto && Array.isArray(lastIndicatorsDto.equal_levels)
      ? lastIndicatorsDto.equal_levels
      : [];
    if (typeof window.updateEqualLevels === "function") {
      window.updateEqualLevels(equalLevels);
    }
    var fakeouts = lastIndicatorsDto && Array.isArray(lastIndicatorsDto.fakeouts)
      ? lastIndicatorsDto.fakeouts
      : [];
    if (typeof window.updateFakeouts === "function") {
      window.updateFakeouts(fakeouts);
    }
    renderIndicatorCards(lastIndicatorsDto);

    if (indicatorsMeta) {
      if (lastIndicatorsDto && lastIndicatorsDto.available) {
        var ppy = lastIndicatorsDto.periods_per_year ? " · anualizacion vol: " + lastIndicatorsDto.periods_per_year + "/ano" : "";
        setText(indicatorsMeta, (lastSourceDescription ? lastSourceDescription + " | " : "") + "Ultima vela cerrada: " + (lastIndicatorsDto.last_closed_day || "-") + " · " + lastIndicatorsDto.n_bars + " velas cerradas" + ppy);
      } else {
        setText(indicatorsMeta, "Sin snapshot — indicadores no disponibles");
      }
    }

    renderOverlayStatus(lastIndicatorsDto);
    renderRsiPanel(lastIndicatorsDto ? lastIndicatorsDto.rsi : null);
    renderMacdPanel(lastIndicatorsDto ? lastIndicatorsDto.macd : null);
  }

  function refreshOverlaysOnly() {
    renderOverlayStatus(lastIndicatorsDto);
    if (!parsedChartBars.length) return;
    var toDraw = activeOverlayDrawList(lastIndicatorsDto);
    chartGeom = renderPriceChart(parsedChartBars, toDraw);
    renderVolumeChart(parsedChartBars, chartGeom);
    renderLegend(toDraw);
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

    parsedChartBars = parsed;
    var toDraw = activeOverlayDrawList(lastIndicatorsDto);
    chartGeom = renderPriceChart(parsed, toDraw);
    renderVolumeChart(parsed, chartGeom);
    renderedBars = parsed.map(function (b) {
      return { open_time_utc: b.open_time_utc, close_time_utc: b.close_time_utc, open: b.openStr, high: b.highStr, low: b.lowStr, close: b.closeStr, volume: b.volumeStr };
    });
    renderLegend(toDraw);
    renderOverlayStatus(lastIndicatorsDto);
    showChart();
    setText(chartMeta, symbol + " / " + currency + " - " + parsed.length + " velas (snapshot)");
    setHoverDetail(null, -1);
  }

  function describeSource(payload) {
    var provider = payload.provider_id || "-";
    var st = payload.source_type || "-";
    var sim = payload.is_simulated ? "simulado" : "no simulado";
    return provider + " | " + st + " | " + sim;
  }

  function renderResult(payload) {
    var sourceDesc = describeSource(payload);
    renderStatus(payload.quality_status || "unknown");
    setText(kpiBars, payload.bars_used != null ? String(payload.bars_used) : "-");
    setText(kpiSource, sourceDesc);
    var lastClosed = payload.last_day || (payload.last_closed_close_time_utc ? shortDate(payload.last_closed_close_time_utc) : "-");
    setText(kpiLastClosed, lastClosed);
    setText(detailSource, sourceDesc + (payload.fetched_at_utc ? " | fetched: " + payload.fetched_at_utc : ""));
    setText(detailLastClosed, payload.last_day ? (payload.last_day + (payload.last_closed_close_time_utc ? " (cierre: " + payload.last_closed_close_time_utc + ")" : "")) : "-");
    setText(detailSnapshot, payload.snapshot_id || "-");
    setText(detailHash, payload.content_hash || "-");
    setText(detailFirst, payload.first_day || "-");
    setText(detailLast, payload.last_day || "-");
    renderLimitations(payload.limitations || []);

    renderIndicators(payload.indicators || null, sourceDesc);

    var bars = Array.isArray(payload.bars) ? payload.bars : [];
    if (payload.snapshot_id && bars.length > 0) {
      renderChart(bars, String(payload.symbol || ""), String(payload.currency || ""));
    } else {
      var reasonText = (payload.limitations && payload.limitations.length)
        ? "No hay snapshot para graficar. Revisa los motivos del informe."
        : "No hay snapshot para graficar.";
      showChartEmpty("Sin grafico", reasonText);
      renderOverlayStatus(lastIndicatorsDto);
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
    renderIndicators(null, "");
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

  function syncNavActive(activeNav) {
    [navAnalisis, navIndicators, navLiquidez, navEstructura].forEach(function (item) {
      if (!item) return;
      var isActive = item === activeNav;
      item.classList.toggle("active", isActive);
      if (isActive) item.setAttribute("aria-current", "page");
      else item.removeAttribute("aria-current");
    });
  }

  tabBinance.addEventListener("click", function () { setSource("binance"); });
  tabCsv.addEventListener("click", function () { setSource("csv"); });
  form.addEventListener("submit", function (event) { handleSubmit(event); });
  priceChart.addEventListener("mousemove", handleChartHover);
  volumeChart.addEventListener("mousemove", handleChartHover);
  priceChart.addEventListener("mouseleave", function () { setHoverDetail(null, -1); });
  volumeChart.addEventListener("mouseleave", function () { setHoverDetail(null, -1); });
  rsiChart.addEventListener("mousemove", handlePanelHover);
  macdChart.addEventListener("mousemove", handlePanelHover);
  rsiChart.addEventListener("mouseleave", function () { setHoverDetail(null, -1); });
  macdChart.addEventListener("mouseleave", function () { setHoverDetail(null, -1); });

  Object.keys(overlayToggles).forEach(function (key) {
    var box = overlayToggles[key];
    if (box) box.addEventListener("change", refreshOverlaysOnly);
  });
  if (toggleSwings) toggleSwings.addEventListener("change", refreshOverlaysOnly);
  if (navIndicators) navIndicators.addEventListener("click", function () { syncNavActive(navIndicators); });
  if (navLiquidez) navLiquidez.addEventListener("click", function () { syncNavActive(navLiquidez); });
  if (navEstructura) navEstructura.addEventListener("click", function () { syncNavActive(navEstructura); });
  if (navAnalisis) navAnalisis.addEventListener("click", function () { syncNavActive(navAnalisis); });
  window.addEventListener("hashchange", function () {
    if (window.location.hash === "#indicadores") syncNavActive(navIndicators);
    else if (window.location.hash === "#liquidez") syncNavActive(navLiquidez);
    else if (window.location.hash === "#estructura") syncNavActive(navEstructura);
    else syncNavActive(navAnalisis);
  });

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
  window.updateSwingPoints = function (swingPoints) {
    var swingPointsList = document.getElementById("swing-points-list");
    var swingPointsEmpty = document.getElementById("swing-points-empty");
    var swingPointsText = document.getElementById("swing-points-text");
    if (!swingPointsList || !swingPointsEmpty || !swingPointsText) return;
    swingPointsList.innerHTML = "";
    var points = Array.isArray(swingPoints) ? swingPoints : [];
    swingPointsText.style.display = "block";
    if (points.length === 0) {
      swingPointsEmpty.style.display = "block";
      swingPointsList.style.display = "none";
    } else {
      swingPointsEmpty.style.display = "none";
      swingPointsList.style.display = "block";
      points.forEach(function (point) {
        var li = document.createElement("li");
        li.textContent = point.date + " · " + (point.type === "HIGH" ? "Máximo" : "Mínimo") + ": " + point.price + " · confirmado con la vela del " + point.confirmed_date;
        swingPointsList.appendChild(li);
      });
    }
  };

  window.updateEqualLevels = function (equalLevels) {
    var list = document.getElementById("equal-levels-list");
    var empty = document.getElementById("equal-levels-empty");
    var text = document.getElementById("equal-levels-text");
    if (!list || !empty || !text) return;
    list.innerHTML = "";
    var levels = Array.isArray(equalLevels) ? equalLevels : [];
    text.style.display = "block";
    if (levels.length === 0) {
      empty.style.display = "block";
      list.style.display = "none";
      if (!lastIndicatorsDto || !lastIndicatorsDto.available) {
        empty.textContent = "No hay datos todavía. Ejecuta un análisis para cargar velas cerradas.";
      } else {
        empty.textContent = "No se encontraron máximos/mínimos iguales en las velas cerradas disponibles.";
      }
    } else {
      empty.style.display = "none";
      list.style.display = "block";
      levels.forEach(function (level) {
        var li = document.createElement("li");
        var label = level.type === "HIGH" ? "Máximos iguales" : "Mínimos iguales";
        var dates = Array.isArray(level.swing_dates) ? level.swing_dates.join(", ") : "";
        var msg = label + " · ref " + level.ref_price + " · toques: " + dates + " · confirmado: " + level.confirmed_date + " · estado: " + (level.status === "broken" ? "roto" : "activo");
        if (level.status === "broken" && level.broken_date) {
          msg += " · ruptura: " + level.broken_date;
        }
        li.textContent = msg;
        list.appendChild(li);
      });
    }
  };

  window.updateFakeouts = function (fakeouts) {
    var list = document.getElementById("fakeouts-list");
    var empty = document.getElementById("fakeouts-empty");
    var text = document.getElementById("fakeouts-text");
    if (!list || !empty || !text) return;
    list.innerHTML = "";
    var items = Array.isArray(fakeouts) ? fakeouts : [];
    text.style.display = "block";
    if (items.length === 0) {
      empty.style.display = "block";
      list.style.display = "none";
      if (!lastIndicatorsDto || !lastIndicatorsDto.available) {
        empty.textContent = "No hay datos todavía. Ejecuta un análisis para cargar velas cerradas.";
      } else {
        empty.textContent = "No se encontraron falsas rupturas en las velas cerradas disponibles.";
      }
    } else {
      empty.style.display = "none";
      list.style.display = "block";
      items.forEach(function (fo) {
        var li = document.createElement("li");
        var dir = fo.direction === "up" ? "alcista" : "bajista";
        var level = fo.level_type === "HIGH" ? "máximo" : "mínimo";
        var msg = fo.date + " · Falsa ruptura " + dir + " sobre " + level + " " + fo.ref_price
          + " (ref.) · mecha " + fo.wick_extreme + ", cierre " + fo.close
          + " · estado: " + (fo.status === "invalidated" ? "invalidada" : "confirmada");
        if (fo.status === "invalidated" && fo.invalidated_date) {
          msg += " · invalidada " + fo.invalidated_date;
        }
        li.textContent = msg;
        list.appendChild(li);
      });
    }
  };

  renderLimitations([]);
  showChartEmpty("Sin grafico", "Ejecuta un analisis para generar un snapshot.");
  renderIndicators(null, "");
  window.updateSwingPoints([]);
  window.updateEqualLevels([]);
  window.updateFakeouts([]);
  setSource("binance");
})();

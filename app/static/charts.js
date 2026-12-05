/* Reports page charts. Data comes embedded in #report-data (same shape as /reports/data.json).
 * Colors are read from CSS custom properties so light/dark mode stay in one place (style.css).
 * Entity → color is fixed: income = series-1, spending = series-2, net = series-3, budget = neutral. */
(function () {
  "use strict";
  var dataEl = document.getElementById("report-data");
  if (!dataEl || !window.Chart) return;
  var report = JSON.parse(dataEl.textContent);
  var charts = [];

  function css(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  function reducedMotion() {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function money(cents, opts) {
    var v = cents / 100;
    var abs = Math.abs(v);
    var s = abs.toLocaleString("en-US", {
      minimumFractionDigits: opts && opts.whole ? 0 : 2,
      maximumFractionDigits: opts && opts.whole ? 0 : 2,
    });
    return (v < 0 ? "-$" : "$") + s;
  }

  // Axis ticks: full under 10,000, compact once the axis reaches it (one style per axis).
  function tickFormatter(axisMaxCents) {
    var compact = Math.abs(axisMaxCents) >= 1000000;
    return function (value) {
      var cents = value;
      if (!compact || cents === 0) return money(cents, { whole: true });
      var k = Math.abs(cents) / 100000;
      return (cents < 0 ? "-$" : "$") + (k % 1 === 0 ? k.toFixed(0) : k.toFixed(1)) + "K";
    };
  }

  // Draw a value label just past the end of each bar in the chosen datasets (text ink, not series color).
  var tipLabels = {
    id: "tipLabels",
    afterDatasetsDraw: function (chart, _args, opts) {
      if (!opts || !opts.datasets) return;
      var ctx = chart.ctx;
      ctx.save();
      ctx.font = "12px " + opts.font;
      ctx.fillStyle = opts.color;
      ctx.textBaseline = "middle";
      opts.datasets.forEach(function (dsIndex) {
        var meta = chart.getDatasetMeta(dsIndex);
        if (meta.hidden) return;
        meta.data.forEach(function (bar, i) {
          var text = opts.format(dsIndex, i);
          if (!text) return;
          ctx.textAlign = "left";
          ctx.fillText(text, bar.x + 6, bar.y);
        });
      });
      ctx.restore();
    },
  };

  function baseOptions(theme) {
    return {
      responsive: true,
      maintainAspectRatio: false,
      animation: reducedMotion() ? false : { duration: 250 },
      font: { family: theme.font },
      plugins: {
        legend: { display: false }, // HTML legend above each chart
        tooltip: {
          backgroundColor: theme.tooltipBg,
          titleColor: theme.textPrimary,
          bodyColor: theme.textPrimary,
          borderColor: theme.border,
          borderWidth: 1,
          padding: 10,
          boxPadding: 4,
          usePointStyle: true,
          titleFont: { family: theme.font, weight: "600" },
          bodyFont: { family: theme.font },
        },
      },
    };
  }

  function axis(theme, extra) {
    return Object.assign(
      {
        grid: { color: theme.grid, lineWidth: 1, drawTicks: false },
        border: { color: theme.baseline, width: 1 },
        ticks: { color: theme.textSecondary, font: { family: theme.font, size: 12 }, padding: 6 },
      },
      extra || {}
    );
  }

  function readTheme() {
    return {
      font: css("--font") || "system-ui, -apple-system, 'Segoe UI', sans-serif",
      surface: css("--surface-1"),
      textPrimary: css("--text-primary"),
      textSecondary: css("--text-secondary"),
      grid: css("--grid"),
      baseline: css("--baseline"),
      border: css("--border"),
      tooltipBg: css("--surface-1"),
      s1: css("--series-1"),
      s2: css("--series-2"),
      s3: css("--series-3"),
      budget: css("--budget"),
    };
  }

  var BAR = { maxBarThickness: 24, borderRadius: 4, borderSkipped: "start" };

  function trendChart(theme) {
    var el = document.getElementById("trendChart");
    if (!el) return;
    var t = report.trend;
    var all = [];
    t.forEach(function (m) { all.push(m.income, m.expense, m.net); });
    var maxAbs = Math.max.apply(null, all.map(Math.abs));
    var opts = baseOptions(theme);
    opts.interaction = { mode: "index", intersect: false };
    opts.plugins.tooltip.callbacks = {
      label: function (c) { return " " + c.dataset.label + ": " + money(c.raw); },
    };
    opts.scales = {
      x: axis(theme, { grid: { display: false } }),
      y: axis(theme, {
        beginAtZero: true,
        ticks: Object.assign(axis(theme).ticks, { callback: tickFormatter(maxAbs), maxTicksLimit: 6 }),
      }),
    };
    charts.push(new Chart(el, {
      type: "bar",
      data: {
        labels: t.map(function (m) { return m.label; }),
        datasets: [
          Object.assign({ label: "Income", data: t.map(function (m) { return m.income; }),
            backgroundColor: theme.s1, order: 2, barThickness: 26 }, BAR),
          Object.assign({ label: "Spending", data: t.map(function (m) { return m.expense; }),
            backgroundColor: theme.s2, order: 2, barThickness: 26 }, BAR),
          {
            type: "line", label: "Net", data: t.map(function (m) { return m.net; }), order: 1,
            borderColor: theme.s3, backgroundColor: theme.s3, borderWidth: 2,
            borderJoinStyle: "round", borderCapStyle: "round", tension: 0,
            pointRadius: 4, pointHoverRadius: 6, pointBorderColor: theme.surface, pointBorderWidth: 2,
            pointHitRadius: 14,
          },
        ],
      },
      options: opts,
    }));
  }

  function horizontalScales(theme, maxCents) {
    return {
      x: axis(theme, {
        beginAtZero: true,
        ticks: Object.assign(axis(theme).ticks, { callback: tickFormatter(maxCents), maxTicksLimit: 5 }),
      }),
      y: axis(theme, { grid: { display: false }, ticks: Object.assign(axis(theme).ticks, { color: theme.textPrimary }) }),
    };
  }

  function categoryChart(theme) {
    var el = document.getElementById("categoryChart");
    if (!el) return;
    var rows = report.by_category;
    var max = Math.max.apply(null, rows.map(function (r) { return r.spent; }));
    var opts = baseOptions(theme);
    opts.indexAxis = "y";
    opts.layout = { padding: { right: 84 } };
    opts.scales = horizontalScales(theme, max);
    opts.plugins.tooltip.callbacks = {
      label: function (c) { return " Spent: " + money(c.raw); },
    };
    opts.plugins.tipLabels = {
      datasets: [0], color: theme.textSecondary, font: theme.font,
      format: function (_d, i) { return money(rows[i].spent); },
    };
    charts.push(new Chart(el, {
      type: "bar",
      plugins: [tipLabels],
      data: {
        labels: rows.map(function (r) { return r.name; }),
        datasets: [Object.assign({ label: "Spent", data: rows.map(function (r) { return r.spent; }),
          backgroundColor: theme.s2, categoryPercentage: 0.8, barPercentage: 0.9 }, BAR)],
      },
      options: opts,
    }));
  }

  function budgetChart(theme) {
    var el = document.getElementById("budgetChart");
    if (!el) return;
    var rows = report.budget_vs_actual;
    var max = Math.max.apply(null, rows.map(function (r) { return Math.max(r.budget, r.spent); }));
    var opts = baseOptions(theme);
    opts.indexAxis = "y";
    opts.layout = { padding: { right: 120 } };
    opts.interaction = { mode: "index", intersect: false, axis: "y" };
    opts.scales = horizontalScales(theme, max);
    opts.plugins.tooltip.callbacks = {
      label: function (c) { return " " + c.dataset.label + ": " + money(c.raw); },
      footer: function (items) {
        var r = rows[items[0].dataIndex];
        return r.remaining >= 0 ? money(r.remaining) + " left" : "Over by " + money(-r.remaining);
      },
    };
    opts.plugins.tooltip.footerColor = theme.textSecondary;
    opts.plugins.tooltip.footerFont = { family: theme.font, weight: "400" };
    opts.plugins.tipLabels = {
      datasets: [1], color: theme.textSecondary, font: theme.font,
      format: function (_d, i) {
        var r = rows[i];
        return r.remaining < 0 ? "Over by " + money(-r.remaining) : money(r.remaining) + " left";
      },
    };
    charts.push(new Chart(el, {
      type: "bar",
      plugins: [tipLabels],
      data: {
        labels: rows.map(function (r) { return r.name; }),
        datasets: [
          Object.assign({ label: "Budget", data: rows.map(function (r) { return r.budget; }),
            backgroundColor: theme.budget, categoryPercentage: 0.8, barPercentage: 0.9 }, BAR),
          Object.assign({ label: "Spent", data: rows.map(function (r) { return r.spent; }),
            backgroundColor: theme.s2, categoryPercentage: 0.8, barPercentage: 0.9 }, BAR),
        ],
      },
      options: opts,
    }));
  }

  function render() {
    charts.forEach(function (c) { c.destroy(); });
    charts = [];
    var theme = readTheme();
    trendChart(theme);
    categoryChart(theme);
    budgetChart(theme);
  }

  render();
  // Dark mode uses its own selected steps (style.css); redraw when the OS setting flips.
  if (window.matchMedia) {
    var mq = window.matchMedia("(prefers-color-scheme: dark)");
    if (mq.addEventListener) mq.addEventListener("change", render);
  }
})();

/* Admin dashboard charts.
 *
 * Uses Apache ECharts (open-source charting library started at Baidu, now an
 * Apache top-level project). The script is loaded from, in order:
 *   1. static/vendor/echarts.min.js  (put the file there to work fully offline)
 *   2. Chinese CDNs (staticfile / bootcdn) — fast inside mainland China
 *   3. international CDNs (jsDelivr / unpkg)
 * If none can be reached (e.g. no internet in the classroom), a small built-in
 * SVG renderer draws the same charts so the dashboard never stays empty.
 */
(function () {
  "use strict";
  const stats = JSON.parse(document.getElementById("stats-data").textContent);
  const L = JSON.parse(document.getElementById("i18n-data").textContent);
  const engineLabel = document.querySelector("[data-engine]");
  const PALETTE = ["#1F5AA6", "#E9B949", "#C0583A", "#2E8B77", "#4C83CC", "#8E3B24", "#0E2A52", "#9AB7DE"];
  const METHOD_COLORS = { alipay: "#1677FF", wechat: "#07C160", unionpay: "#D7000F", card: "#0E2A52" };
  const STATUS_COLORS = { pending: "#E9B949", confirmed: "#1F5AA6", completed: "#2E8B77", cancelled: "#B5ADA1" };
  const base = document.querySelector('script[src*="charts.js"]').src.replace(/js\/charts\.js.*$/, "");
  const SOURCES = [
    base + "vendor/echarts.min.js",
    "https://cdn.staticfile.net/echarts/5.5.1/echarts.min.js",
    "https://cdn.bootcdn.net/ajax/libs/echarts/5.5.1/echarts.min.js",
    "https://cdn.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js",
    "https://unpkg.com/echarts@5.5.1/dist/echarts.min.js",
  ];

  const cityName = (c) => (L.zh ? c.city_zh : c.city);
  const data = {
    months: stats.per_month.months,
    room: stats.per_month.room,
    guide: stats.per_month.guide,
    revenue: stats.per_month.revenue,
    methods: stats.methods.map((m) => ({ name: L[m.method] || m.method, key: m.method, value: m.n })),
    cities: stats.by_city.map((c) => ({ name: cityName(c), value: Math.round(c.revenue) })).reverse(),
    nat: stats.nationalities.slice(0, 7).map((n) => ({ name: n.nationality, value: n.n })).reverse(),
    status: stats.status_mix.map((s) => ({ name: L[s.status] || s.status, key: s.status, value: s.n })),
  };

  function loadScript(i) {
    if (i >= SOURCES.length) return Promise.reject();
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      const timer = setTimeout(() => { s.remove(); reject(); }, 3500);
      s.src = SOURCES[i];
      s.onload = () => { clearTimeout(timer); window.echarts ? resolve() : reject(); };
      s.onerror = () => { clearTimeout(timer); reject(); };
      document.head.appendChild(s);
    }).catch(() => loadScript(i + 1));
  }

  // ------------------------------------------------------------ ECharts
  function renderECharts() {
    engineLabel && (engineLabel.textContent = "ECharts " + echarts.version);
    const font = { fontFamily: getComputedStyle(document.body).fontFamily };
    const mk = (id, option) => {
      const chart = echarts.init(document.getElementById(id), null, { renderer: "svg" });
      chart.setOption(Object.assign({ textStyle: font, color: PALETTE, animationDuration: 900 }, option));
      window.addEventListener("resize", () => chart.resize());
    };
    const axis = { axisLine: { lineStyle: { color: "#D9D2C3" } }, axisLabel: { color: "#5B6577" }, splitLine: { lineStyle: { color: "#EFEAE0" } } };
    mk("ch-monthly", {
      tooltip: { trigger: "axis" }, legend: { top: 0, data: [L.room, L.guide, L.revenue] },
      grid: { left: 40, right: 56, top: 40, bottom: 28 },
      xAxis: Object.assign({ type: "category", data: data.months }, axis),
      yAxis: [Object.assign({ type: "value", minInterval: 1 }, axis), Object.assign({ type: "value", position: "right", axisLabel: { formatter: (v) => v / 1000 + "k", color: "#5B6577" } }, { splitLine: { show: false } })],
      series: [
        { name: L.room, type: "bar", stack: "b", data: data.room, barWidth: 26, itemStyle: { color: "#1F5AA6", borderRadius: [0, 0, 0, 0] } },
        { name: L.guide, type: "bar", stack: "b", data: data.guide, itemStyle: { color: "#2E8B77", borderRadius: [8, 8, 0, 0] } },
        { name: L.revenue, type: "line", yAxisIndex: 1, smooth: true, data: data.revenue, symbolSize: 8,
          lineStyle: { width: 3, color: "#E9B949" }, itemStyle: { color: "#E9B949" },
          areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: "rgba(233,185,73,.35)" }, { offset: 1, color: "rgba(233,185,73,0)" }]) } },
      ],
    });
    const donut = (id, items, colorMap) => mk(id, {
      tooltip: { trigger: "item", formatter: "{b}: {c} ({d}%)" }, legend: { bottom: 0, icon: "circle" },
      series: [{ type: "pie", radius: ["48%", "72%"], center: ["50%", "44%"], itemStyle: { borderColor: "#fff", borderWidth: 3, borderRadius: 6 },
        label: { formatter: "{d}%", color: "#1B2333", fontWeight: 600 },
        data: items.map((d) => ({ name: d.name, value: d.value, itemStyle: colorMap ? { color: colorMap[d.key] } : undefined })) }],
    });
    donut("ch-methods", data.methods, METHOD_COLORS);
    donut("ch-status", data.status, STATUS_COLORS);
    const hbar = (id, items, color, suffix) => mk(id, {
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } }, grid: { left: 96, right: 30, top: 10, bottom: 20 },
      xAxis: Object.assign({ type: "value", axisLabel: { color: "#5B6577", formatter: (v) => (v >= 1000 ? v / 1000 + "k" : v) } }, { splitLine: axis.splitLine }),
      yAxis: Object.assign({ type: "category", data: items.map((d) => d.name) }, axis),
      series: [{ type: "bar", data: items.map((d) => d.value), barWidth: 14, itemStyle: { color, borderRadius: [0, 7, 7, 0] },
        label: { show: true, position: "right", color: "#5B6577", fontSize: 11 } }],
    });
    hbar("ch-city", data.cities, "#C0583A");
    hbar("ch-nat", data.nat, "#1F5AA6");
  }

  // ------------------------------------------------- built-in SVG fallback
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, attrs, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    parent && parent.appendChild(n);
    return n;
  };
  const text = (parent, x, y, str, extra = {}) => {
    const t = el("text", Object.assign({ x, y, "font-size": 11, fill: "#5B6577", "font-family": "inherit" }, extra), parent);
    t.textContent = str;
    return t;
  };
  const svgFor = (id) => {
    const box = document.getElementById(id);
    const w = box.clientWidth || 400, h = box.clientHeight || 280;
    box.innerHTML = "";
    return [el("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", height: "100%" }, box), w, h];
  };

  function fbMonthly() {
    const [s, w, h] = svgFor("ch-monthly");
    const pad = { l: 36, r: 46, t: 30, b: 26 };
    const iw = w - pad.l - pad.r, ih = h - pad.t - pad.b, n = data.months.length;
    const maxB = Math.max(1, ...data.room.map((v, i) => v + data.guide[i]));
    const maxR = Math.max(1, ...data.revenue);
    for (let k = 0; k <= 4; k++) {
      const y = pad.t + ih - (ih * k) / 4;
      el("line", { x1: pad.l, x2: w - pad.r, y1: y, y2: y, stroke: "#EFEAE0" }, s);
      text(s, pad.l - 6, y + 4, Math.round((maxB * k) / 4), { "text-anchor": "end" });
      text(s, w - pad.r + 6, y + 4, Math.round((maxR * k) / 4 / 1000) + "k");
    }
    const step = iw / n, bw = Math.min(28, step * 0.5);
    const pts = [];
    data.months.forEach((m, i) => {
      const x = pad.l + step * i + step / 2;
      const hr = (ih * data.room[i]) / maxB, hg = (ih * data.guide[i]) / maxB;
      el("rect", { x: x - bw / 2, y: pad.t + ih - hr, width: bw, height: hr, fill: "#1F5AA6" }, s);
      el("rect", { x: x - bw / 2, y: pad.t + ih - hr - hg, width: bw, height: hg, fill: "#2E8B77", rx: 4 }, s);
      text(s, x, h - 8, m, { "text-anchor": "middle" });
      pts.push([x, pad.t + ih - (ih * data.revenue[i]) / maxR]);
    });
    el("polyline", { points: pts.map((p) => p.join(",")).join(" "), fill: "none", stroke: "#E9B949", "stroke-width": 3 }, s);
    pts.forEach(([x, y]) => el("circle", { cx: x, cy: y, r: 4, fill: "#E9B949", stroke: "#fff", "stroke-width": 2 }, s));
    [[L.room, "#1F5AA6"], [L.guide, "#2E8B77"], [L.revenue, "#E9B949"]].forEach(([lbl, c], i) => {
      el("rect", { x: pad.l + i * 120, y: 6, width: 12, height: 12, rx: 3, fill: c }, s);
      text(s, pad.l + i * 120 + 18, 16, lbl, { fill: "#1B2333" });
    });
  }

  function fbDonut(id, items, colorMap) {
    const [s, w, h] = svgFor(id);
    const total = items.reduce((a, b) => a + b.value, 0) || 1;
    const cx = w / 2, cy = h * 0.4, r = Math.min(w, h) * 0.28, ri = r * 0.62;
    let a0 = -Math.PI / 2;
    items.forEach((d, i) => {
      const a1 = a0 + (2 * Math.PI * d.value) / total;
      const large = a1 - a0 > Math.PI ? 1 : 0;
      const p = (a, rad) => [cx + rad * Math.cos(a), cy + rad * Math.sin(a)];
      const [x0, y0] = p(a0, r), [x1, y1] = p(a1, r), [x2, y2] = p(a1, ri), [x3, y3] = p(a0, ri);
      el("path", { d: `M${x0} ${y0}A${r} ${r} 0 ${large} 1 ${x1} ${y1}L${x2} ${y2}A${ri} ${ri} 0 ${large} 0 ${x3} ${y3}Z`,
                   fill: (colorMap && colorMap[d.key]) || PALETTE[i % PALETTE.length], stroke: "#fff", "stroke-width": 3 }, s);
      const [lx, ly] = p((a0 + a1) / 2, (r + ri) / 2);
      if (d.value / total > 0.06) text(s, lx, ly + 4, Math.round((100 * d.value) / total) + "%", { "text-anchor": "middle", fill: "#fff", "font-weight": 700 });
      a0 = a1;
    });
    const cols = Math.min(items.length, 2), cw = w / cols;
    items.forEach((d, i) => {
      const x = cw * (i % cols) + 14, y = h - 34 + Math.floor(i / cols) * 18;
      el("circle", { cx: x + 5, cy: y - 4, r: 5, fill: (colorMap && colorMap[d.key]) || PALETTE[i % PALETTE.length] }, s);
      text(s, x + 14, y, d.name, { fill: "#1B2333" });
    });
  }

  function fbHbar(id, items, color) {
    const [s, w, h] = svgFor(id);
    const pad = { l: 96, r: 44, t: 8, b: 8 };
    const max = Math.max(1, ...items.map((d) => d.value));
    const rowH = (h - pad.t - pad.b) / Math.max(1, items.length);
    items.forEach((d, i) => {
      const y = pad.t + rowH * i + rowH / 2;
      const bw = ((w - pad.l - pad.r) * d.value) / max;
      text(s, pad.l - 8, y + 4, d.name, { "text-anchor": "end", fill: "#1B2333" });
      el("rect", { x: pad.l, y: y - 7, width: Math.max(2, bw), height: 14, rx: 7, fill: color }, s);
      text(s, pad.l + bw + 6, y + 4, d.value >= 1000 ? (d.value / 1000).toFixed(1) + "k" : d.value);
    });
  }

  function renderFallback() {
    engineLabel && (engineLabel.textContent = "offline SVG");
    fbMonthly();
    fbDonut("ch-methods", data.methods, METHOD_COLORS);
    fbDonut("ch-status", data.status, STATUS_COLORS);
    fbHbar("ch-city", data.cities, "#C0583A");
    fbHbar("ch-nat", data.nat, "#1F5AA6");
  }

  loadScript(0).then(renderECharts, renderFallback);
})();

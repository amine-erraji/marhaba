/* Marhaba v2 — "alive" interface: theme, slideshow, clocks, reveal, hover photos, wishlist, map. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (_) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (_) {} },
  };

  // ------------------------------------------------------------ dark / light
  $$("[data-theme-toggle]").forEach((b) => b.addEventListener("click", () => {
    const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("marhaba-theme", next); } catch (_) {}
  }));

  // ------------------------------------------- currency switcher (MAD/CNY/EUR/USD)
  const curSel = $("[data-currency]");
  if (curSel) {
    const rates = JSON.parse(curSel.dataset.rates);
    let cur = (() => { try { return localStorage.getItem("marhaba-currency") || "MAD"; } catch (_) { return "MAD"; } })();
    if (!rates[cur]) cur = "MAD";
    curSel.value = cur;
    window.__applyCurrency = () => $$(".money[data-mad]").forEach((el) => {
      const v = parseFloat(el.dataset.mad) * rates[cur][0];
      el.textContent = cur === "MAD" ? `${Math.round(v).toLocaleString("en")} MAD` : `${rates[cur][1]}${v < 100 ? v.toFixed(1) : Math.round(v).toLocaleString("en")}`;
      el.classList.toggle("conv", cur !== "MAD");
    });
    curSel.addEventListener("change", () => { cur = curSel.value; try { localStorage.setItem("marhaba-currency", cur); } catch (_) {} window.__applyCurrency(); });
    window.__applyCurrency();
  }

  // -------------------------------------------------- header solid on scroll
  const header = $(".site-header");
  const onScroll = () => header && header.classList.toggle("scrolled", window.scrollY > 40);
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  // ------------------------------------------------------- reveal on scroll
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }), { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    $$(".reveal").forEach((el) => io.observe(el));
  } else {
    $$(".reveal").forEach((el) => el.classList.add("in"));
  }

  // --------------------------------------------- hero slideshow (every 7 s)
  const hero = $("[data-hero]");
  if (hero) {
    const slides = $$(".cine-slide", hero), dots = $$("[data-dots] button", hero);
    let i = 0, timer;
    const show = (n) => {
      if (n === i) return;
      const prev = slides[i];
      slides.forEach((x) => x.classList.remove("out"));
      prev.classList.remove("on"); prev.classList.add("out");          // keeps its zoom while fading out
      dots[i] && dots[i].classList.remove("on");
      i = (n + slides.length) % slides.length;
      void slides[i].offsetWidth;
      slides[i].classList.add("on"); dots[i] && dots[i].classList.add("on");
    };
    const start = () => { clearInterval(timer); timer = setInterval(() => show(i + 1), 7000); };
    dots.forEach((d, n) => d.addEventListener("click", () => { show(n); start(); }));
    if (slides.length > 1) start();
    // pause the slideshow when the tab is hidden (avoids a burst of transitions when coming back)
    document.addEventListener("visibilitychange", () => (document.hidden ? clearInterval(timer) : slides.length > 1 && start()));
  }

  // ----------------------------------------- live clocks: Casablanca & Beijing
  // Fixed offsets instead of the browser's time-zone data, which is wrong for Morocco on
  // some computers: Morocco = UTC+1, except during Ramadan (UTC+0); Beijing = UTC+8.
  const RAMADAN = [["2026-02-15", "2026-03-22"], ["2027-02-07", "2027-03-14"], ["2028-01-23", "2028-03-05"],
                   ["2029-01-14", "2029-02-18"], ["2029-12-30", "2030-02-10"], ["2030-12-22", "2031-01-26"]];
  const offsetMin = (tz, now) => {
    if (tz === "Asia/Shanghai") return 480;
    const day = now.toISOString().slice(0, 10);
    return RAMADAN.some(([a, b]) => day >= a && day < b) ? 0 : 60;
  };
  const clocks = $$("[data-clock]");
  if (clocks.length) {
    const pad = (n) => String(n).padStart(2, "0");
    const tick = () => clocks.forEach((c) => {
      const now = new Date(), off = offsetMin(c.dataset.clock, now);
      const local = new Date(now.getTime() + off * 60000);          // read with UTC getters
      const h = local.getUTCHours(), m = local.getUTCMinutes(), s = local.getUTCSeconds();
      $("[data-time]", c).textContent = `${pad(h)}:${pad(m)}`;
      $("[data-date]", c).textContent = new Intl.DateTimeFormat(c.dataset.locale || "en-GB", { timeZone: "UTC", weekday: "long", day: "numeric", month: "long" }).format(local)
        + ` · GMT+${off / 60}`;
      // angles keep growing during the day, so a hand never spins backwards at :00
      const daySec = h * 3600 + m * 60 + s;
      $(".h", c).style.transform = `rotate(${daySec / 120}deg)`;
      $(".m", c).style.transform = `rotate(${daySec / 10}deg)`;
      $(".s", c).style.transform = `rotate(${daySec * 6}deg)`;
    });
    tick(); setInterval(tick, 1000);
  }

  // ------------------------------------------------------- count-up numbers
  $$("[data-count]").forEach((el) => {
    const target = +el.dataset.count; if (reduce || !target) return;
    let started = false;
    const run = () => {
      if (started) return; started = true;
      const t0 = performance.now();
      const step = (t) => { const k = Math.min(1, (t - t0) / 1200); el.textContent = Math.round(target * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    };
    new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { run(); o.disconnect(); } }).observe(el);
  });

  // ---------------------------- stay cards: skeleton + next photo on hover
  $$("[data-photos]").forEach((media) => {
    const imgs = $$("img", media), dots = $$(".photo-dots i", media);
    const first = imgs[0];
    const done = () => media.classList.add("loaded");
    if (first) { first.complete ? done() : first.addEventListener("load", done); }
    let k = 0, t;
    const go = (n) => { imgs[k].classList.remove("on"); dots[k] && dots[k].classList.remove("on"); k = n % imgs.length; imgs[k].classList.add("on"); dots[k] && dots[k].classList.add("on"); };
    const card = media.closest(".stay") || media;
    card.addEventListener("mouseenter", () => { if (imgs.length < 2) return; go(k + 1); t = setInterval(() => go(k + 1), 1400); });
    card.addEventListener("mouseleave", () => { clearInterval(t); go(0); });
  });

  // ------------------------------------------------ wishlist & collections
  const KEY = "marhaba-wishlist";
  const modal = $("[data-wl-modal]");
  const defName = modal ? modal.dataset.defaultName : "Favourites";
  const load = () => store.get(KEY, { collections: [] });
  const save = (d) => { store.set(KEY, d); refresh(); };
  const allIds = (d) => new Set(d.collections.flatMap((c) => c.items));
  const refresh = () => {
    const d = load(), ids = allIds(d);
    $$("[data-heart]").forEach((h) => h.classList.toggle("on", ids.has(+h.dataset.heart)));
    $$("[data-wl-count]").forEach((c) => { c.textContent = ids.size; c.hidden = !ids.size; });
  };
  let current = null;
  const renderCols = () => {
    const d = load(), box = $("[data-wl-cols]", modal);
    box.innerHTML = "";
    d.collections.forEach((c) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "wl-col" + (c.items.includes(current.id) ? " in" : "");
      b.innerHTML = `<span class="thumb">${c.cover ? `<img src="${c.cover}" alt="">` : ""}</span><span><strong></strong><br><small>${c.items.length} ♥</small></span><span style="margin-inline-start:auto;font-size:1.2rem">${c.items.includes(current.id) ? "✓" : "+"}</span>`;
      b.querySelector("strong").textContent = c.name;
      b.addEventListener("click", () => {
        const dd = load(), cc = dd.collections.find((x) => x.id === c.id);
        if (cc.items.includes(current.id)) cc.items = cc.items.filter((x) => x !== current.id);
        else { cc.items.push(current.id); cc.cover = cc.cover || current.photo; }
        save(dd); renderCols();
      });
      box.appendChild(b);
    });
  };
  const open = (heart) => {
    current = { id: +heart.dataset.heart, photo: heart.dataset.photo };
    const d = load();
    if (!d.collections.length) d.collections.push({ id: Date.now(), name: defName, items: [], cover: null });
    if (!allIds(d).has(current.id)) { d.collections[0].items.push(current.id); d.collections[0].cover = d.collections[0].cover || current.photo; heart.classList.add("pop"); setTimeout(() => heart.classList.remove("pop"), 500); }
    save(d); renderCols();
    modal.classList.add("open"); modal.setAttribute("aria-hidden", "false");
  };
  const close = () => { modal.classList.remove("open"); modal.setAttribute("aria-hidden", "true"); };
  if (modal) {
    document.addEventListener("click", (e) => {
      const h = e.target.closest("[data-heart]");
      if (h) { e.preventDefault(); e.stopPropagation(); open(h); }
    });
    $("[data-wl-close]", modal).addEventListener("click", close);
    modal.addEventListener("click", (e) => { if (e.target === modal) close(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
    $("[data-wl-new]", modal).addEventListener("submit", (e) => {
      e.preventDefault();
      const name = e.target.name.value.trim(); if (!name) return;
      const d = load();
      d.collections.push({ id: Date.now(), name, items: [current.id], cover: current.photo });
      save(d); e.target.reset(); renderCols();
    });
    refresh();
  }

  // ------------------------------------------------------ wishlist page
  const page = $("[data-wishlist-page]");
  if (page && modal) {
    const grid = $("[data-wl-grid]", page), cols = $("[data-wl-collections]", page), empty = $("[data-wl-empty]", page);
    let selected = null, riads = [];
    const card = (r) => `
      <article class="stay in">
        <div class="stay-media loaded"><img class="on" src="${r.photos[0]}" alt="">
          ${r.favorite ? `<span class="fav-label">★ ${page.dataset.favLabel}</span>` : ""}
          <button class="heart on" type="button" data-heart="${r.id}" data-photo="${r.photos[0]}" aria-label="♥"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 20s-7.5-4.6-9.2-9.3C1.6 7.2 3.9 4 7.3 4c2 0 3.6 1.1 4.7 2.7C13.1 5.1 14.7 4 16.7 4c3.4 0 5.7 3.2 4.5 6.7C19.5 15.4 12 20 12 20z"/></svg></button>
          <span class="stay-loc">${r.city} · ${"★".repeat(r.stars)}</span></div>
        <div class="stay-body"><div class="stay-top"><h3></h3>${r.rating.avg ? `<span class="score">★ ${r.rating.avg.toFixed(1)} <small>(${r.rating.count})</small></span>` : ""}</div>
          <div class="price-box"><div class="night">${Math.round(r.price).toLocaleString()} <small>MAD</small></div>
          <a class="btn btn-view btn-sm" href="${r.url}">${page.dataset.viewLabel} →</a></div></div>
      </article>`;
    const draw = () => {
      const d = load();
      if (!d.collections.length || !allIds(d).size) { empty.hidden = false; cols.innerHTML = ""; grid.innerHTML = ""; return; }
      empty.hidden = true;
      if (!selected || !d.collections.find((c) => c.id === selected)) selected = d.collections[0].id;
      cols.innerHTML = "";
      d.collections.forEach((c) => {
        const el = document.createElement("div");
        el.className = "collection" + (c.id === selected ? " on" : "");
        const pics = c.items.slice(0, 3).map((id) => (riads.find((r) => r.id === id) || {}).photos?.[0]).filter(Boolean);
        el.innerHTML = `<div class="mosaic">${pics.map((p) => `<img src="${p}" alt="">`).join("")}</div><div class="c-body"><strong style="font-family:var(--font-display);font-size:1.25rem;color:var(--heading)"></strong><br><small class="muted">${c.items.length} riads</small></div>`;
        el.querySelector("strong").textContent = c.name;
        el.addEventListener("click", () => { selected = c.id; draw(); });
        cols.appendChild(el);
      });
      const col = d.collections.find((c) => c.id === selected);
      grid.innerHTML = col.items.map((id) => riads.find((r) => r.id === id)).filter(Boolean).map(card).join("");
      $$("h3", grid).forEach((h, n) => (h.textContent = riads.find((r) => r.id === col.items[n])?.name || ""));
    };
    fetch(modal.dataset.api).then((r) => r.json()).then((data) => {
      riads = data;
      setTimeout(draw, 350); // let the skeleton show briefly
    });
    window.addEventListener("storage", draw);
    document.addEventListener("click", () => setTimeout(draw, 0));
  }

  // -------------------------------------------------------------- the map
  const mapList = $("[data-map-list]");
  if (mapList) {
    const title = $("[data-map-title]"), allTitle = title.textContent;
    const markers = $$(".marker");
    const filter = (cityId, name) => {
      markers.forEach((m) => m.classList.toggle("on", m.dataset.city === cityId));
      $$(".mini", mapList).forEach((a) => { a.style.display = !cityId || a.dataset.city === cityId ? "" : "none"; });
      title.textContent = name || allTitle;
      mapList.scrollTop = 0;
    };
    markers.forEach((m) => {
      const name = m.getAttribute("aria-label");
      m.addEventListener("click", () => filter(m.dataset.city, name));
      m.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); filter(m.dataset.city, name); } });
    });
    $("[data-map-reset]").addEventListener("click", () => filter(null));
    window.__mapFilter = filter;
  }


  // ------------------------------------------------ Leaflet loader (shared)
  const CSS = ["https://cdn.staticfile.net/leaflet/1.9.4/leaflet.min.css", "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", "https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css"];
  const JS = ["https://cdn.staticfile.net/leaflet/1.9.4/leaflet.min.js", "https://cdn.bootcdn.net/ajax/libs/leaflet/1.9.4/leaflet.min.js", "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js", "https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js"];
  const loadCSS = (i = 0) => { if (i >= CSS.length) return; const l = document.createElement("link"); l.rel = "stylesheet"; l.href = CSS[i]; l.onerror = () => loadCSS(i + 1); document.head.appendChild(l); };
  const loadJS = (i = 0) => new Promise((ok, fail) => {
    if (i >= JS.length) return fail();
    const sc = document.createElement("script"); sc.src = JS[i];
    const timer = setTimeout(() => { sc.remove(); loadJS(i + 1).then(ok, fail); }, 4000);
    sc.onload = () => { clearTimeout(timer); window.L ? ok() : loadJS(i + 1).then(ok, fail); };
    sc.onerror = () => { clearTimeout(timer); loadJS(i + 1).then(ok, fail); };
    document.head.appendChild(sc);
  });
  let leafletPromise = null;
  window.__loadLeaflet = () => { if (window.L) return Promise.resolve(); if (!leafletPromise) { loadCSS(); leafletPromise = loadJS(); } return leafletPromise; };

  // Tile providers that work without an API key, tried in order. If one gives errors or
  // nothing within 6 s, the next one is used. AutoNavi (高德) is the fallback for mainland China.
  const TILE_SETS = {
    map: [
      ["https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap contributors" }],
      ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}", { maxZoom: 19, attribution: "Tiles &copy; Esri" }],
      ["https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}", { subdomains: "1234", maxZoom: 18, attribution: "&copy; AutoNavi 高德地图" }],
    ],
    dark: [
      ["https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}", { maxZoom: 16, attribution: "Tiles &copy; Esri" }],
      ["https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap contributors" }],
      ["https://webrd0{s}.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=8&x={x}&y={y}&z={z}", { subdomains: "1234", maxZoom: 18, attribution: "&copy; AutoNavi 高德地图" }],
    ],
    sat: [
      ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", { maxZoom: 18, attribution: "Imagery &copy; Esri" }],
      ["https://webst0{s}.is.autonavi.com/appmaptile?style=6&x={x}&y={y}&z={z}", { subdomains: "1234", maxZoom: 18, attribution: "&copy; AutoNavi 高德地图" }],
    ],
  };
  window.__tiles = (map, onLive) => {
    let layer = null, run = 0;
    const use = (kind, idx = 0) => {
      const list = TILE_SETS[kind];
      if (idx >= list.length) return;
      const me = ++run;
      if (layer) map.removeLayer(layer);
      layer = L.tileLayer(list[idx][0], list[idx][1]).addTo(map);
      let loaded = 0, errors = 0;
      const next = () => { if (me === run) use(kind, idx + 1); };
      const timer = setTimeout(() => { if (!loaded) next(); }, 6000);
      layer.on("tileload", () => { if (!loaded++) { clearTimeout(timer); onLive && onLive(); } });
      layer.on("tileerror", () => { if (++errors >= 4 && !loaded) { clearTimeout(timer); next(); } });
    };
    return { use };
  };

  // -------------------------------------------- real map: Leaflet + live tiles
  // Leaflet is loaded from a Chinese CDN first, then international CDNs.
  // Tiles: OpenStreetMap / Esri, and AutoNavi (Amap, 高德地图) which works in mainland China.
  // Without internet the drawn SVG map above stays visible.
  const card = $("[data-map-card]");
  if (card) {
    const points = JSON.parse($("[data-map-points]", card).textContent);
    const dark = () => document.documentElement.getAttribute("data-theme") === "dark";
    const start = () => {
      const host = $("[data-leaflet]", card);
      const map = L.map(host, { zoomControl: true, scrollWheelZoom: false, attributionControl: true })
        .setView([31.9, -6.4], 6);
      let kind = "map";
      const tiles = window.__tiles(map, () => { card.classList.add("live"); map.invalidateSize(); });
      const useProvider = (k) => tiles.use(k === "sat" ? "sat" : dark() ? "dark" : "map");
      useProvider(kind);
      if (window.ResizeObserver) new ResizeObserver(() => map.invalidateSize()).observe(host);
      const bounds = [];
      const markers = {};
      const cityLayer = L.layerGroup().addTo(map), riadLayer = L.layerGroup();
      const fmt = (v) => `<span class="money" data-mad="${v}">${Math.round(v).toLocaleString()} MAD</span>`;
      points.cities.forEach((p) => {
        const html = `<span class="pp">${p.name}${p.price ? ` · <b>${fmt(p.price)}</b>` : ""}</span>`;
        const m = L.marker([p.lat, p.lon], { icon: L.divIcon({ className: "price-pin", html, iconSize: [0, 0] }), riseOnHover: true }).addTo(cityLayer);
        m.on("click", () => {
          map.flyTo([p.lat, p.lon], 14, { duration: 1.4 });
          if (window.__mapFilter) window.__mapFilter(String(p.id), p.name);
        });
        markers[p.id] = m; bounds.push([p.lat, p.lon]);
      });
      points.riads.forEach((r) => {
        const html = `<span class="pp pp-riad">${fmt(r.price)}</span>`;
        const m = L.marker([r.lat, r.lon], { icon: L.divIcon({ className: "price-pin", html, iconSize: [0, 0] }), riseOnHover: true }).addTo(riadLayer);
        m.bindPopup(`<a class="map-pop" href="${r.url}"><img src="${r.photo}" alt=""><strong></strong><span>${"★".repeat(r.stars)} · ${fmt(r.price)}</span></a>`, { maxWidth: 240, minWidth: 220 });
        m.on("popupopen", (e) => { e.popup.getElement().querySelector("strong").textContent = r.name; window.__applyCurrency && window.__applyCurrency(); });
      });
      const swap = () => {
        const close = map.getZoom() >= 11;
        if (close && map.hasLayer(cityLayer)) { map.removeLayer(cityLayer); riadLayer.addTo(map); }
        if (!close && map.hasLayer(riadLayer)) { map.removeLayer(riadLayer); cityLayer.addTo(map); }
        window.__applyCurrency && window.__applyCurrency();
      };
      map.on("zoomend", swap);
      const fit = () => bounds.length && map.fitBounds(bounds, { padding: [70, 70] });
      fit(); setTimeout(() => { map.invalidateSize(); fit(); }, 300);
      $$("[data-map-switch] button", card).forEach((b) => b.addEventListener("click", () => {
        $$("[data-map-switch] button", card).forEach((x) => x.classList.toggle("on", x === b));
        kind = b.dataset.layer; useProvider(kind);
      }));
      $("[data-map-reset]")?.addEventListener("click", () => map.fitBounds(bounds, { padding: [70, 70] }));
      $$("[data-theme-toggle]").forEach((b) => b.addEventListener("click", () => kind === "map" && setTimeout(() => useProvider("map"), 50)));
      card.addEventListener("mouseenter", () => map.scrollWheelZoom.enable());
      card.addEventListener("mouseleave", () => map.scrollWheelZoom.disable());
    };
    // load only when the map section comes near the screen
    new IntersectionObserver((e, o) => {
      if (!e[0].isIntersecting) return;
      o.disconnect(); window.__loadLeaflet().then(start, () => {});
    }, { rootMargin: "400px" }).observe(card);
  }
})();

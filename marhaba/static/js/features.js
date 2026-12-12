/* Marhaba v3 — gallery lightbox, availability calendar, weather, riad mini-map,
   tourist ↔ guide chat and live admin notifications. */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const csrf = () => ($('input[name="csrf_token"]') || {}).value || "";
  const esc = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // =============================================== full-screen photo lightbox
  const lb = $("[data-lightbox]");
  if (lb) {
    const img = $("[data-lb-img]", lb), stage = $("[data-lb-stage]", lb), count = $("[data-lb-count]", lb), thumbs = $("[data-lb-thumbs]", lb);
    let list = [], i = 0, scale = 1, tx = 0, ty = 0;
    const apply = () => { img.style.transform = `translate(${tx}px, ${ty}px) scale(${scale})`; lb.classList.toggle("zoomed", scale > 1); };
    const reset = () => { scale = 1; tx = ty = 0; apply(); };
    const show = (n) => {
      i = (n + list.length) % list.length; reset();
      img.classList.remove("in"); img.src = list[i]; requestAnimationFrame(() => img.classList.add("in"));
      count.textContent = `${i + 1} / ${list.length}`;
      $$("button", thumbs).forEach((b, k) => b.classList.toggle("on", k === i));
      lb.classList.toggle("single", list.length < 2);
    };
    const open = (urls, start) => {
      list = urls; thumbs.innerHTML = urls.map((u, k) => `<button type="button" data-k="${k}"><img src="${u}" alt=""></button>`).join("");
      lb.classList.add("open"); lb.setAttribute("aria-hidden", "false"); document.body.style.overflow = "hidden"; show(start || 0);
    };
    const close = () => { lb.classList.remove("open"); lb.setAttribute("aria-hidden", "true"); document.body.style.overflow = ""; };
    window.__openLightbox = open;
    $("[data-lb-close]", lb).addEventListener("click", close);
    $("[data-lb-prev]", lb).addEventListener("click", () => show(i - 1));
    $("[data-lb-next]", lb).addEventListener("click", () => show(i + 1));
    thumbs.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) show(+b.dataset.k); });
    document.addEventListener("keydown", (e) => {
      if (!lb.classList.contains("open")) return;
      if (e.key === "Escape") close(); if (e.key === "ArrowRight") show(i + 1); if (e.key === "ArrowLeft") show(i - 1);
    });
    // zoom: double click / wheel, drag to pan when zoomed
    img.addEventListener("dblclick", (e) => { scale = scale > 1 ? 1 : 2.4; if (scale === 1) tx = ty = 0; apply(); e.preventDefault(); });
    stage.addEventListener("wheel", (e) => { e.preventDefault(); scale = Math.min(4, Math.max(1, scale * (e.deltaY < 0 ? 1.15 : .87))); if (scale === 1) tx = ty = 0; apply(); }, { passive: false });
    // swipe (touch / pen / mouse) to change photo, drag to pan
    let sx = 0, sy = 0, down = false, moved = false;
    stage.addEventListener("pointerdown", (e) => { down = true; moved = false; sx = e.clientX; sy = e.clientY; stage.setPointerCapture(e.pointerId); });
    stage.addEventListener("pointermove", (e) => {
      if (!down) return;
      const dx = e.clientX - sx, dy = e.clientY - sy;
      if (Math.abs(dx) + Math.abs(dy) > 4) moved = true;
      if (scale > 1) { tx += dx; ty += dy; sx = e.clientX; sy = e.clientY; apply(); }
      else img.style.transform = `translateX(${dx}px)`;
    });
    stage.addEventListener("pointerup", (e) => {
      if (!down) return; down = false;
      const dx = e.clientX - sx;
      if (scale === 1) { if (dx < -60) show(i + 1); else if (dx > 60) show(i - 1); else apply(); }
      if (!moved && e.target === stage) close();
    });
    // riad gallery
    const gal = $("[data-gallery]");
    if (gal) {
      const base = gal.dataset.static;
      const urls = JSON.parse(gal.dataset.gallery).map((p) => base + p);
      $$("[data-open]", gal).forEach((b) => b.addEventListener("click", () => open(urls, +b.dataset.open)));
    }
    // review photos
    document.addEventListener("click", (e) => {
      const b = e.target.closest("[data-zoom-src]");
      if (!b) return;
      const group = $$("[data-zoom-src]", b.parentElement).map((x) => x.dataset.zoomSrc);
      open(group, group.indexOf(b.dataset.zoomSrc));
    });
  }
  // max 3 files for review photos
  $$("input[data-max-files]").forEach((inp) => inp.addEventListener("change", () => {
    const max = +inp.dataset.maxFiles;
    if (inp.files.length > max) { const dt = new DataTransfer(); Array.from(inp.files).slice(0, max).forEach((f) => dt.items.add(f)); inp.files = dt.files; }
  }));

  // ================================================== availability calendar
  const cal = $("[data-calendar]");
  if (cal) {
    const form = $("form[data-quote-url]");
    const ciInp = form && $("input[name=check_in]", form), coInp = form && $("input[name=check_out]", form), roomSel = form && $("[data-room-select]", form);
    const wd = cal.dataset.weekdays.split(","), loc = cal.dataset.locale;
    const box = $("[data-cal-months]", cal);
    let room = +($(".cal-room.on", cal) || {}).dataset?.room || (roomSel && +roomSel.value);
    let start = new Date(); start.setDate(1);
    let pickA = null;
    const ym = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
    const fetchMonth = (d) => fetch(`${cal.dataset.api}?room_id=${room}&month=${ym(d)}`).then((r) => r.json());
    const inRange = (iso) => ciInp && ciInp.value && coInp.value && iso >= ciInp.value && iso < coInp.value;
    const render = async () => {
      const d2 = new Date(start); d2.setMonth(d2.getMonth() + 1);
      box.classList.add("loading");
      const months = await Promise.all([fetchMonth(start), fetchMonth(d2)]);
      box.classList.remove("loading");
      box.innerHTML = months.map((m) => {
        const title = new Date(m.year, m.month - 1, 1).toLocaleDateString(loc, { month: "long", year: "numeric" });
        const blanks = Array(m.first_weekday).fill('<span class="cal-day blank"></span>').join("");
        const days = m.days.map((d) => {
          const cls = ["cal-day", d.past && "past", d.booked && "booked", d.weekend && "weekend", inRange(d.date) && "sel",
                       ciInp && d.date === ciInp.value && "sel-start", pickA === d.date && "pick"].filter(Boolean).join(" ");
          const dis = d.past || d.booked;
          return `<button type="button" class="${cls}" data-date="${d.date}" ${dis ? "disabled" : ""}><b>${d.day}</b><small>${dis ? "" : `<span class="money" data-mad="${d.price}">${d.price}</span>`}</small></button>`;
        }).join("");
        return `<div class="cal-month"><h4>${title}</h4><div class="cal-grid">${wd.map((w) => `<span class="cal-wd">${w}</span>`).join("")}${blanks}${days}</div></div>`;
      }).join("");
      window.__applyCurrency && window.__applyCurrency();
    };
    box.addEventListener("click", (e) => {
      const b = e.target.closest("button[data-date]");
      if (!b || !form) return;
      const iso = b.dataset.date;
      if (!pickA || iso <= pickA) { pickA = iso; ciInp.value = iso; coInp.value = ""; }
      else { ciInp.value = pickA; coInp.value = iso; pickA = null; form.dispatchEvent(new Event("change", { bubbles: true })); form.scrollIntoView({ behavior: "smooth", block: "center" }); }
      render();
    });
    $$(".cal-room", cal).forEach((b) => b.addEventListener("click", () => {
      $$(".cal-room", cal).forEach((x) => x.classList.toggle("on", x === b));
      room = +b.dataset.room; if (roomSel) { roomSel.value = room; form.dispatchEvent(new Event("change", { bubbles: true })); }
      render();
    }));
    roomSel && roomSel.addEventListener("change", () => {
      room = +roomSel.value; $$(".cal-room", cal).forEach((x) => x.classList.toggle("on", +x.dataset.room === room)); render();
    });
    $("[data-cal-prev]", cal).addEventListener("click", () => { const now = new Date(); now.setDate(1); if (start > now) { start.setMonth(start.getMonth() - 1); render(); } });
    $("[data-cal-next]", cal).addEventListener("click", () => { start.setMonth(start.getMonth() + 1); render(); });
    if (ciInp && ciInp.value) { const d = new Date(ciInp.value); start = new Date(d.getFullYear(), d.getMonth(), 1); }
    render();
  }

  // ======================================================= weather (Open-Meteo)
  const w = $("[data-weather]");
  if (w && w.dataset.lat) {
    const ICON = (c) => c === 0 ? "☀️" : c <= 2 ? "🌤️" : c === 3 ? "☁️" : c <= 48 ? "🌫️" : c <= 67 ? "🌧️" : c <= 77 ? "🌨️" : c <= 82 ? "🌦️" : "⛈️";
    const TEXT = (c) => c === 0 ? "Clear sky" : c <= 2 ? "Partly cloudy" : c === 3 ? "Cloudy" : c <= 48 ? "Fog" : c <= 67 ? "Rain" : c <= 77 ? "Snow" : c <= 82 ? "Showers" : "Storm";
    const url = `https://api.open-meteo.com/v1/forecast?latitude=${w.dataset.lat}&longitude=${w.dataset.lng}&current=temperature_2m,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=Africa%2FCasablanca&forecast_days=5`;
    const ctl = new AbortController(); setTimeout(() => ctl.abort(), 6000);
    fetch(url, { signal: ctl.signal }).then((r) => r.json()).then((d) => {
      const c = d.current;
      $(".w-now", w).innerHTML = `<span class="w-icon">${ICON(c.weather_code)}</span><div><div class="w-temp">${Math.round(c.temperature_2m)}°C</div><div class="w-desc muted">${TEXT(c.weather_code)} · 💨 ${Math.round(c.wind_speed_10m)} km/h</div></div>`;
      $("[data-w-days]", w).innerHTML = d.daily.time.map((t, k) => `<div class="w-day"><span>${new Date(t).toLocaleDateString(w.dataset.locale, { weekday: "short" })}</span><b>${ICON(d.daily.weather_code[k])}</b><span>${Math.round(d.daily.temperature_2m_max[k])}° <small>${Math.round(d.daily.temperature_2m_min[k])}°</small></span></div>`).join("");
    }).catch(() => { $(".w-now", w).innerHTML = `<span class="w-icon">🌤️</span><div class="w-desc muted">${esc(w.dataset.off)}</div>`; });
  }

  // ========================================================= riad mini map
  const mm = $("[data-mini-map]");
  if (mm && mm.dataset.lat && window.__loadLeaflet) {
    new IntersectionObserver((e, o) => {
      if (!e[0].isIntersecting) return; o.disconnect();
      window.__loadLeaflet().then(() => {
        const ll = [+mm.dataset.lat, +mm.dataset.lng];
        const map = L.map(mm, { scrollWheelZoom: false }).setView(ll, 16);
        window.__tiles(map, () => { mm.classList.add("live"); map.invalidateSize(); }).use("map");
        setTimeout(() => map.invalidateSize(), 300);
        L.marker(ll, { icon: L.divIcon({ className: "price-pin", html: `<span class="pp">⌂ ${esc(mm.dataset.name)}</span>`, iconSize: [0, 0] }) }).addTo(map);
      }, () => {});
    }, { rootMargin: "300px" }).observe(mm);
  }

  // ====================================================== tourist ↔ guide chat
  const chat = $("[data-chat]");
  if (chat) {
    const log = $("[data-chat-log]", chat), form = $("[data-chat-form]", chat);
    let last = 0, first = true;
    const add = (msgs) => {
      if (first) { log.innerHTML = ""; first = false; }
      msgs.forEach((m) => {
        last = Math.max(last, m.id);
        const el = document.createElement("div");
        el.className = "bubble " + (m.mine ? "mine" : "theirs");
        el.innerHTML = `<div class="b-meta">${esc(m.name)}${m.role === "guide" ? " · 🧭" : ""} · ${esc(m.at)}</div><div class="b-body"></div>`;
        el.querySelector(".b-body").textContent = m.body;
        log.appendChild(el);
      });
      if (!log.children.length) log.innerHTML = `<p class="muted chat-empty">${esc(chat.dataset.empty)}</p>`;
      if (msgs.length) log.scrollTop = log.scrollHeight;
    };
    const poll = () => fetch(`${chat.dataset.api}?after=${last}`, { headers: { "X-Requested-With": "fetch" } })
      .then((r) => r.json()).then((d) => d.ok && add(d.messages)).catch(() => {});
    poll(); setInterval(poll, 4000);
    form && form.addEventListener("submit", (e) => {
      e.preventDefault();
      const body = new FormData(form);
      fetch(`${chat.dataset.api}?after=${last}`, { method: "POST", body, headers: { "X-CSRF-Token": csrf() } })
        .then((r) => r.json()).then((d) => { if (d.ok) { add(d.messages); form.reset(); } else alert(d.error); });
    });
    if (location.hash === "#chat") chat.scrollIntoView({ behavior: "smooth" });
  }

  // ============================================= admin: live notifications
  const toasts = $("[data-toasts]");
  if (toasts) {
    const labels = JSON.parse(toasts.dataset.labels), links = JSON.parse(toasts.dataset.links);
    const bellCount = $("[data-bell-count]");
    let since = (() => { try { return localStorage.getItem("marhaba-notif-since"); } catch (_) { return null; } })();
    let unseen = 0;
    const toast = (ev) => {
      const t = document.createElement("a");
      t.className = "toast toast-" + ev.type;
      t.href = (links[ev.type] || "#").replace(/\/0(?=$|[/?#])/, "/" + ev.id);
      const amount = ev.amount ? ` · ${Math.round(ev.amount).toLocaleString("en")} MAD` : "";
      t.innerHTML = `<span class="t-dot"></span><span><strong>${esc(labels[ev.type] || ev.type)}</strong><br><span></span></span><button type="button" aria-label="close">×</button>`;
      t.querySelector("strong").textContent = `${labels[ev.type] || ev.type} ${labels.from || "from"} ${ev.who}`;
      t.querySelector("span span").textContent = `${ev.item}${amount}`;
      t.querySelector("button").addEventListener("click", (e) => { e.preventDefault(); t.remove(); });
      toasts.appendChild(t);
      requestAnimationFrame(() => t.classList.add("in"));
      setTimeout(() => { t.classList.remove("in"); setTimeout(() => t.remove(), 400); }, 9000);
      unseen++; bellCount.textContent = unseen; bellCount.hidden = false;
    };
    const poll = () => fetch(`${toasts.dataset.api}${since ? `?since=${encodeURIComponent(since)}` : ""}`)
      .then((r) => r.json()).then((d) => {
        if (since) d.events.slice(-5).forEach(toast);
        since = d.now; try { localStorage.setItem("marhaba-notif-since", since); } catch (_) {}
      }).catch(() => {});
    poll(); setInterval(poll, 8000);
    $("[data-bell]")?.addEventListener("click", () => { unseen = 0; bellCount.hidden = true; });
  }
})();

/* Marhaba — small progressive-enhancement scripts (no framework needed). */
(function () {
  "use strict";
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  const today = new Date();
  const tomorrow = new Date(Date.now() + 86400000);

  // ---- flash messages: close button + auto-hide
  $$("[data-flash]").forEach((el) => {
    const close = () => { el.style.opacity = "0"; setTimeout(() => el.remove(), 250); };
    $("[data-close]", el)?.addEventListener("click", close);
    setTimeout(close, 6000);
  });

  // ---- mobile navigation
  $("[data-toggle-nav]")?.addEventListener("click", () => $("#nav-links")?.classList.toggle("open"));

  // ---- close dropdown menus when clicking outside
  document.addEventListener("click", (e) => {
    $$("details.menu[open]").forEach((d) => { if (!d.contains(e.target)) d.removeAttribute("open"); });
  });

  // ---- confirmation before destructive actions
  $$("form[data-confirm]").forEach((f) => f.addEventListener("submit", (e) => {
    if (!window.confirm(f.dataset.confirm)) e.preventDefault();
  }));

  // ---- date inputs: no past dates; check-out follows check-in
  $$("input[data-min-today]").forEach((i) => (i.min = iso(today)));
  $$("input[data-min-tomorrow]").forEach((i) => (i.min = iso(tomorrow)));
  $$("[data-date-pair]").forEach((form) => {
    const ci = $("input[name=check_in]", form), co = $("input[name=check_out]", form);
    if (!ci || !co) return;
    ci.addEventListener("change", () => {
      if (!ci.value) return;
      const next = new Date(ci.value); next.setDate(next.getDate() + 1);
      co.min = iso(next);
      if (!co.value || co.value <= ci.value) co.value = iso(next);
      co.dispatchEvent(new Event("change", { bubbles: true }));
    });
  });

  // ---- riad page: live price & availability check (AJAX → /api/quote)
  const bookForm = $("form[data-quote-url]");
  if (bookForm) {
    const box = $("[data-quote]", bookForm);
    const select = $("[data-room-select]", bookForm);
    const highlight = () => $$("[data-room-row]").forEach((r) => r.classList.toggle("selected", r.dataset.roomRow === select.value));
    const update = async () => {
      highlight();
      const fd = new FormData(bookForm);
      if (!fd.get("check_in") || !fd.get("check_out")) { box.hidden = true; return; }
      const qs = new URLSearchParams({ room_id: fd.get("room_id"), check_in: fd.get("check_in"),
                                       check_out: fd.get("check_out"), guests: fd.get("guests") });
      try {
        const res = await fetch(bookForm.dataset.quoteUrl + "?" + qs);
        const q = await res.json();
        box.hidden = false;
        box.classList.toggle("err", !q.ok);
        box.innerHTML = q.ok
          ? `<div class="row"><span>${q.price.toLocaleString()} MAD × ${q.nights}</span><span>${q.total.toLocaleString()} MAD</span></div>
             <div class="row total"><span>✓ ${bookForm.dataset.ok}</span><span>${q.total.toLocaleString()} MAD</span></div>
             <div class="row" style="justify-content:flex-end"><span class="price-cny">≈ ¥${q.total_cny.toLocaleString()} CNY</span></div>`
          : `<span>${q.error}</span>`;
      } catch (_) { box.hidden = true; }
    };
    bookForm.addEventListener("change", update);
    $$("[data-pick-room]").forEach((b) => b.addEventListener("click", () => {
      select.value = b.dataset.pickRoom;
      update();
      bookForm.scrollIntoView({ behavior: "smooth", block: "center" });
      $("input[name=check_in]", bookForm).focus();
    }));
    update();
  }

  // ---- guide page: price preview + warn on busy date
  const guideForm = $("form[data-guide-form]");
  if (guideForm) {
    const box = $("[data-guide-quote]", guideForm);
    const busy = (guideForm.dataset.busy || "").split(",").filter(Boolean);
    const base = parseFloat(guideForm.dataset.price), rate = parseFloat(guideForm.dataset.rate);
    const update = () => {
      const people = parseInt($("input[name=people]", guideForm).value || "1", 10);
      const day = $("input[name=tour_date]", guideForm).value;
      const total = Math.round(base * (1 + 0.15 * Math.max(0, people - 4)));
      if (day && busy.includes(day)) {
        box.classList.add("err"); box.innerHTML = "✗ " + day;
      } else {
        box.classList.remove("err");
        box.innerHTML = `<div class="row total"><span>${people} × </span><span>${total.toLocaleString()} MAD</span></div>
                         <div class="row" style="justify-content:flex-end"><span class="price-cny">≈ ¥${Math.round(total * rate).toLocaleString()} CNY</span></div>`;
      }
    };
    guideForm.addEventListener("input", update);
    update();
  }

  // ---- checkout: decorative "scan to pay" grid (clearly marked DEMO, not a real code)
  const qr = $("[data-qr]");
  if (qr) {
    const canvas = $("canvas", qr), ctx = canvas.getContext("2d"), n = canvas.width;
    let seed = 0;
    for (const ch of qr.dataset.seed) seed = (seed * 31 + ch.charCodeAt(0)) >>> 0;
    const rand = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    const colors = { alipay: "#1677FF", wechat: "#07C160", unionpay: "#D7000F", card: "#0E2A52" };
    const draw = (method) => {
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, n, n);
      ctx.fillStyle = colors[method] || "#0E2A52";
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (rand() > 0.55) ctx.fillRect(x, y, 1, 1);
      const finder = (x, y) => {
        ctx.fillStyle = "#fff"; ctx.fillRect(x - 1, y - 1, 9, 9);
        ctx.fillStyle = colors[method] || "#0E2A52"; ctx.fillRect(x, y, 7, 7);
        ctx.fillStyle = "#fff"; ctx.fillRect(x + 1, y + 1, 5, 5);
        ctx.fillStyle = colors[method] || "#0E2A52"; ctx.fillRect(x + 2, y + 2, 3, 3);
      };
      finder(1, 1); finder(n - 8, 1); finder(1, n - 8);
    };
    const form = qr.closest("form");
    const current = () => (form.querySelector("input[name=method]:checked") || {}).value;
    form.addEventListener("change", () => { seed += 7; draw(current()); qr.style.opacity = current() === "card" ? ".35" : "1"; });
    draw(current());
  }

  // ---- admin: image preview before upload
  $$("[data-preview-input]").forEach((input) => input.addEventListener("change", () => {
    const img = input.parentElement.querySelector("[data-preview]");
    if (img && input.files[0]) img.src = URL.createObjectURL(input.files[0]);
  }));
})();

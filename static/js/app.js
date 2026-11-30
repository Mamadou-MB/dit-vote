/* DIT Vote : compte à rebours, barres de résultats, suivi en direct, confirmation du vote */
(function () {
  "use strict";
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));

  function setBars() {
    $$("[data-width]").forEach((el) => { el.style.width = el.dataset.width + "%"; });
    $$("[data-ring]").forEach((el) => {
      const r = parseFloat(el.getAttribute("r")), c = 2 * Math.PI * r, p = parseFloat(el.dataset.ring) / 100;
      el.style.strokeDasharray = c; el.style.strokeDashoffset = c * (1 - Math.min(1, p));
    });
  }
  requestAnimationFrame(() => setTimeout(setBars, 80));

  const cds = $$("[data-countdown]");
  function tick() {
    cds.forEach((el) => {
      let s = Math.max(0, Math.floor((new Date(el.dataset.countdown) - Date.now()) / 1000));
      const d = Math.floor(s / 86400); s %= 86400;
      const v = { d, h: Math.floor(s / 3600), m: Math.floor((s % 3600) / 60), s: s % 60 };
      Object.keys(v).forEach((k) => { const n = el.querySelector("[data-u='" + k + "']"); if (n) n.textContent = String(v[k]).padStart(2, "0"); });
    });
  }
  if (cds.length) { tick(); setInterval(tick, 1000); }

  const live = document.querySelector("[data-suivi-url]");
  if (live) {
    const fr = (x) => String(x).replace(".", ",");
    const maj = document.querySelector("[data-bind='maj']");
    const stamp = () => { if (maj) maj.textContent = new Date().toLocaleTimeString("fr-FR"); };
    stamp();
    async function refresh() {
      try {
        const r = await fetch(live.dataset.suiviUrl, { headers: { Accept: "application/json" }, credentials: "same-origin" });
        if (!r.ok) return;
        const d = await r.json();
        ["inscrits", "votants", "abstention"].forEach((k) => $$("[data-bind='" + k + "']").forEach((el) => { el.textContent = d[k]; }));
        $$("[data-bind='taux']").forEach((el) => { el.textContent = fr(d.taux); });
        $$("[data-ring]").forEach((el) => { el.dataset.ring = d.taux; });
        (d.par_filiere || []).forEach((f) => {
          const row = document.querySelector("[data-filiere='" + CSS.escape(f.nom) + "']");
          if (row) { row.querySelector("[data-width]").dataset.width = f.taux; row.querySelector(".num").innerHTML = "<b>" + f.votants + "</b> sur " + f.inscrits + " (" + fr(f.taux) + " %)"; }
        });
        (d.lignes || []).forEach((l) => {
          const row = document.querySelector("[data-ligne='" + l.cle + "']");
          if (row) { row.querySelector("[data-width]").dataset.width = l.pct; row.querySelector(".num").innerHTML = "<b>" + l.n + "</b> voix (" + fr(l.pct) + " %)"; }
        });
        setBars(); stamp();
        if (d.phase !== live.dataset.phase) location.reload();
      } catch (e) { /* silencieux */ }
    }
    setInterval(refresh, 8000);
  }

  const form = document.querySelector("form[data-confirm-vote]");
  if (form) {
    const dlg = document.getElementById("confirmDialog");
    form.addEventListener("submit", (e) => {
      const chosen = form.querySelector("input[name=choix]:checked");
      if (!chosen) { e.preventDefault(); document.getElementById("noChoice").hidden = false; return; }
      if (dlg && typeof dlg.showModal === "function" && !form.dataset.ok) {
        e.preventDefault();
        document.getElementById("confirmName").textContent = chosen.dataset.label;
        dlg.showModal();
      }
    });
    if (dlg) {
      dlg.querySelector("[data-cancel]").addEventListener("click", () => dlg.close());
      dlg.querySelector("[data-go]").addEventListener("click", () => { form.dataset.ok = "1"; form.submit(); });
    }
  }

  $$("[data-copy]").forEach((b) => b.addEventListener("click", () => {
    if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.copy).then(() => { const t = b.textContent; b.textContent = "Copié"; setTimeout(() => (b.textContent = t), 1500); });
  }));
  $$("[data-confirm]").forEach((f) => f.addEventListener("submit", (e) => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
})();

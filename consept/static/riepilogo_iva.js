// Riepilogo IVA: togliendo la spunta a un documento il riepilogo per aliquota si ricalcola.
(function () {
  "use strict";
  const righe = Array.from(document.querySelectorAll("#fatture-iva tbody tr[data-gruppi]"));
  const tutte = document.getElementById("scegli-tutte");
  const corpo = document.getElementById("somme-iva");
  if (!righe.length || !corpo) return;

  function centesimi(v) {
    const m = String(v).trim().match(/^(-?)(\d+)(?:\.(\d{1,2}))?/);
    if (!m) return 0;
    return (m[1] ? -1 : 1) * (parseInt(m[2], 10) * 100 + parseInt((m[3] || "0").padEnd(2, "0"), 10));
  }
  function euro(c) {
    const neg = c < 0, a = Math.abs(c);
    const intero = String(Math.floor(a / 100)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return (neg ? "-€ " : "€ ") + intero + "," + String(a % 100).padStart(2, "0");
  }
  function cella(testo, num) {
    const td = document.createElement("td");
    if (num) td.className = "num";
    td.textContent = testo;
    return td;
  }

  function aggiorna() {
    const somme = new Map();
    let n = 0, imp = 0, iva = 0;
    righe.forEach(r => {
      const on = r.querySelector("input.scegli").checked;
      r.classList.toggle("scelta", on);
      if (!on) return;
      n++;
      JSON.parse(r.dataset.gruppi).forEach(g => {
        const s = somme.get(g.chiave) || { imp: 0, iva: 0 };
        s.imp += centesimi(g.imponibile);
        s.iva += centesimi(g.imposta);
        somme.set(g.chiave, s);
        imp += centesimi(g.imponibile);
        iva += centesimi(g.imposta);
      });
    });
    corpo.replaceChildren(...Array.from(somme, ([chiave, s]) => {
      const tr = document.createElement("tr");
      tr.append(cella(chiave), cella(euro(s.imp), true), cella(euro(s.iva), true));
      return tr;
    }));
    document.getElementById("tot-imponibile").textContent = euro(imp);
    document.getElementById("tot-iva").textContent = euro(iva);
    document.getElementById("iva-debito").textContent = euro(iva);
    document.getElementById("conta-iva").textContent = n + (n === 1 ? " documento" : " documenti") +
      (n < righe.length ? " su " + righe.length : "");
    tutte.checked = n === righe.length;
    tutte.indeterminate = n > 0 && n < righe.length;
  }

  righe.forEach(r => r.querySelector("input.scegli").addEventListener("change", aggiorna));
  tutte.addEventListener("change", () => {
    righe.forEach(r => { r.querySelector("input.scegli").checked = tutte.checked; });
    aggiorna();
  });
})();

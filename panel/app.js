/* Panel HQ-DevOps (RF-07). Funciona de dos maneras:
   1) servido por la API (FastAPI): lee /api/...;
   2) estático (GitHub Pages o artefacto del pipeline): lee datos/*.json generados por
      scripts/construir_panel.py. Se prueba la API y, si no responde, se usa lo estático. */
"use strict";

const REPO = "https://github.com/pcontreras4/HQ-DevOps-Trabajo-Final-TAIS";
const ADR = {
  "ADR-0001": "0001-algoritmo-hibrido-qaoa.md", "ADR-0002": "0002-modelo-de-interferencia.md",
  "ADR-0003": "0003-escalas-y-politica-de-ejecucion.md", "ADR-0004": "0004-seleccion-de-backend.md",
  "ADR-0005": "0005-mitigacion-de-lectura.md", "ADR-0006": "0006-optimizacion-de-parametros.md",
  "ADR-0007": "0007-deriva-de-transpilacion.md", "ADR-0008": "0008-arquitectura-y-orquestacion.md",
};
const ESTATICO = {
  "/api/trazabilidad": "datos/trazabilidad.json",
  "/api/resultados": "datos/resultados.json",
  "/api/linea-base": "datos/linea_base.json",
  "/api/monitoreo": "datos/monitoreo.json",
};
let modoEstatico = false;
let escala = new URLSearchParams(location.search).get("escala") || "ci";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (x, d = 3) => (x === null || x === undefined ? "—" : Number(x).toLocaleString("es-PE", { minimumFractionDigits: d, maximumFractionDigits: d }));
const pct = (x) => (x === null || x === undefined ? "—" : `${x >= 0 ? "+" : ""}${(100 * x).toLocaleString("es-PE", { maximumFractionDigits: 1 })} %`);

function rutaEstatica(ruta) {
  if (ESTATICO[ruta]) return ESTATICO[ruta];
  let m = ruta.match(/^\/api\/casos\/(\w+)$/); if (m) return `datos/caso_${m[1]}.json`;
  m = ruta.match(/^\/api\/evidencias\/ultima\/(\w+)$/); if (m) return `datos/ultima_${m[1]}.json`;
  return null;
}

async function obtener(ruta) {
  if (!modoEstatico) {
    try {
      const r = await fetch(ruta);
      if (r.ok) return r.json();
      if (r.status === 404 && ruta.includes("/evidencias/")) return null;
    } catch (_) { /* sin API: se pasa a modo estático */ }
    modoEstatico = true;
  }
  const est = rutaEstatica(ruta);
  if (!est) return null;
  const r = await fetch(est);
  return r.ok ? r.json() : null;
}

function estado(ok, textoOk = "Aprobado", textoMal = "Falla") {
  return ok ? `<span class="estado ok">✓ ${textoOk}</span>` : `<span class="estado mal">✕ ${textoMal}</span>`;
}
function estadoEtapa(s) {
  return { ok: '<span class="estado ok">✓ ok</span>', advertencia: '<span class="estado adv">▲ advierte</span>',
    omitida: '<span class="estado omit">— omitida</span>', error: '<span class="estado mal">✕ error</span>' }[s] || esc(s);
}
const TIPO = { clasico: "clásico", cuantico: "cuántico", hibrido: "híbrido" };
const linkAdr = (a) => (ADR[a] ? `<a href="${REPO}/blob/main/docs/adr/${ADR[a]}" target="_blank" rel="noopener">${a}</a>` : esc(a));

/* ---------- Grafo ---------- */
function dibujarGrafo(caso, ev) {
  const svg = document.getElementById("mapa");
  const W = svg.clientWidth || 700, H = svg.clientHeight || 440, m = 36;
  const lats = caso.nodos.map((n) => n.lat), lons = caso.nodos.map((n) => n.lon);
  const latMid = (Math.min(...lats) + Math.max(...lats)) / 2;
  const kx = Math.cos((latMid * Math.PI) / 180); // proyección equirectangular local
  const xs = caso.nodos.map((n) => n.lon * kx), ys = caso.nodos.map((n) => n.lat);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const s = Math.min((W - 2 * m) / (x1 - x0 || 1), (H - 2 * m) / (y1 - y0 || 1));
  const ox = (W - s * (x1 - x0)) / 2, oy = (H - s * (y1 - y0)) / 2;
  const P = caso.nodos.map((n, i) => [ox + s * (xs[i] - x0), H - (oy + s * (ys[i] - y0))]);
  const asign = ev ? ev.resultados.sin_mitigar.mejor_asignacion : null;
  const canal = (i) => (asign ? asign[i] : null);
  const wmax = Math.max(...caso.aristas.map((a) => a.peso));

  let html = "";
  for (const a of caso.aristas) {
    const choque = asign && canal(a.u) === canal(a.v);
    const [p, q] = [P[a.u], P[a.v]];
    const ancho = 1 + 4 * (a.peso / wmax);
    html += `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="${choque ? "var(--critical)" : "var(--text-secondary)"}"
      stroke-opacity="${choque ? 1 : 0.45}" stroke-width="${ancho}" ${choque ? 'stroke-dasharray="6 4"' : ""} stroke-linecap="round"
      data-tip="${esc(`${caso.nodos[a.u].id}–${caso.nodos[a.v].id}: ${fmt(a.distancia_m, 0)} m, peso ${fmt(a.peso)}${choque ? " · INTERFERENCIA" : ""}`)}"/>`;
    // zona de contacto más ancha que la línea, para el tooltip
    html += `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="transparent" stroke-width="14"
      data-tip="${esc(`${caso.nodos[a.u].id}–${caso.nodos[a.v].id}: ${fmt(a.distancia_m, 0)} m, peso ${fmt(a.peso)}${choque ? " · INTERFERENCIA" : ""}`)}"/>`;
  }
  caso.nodos.forEach((n, i) => {
    const c = canal(i);
    const color = c === "1" ? "var(--series-2)" : c === "0" ? "var(--series-1)" : "var(--text-secondary)";
    const [x, y] = P[i];
    const tip = esc(`${n.id} · ${n.referencia}${c ? ` · canal ${c === "0" ? "A" : "B"}` : ""}`);
    // Codificación secundaria: canal A = círculo, canal B = cuadrado (no depende solo del color).
    html += c === "1"
      ? `<rect x="${x - 11}" y="${y - 11}" width="22" height="22" rx="4" fill="${color}" stroke="var(--surface-1)" stroke-width="2" data-tip="${tip}"/>`
      : `<circle cx="${x}" cy="${y}" r="12" fill="${color}" stroke="var(--surface-1)" stroke-width="2" data-tip="${tip}"/>`;
    html += `<text x="${x}" y="${y + 4}" text-anchor="middle" font-size="10" font-weight="700" fill="#fff" pointer-events="none">${c === null ? "" : c === "0" ? "A" : "B"}</text>`;
    html += `<text x="${x}" y="${y - 16}" text-anchor="middle" font-size="11" fill="var(--text-primary)" pointer-events="none">${esc(n.id)}</text>`;
  });
  svg.innerHTML = html;
  document.getElementById("leyenda").innerHTML = `
    <span><svg width="14" height="14"><circle cx="7" cy="7" r="6" fill="var(--series-1)"/></svg> Canal A</span>
    <span><svg width="14" height="14"><rect x="1" y="1" width="12" height="12" rx="2" fill="var(--series-2)"/></svg> Canal B</span>
    <span><svg width="26" height="10"><line x1="1" y1="5" x2="25" y2="5" stroke="var(--critical)" stroke-width="3" stroke-dasharray="6 4"/></svg> Interferencia (mismo canal)</span>
    <span class="sub" style="margin:0">Grosor = potencia interferente relativa</span>`;

  const tip = document.getElementById("tooltip"), fig = svg.parentElement;
  svg.onmousemove = (e) => {
    const t = e.target.getAttribute && e.target.getAttribute("data-tip");
    if (!t) { tip.hidden = true; return; }
    const r = fig.getBoundingClientRect();
    tip.textContent = t; tip.hidden = false;
    tip.style.left = `${Math.min(e.clientX - r.left + 12, r.width - 260)}px`;
    tip.style.top = `${e.clientY - r.top + 12}px`;
  };
  svg.onmouseleave = () => { tip.hidden = true; };
}

/* ---------- Bloques ---------- */
function cabecera(ev) {
  const el = document.getElementById("cabecera");
  if (!ev) { el.innerHTML = `<span class="vacio">Aún no hay evidencias para esta escala. Se generan en el pipeline (${escala === "release" ? "tag v*" : "cada commit"}).</span>`; return; }
  const g = ev.git || {};
  el.innerHTML = `
    <span><b>Evidencia</b> <code>${esc(ev.id)}</code></span>
    <span><b>Fecha</b> ${esc(ev.fecha_utc)}</span>
    <span><b>Modo</b> ${esc(ev.modo)}</span>
    <span><b>Backend</b> ${esc(ev.backend_ejecucion)}</span>
    <span><b>Commit</b> ${g.commit_url ? `<a href="${esc(g.commit_url)}" target="_blank" rel="noopener"><code>${esc((g.sha || "").slice(0, 7))}</code></a>` : `<code>${esc((g.sha || "local").slice(0, 7))}</code>`}</span>
    <span><b>Pipeline</b> ${g.run_url ? `<a href="${esc(g.run_url)}" target="_blank" rel="noopener">ver ejecución</a>` : esc(g.evento || "local")}</span>
    <span><b>Puertas de calidad</b> ${estado(ev.puertas_calidad.aprobado)}</span>`;
}

function kpis(caso, ev) {
  const el = document.getElementById("kpis");
  const ref = caso.referencia_clasica;
  if (!ev) { el.innerHTML = `<div class="kpi"><div class="etq">Interferencia mínima posible (fuerza bruta)</div><div class="valor">${fmt(ref.interferencia_minima)}</div></div>`; return; }
  const r = ev.resultados, sm = r.sin_mitigar, mit = r.mitigado_prob || r.mitigado;
  el.innerHTML = `
    <div class="kpi"><div class="etq">Interferencia de la mejor asignación muestreada</div>
      <div class="valor">${fmt(sm.mejor_interferencia)}</div>
      <div class="etq">mínima posible (fuerza bruta): ${fmt(ref.interferencia_minima)} · ${sm.mejor_es_optimo ? estado(true, "es el óptimo") : `${fmt(100 * sm.mejor_ratio, 2)} % del corte óptimo`}</div></div>
    <div class="kpi"><div class="etq">Approximation ratio esperado ⟨C⟩/C<sub>max</sub></div>
      <div class="valor">${fmt(sm.ratio_esperado)}</div>
      <div class="etq">ideal exacto ${fmt(r.ideal_exacto.ratio_esperado)} · mitigado ${fmt(mit ? mit.ratio_esperado : null)}</div></div>
    <div class="kpi"><div class="etq">Prueba χ² contra el vector de estado</div>
      <div class="valor">${r.chi2 ? `p = ${fmt(r.chi2.p_valor, 3)}` : "—"}</div>
      <div class="etq">${r.chi2 ? `${r.chi2.rechaza_h0 ? "rechaza" : "no rechaza"} H0 (α = ${r.chi2.alfa}) · ${r.chi2.gl} gl` : "solo en simulador ideal (escala CI)"}</div></div>`;
}

function evidenciaEtapa(e, ev) {
  const s = e.salidas || {};
  switch (e.id) {
    case "E1": return `caso <code>${esc(s.ruta)}</code>, SHA-256 <code>${esc((s.sha256 || "").slice(0, 12))}…</code>, ${s.n} nodos, ${s.aristas} aristas`;
    case "E2": return `${s.qubits} qubits, profundidad lógica ${s.profundidad_logica}`;
    case "E3": return `γ = ${(s.gammas || []).map((x) => fmt(x)).join(", ")} · β = ${(s.betas || []).map((x) => fmt(x)).join(", ")} · AR ideal ${fmt(s.ratio_esperado)} · ${s.evaluaciones} evaluaciones`;
    case "E4": { const g = (s.candidatos || []).find((c) => c.backend === s.ganador) || {}; return `elegido <b>${esc(s.ganador)}</b> (ESP ${fmt(g.esp)}) entre ${(s.candidatos || []).length} candidatos`; }
    case "E5": { const mt = s.metricas || {}, d = s.deriva || {}; return `profundidad ${mt.profundidad}, 2q ${mt.compuertas_2q}, ESP ${fmt(mt.esp)} · deriva: <b>${esc(d.veredicto)}</b>${d.peor_variacion !== undefined ? ` (${pct(d.peor_variacion)})` : ""}`; }
    case "E6": { const mt = s.meta || {}; return `${esc(mt.backend)}, ${mt.shots} shots${mt.job_id ? `, trabajo <code>${esc(mt.job_id)}</code>` : ""}${mt.uso_qpu_s != null ? `, QPU ${fmt(mt.uso_qpu_s, 1)} s` : ""}`; }
    case "E7": return e.estado === "omitida" ? esc(e.nota) : `${esc(s.metodo)}, ${s.shots_calibracion} shots de calibración`;
    case "E8": { const r = ev.resultados; const mit = r.mitigado_prob || r.mitigado; return `AR ${fmt(r.sin_mitigar.ratio_esperado)}${mit ? ` → ${fmt(mit.ratio_esperado)} mitigado` : ""}${r.chi2 ? ` · χ² p = ${fmt(r.chi2.p_valor)}` : ""} · ${ev.puertas_calidad.detalle.filter((d) => d.aprobado).length}/${ev.puertas_calidad.detalle.length} puertas`; }
    case "E9": return `<code>${esc(ev.id)}.json</code>`;
    default: return "";
  }
}

function tablaEtapas(traza, ev) {
  const porId = Object.fromEntries((ev ? ev.etapas : []).map((e) => [e.id, e]));
  const filas = traza.map((t) => {
    const e = porId[t.id];
    return `<tr><td><b>${t.id}</b></td><td>${esc(t.nombre)}</td><td>${t.fase_cap4.map(esc).join("<br>")}</td>
      <td>${esc(TIPO[t.tipo] || t.tipo)}</td><td class="nowrap">${t.adr.map(linkAdr).join("<br>")}</td>
      <td>${e ? evidenciaEtapa(e, ev) : '<span class="vacio">sin ejecución</span>'}</td>
      <td>${e ? estadoEtapa(e.estado) : ""}</td><td class="num">${e ? fmt(e.duracion_s, 2) : ""}</td></tr>`;
  }).join("");
  document.getElementById("etapas").innerHTML = `<thead><tr><th>Etapa</th><th>Nombre</th><th>Fase cap. 4</th><th>Tipo</th><th>ADR</th><th>Evidencia</th><th>Estado</th><th class="num">s</th></tr></thead><tbody>${filas}</tbody>`;
}

function tablaSelector(ev) {
  const el = document.getElementById("selector");
  const e4 = ev && ev.etapas.find((e) => e.id === "E4");
  if (!e4) { el.innerHTML = '<tbody><tr><td class="vacio">Sin datos</td></tr></tbody>'; return; }
  const filas = e4.salidas.candidatos.slice().sort((a, b) => a.rango - b.rango).map((c) =>
    `<tr><td class="num">${c.rango}</td><td>${esc(c.backend)}${c.backend === e4.salidas.ganador ? " <b>(elegido)</b>" : ""}</td>
     <td class="num">${c.ancho}</td><td class="num">${c.profundidad}</td><td class="num">${c.compuertas_2q}</td>
     <td class="num">${c.d_max ?? "—"}</td><td class="num">${fmt(c.esp, 4)}</td><td class="num">${c.cola ?? "—"}</td>
     <td>${c.factible ? estado(true, "factible") : estado(false, "", esc(c.motivo_descarte))}</td></tr>`).join("");
  el.innerHTML = `<thead><tr><th class="num">#</th><th>Backend</th><th class="num">Ancho</th><th class="num">Profundidad</th><th class="num">2q</th><th class="num">d_max</th><th class="num">ESP</th><th class="num">Cola</th><th>Factibilidad</th></tr></thead><tbody>${filas}</tbody>`;
}

function tablaResultados(res) {
  const el = document.getElementById("resultados");
  if (!res || !res.length) { el.innerHTML = '<tbody><tr><td class="vacio">Sin evidencias todavía</td></tr></tbody>'; return; }
  const filas = res.map((r) => `<tr><td>${esc(r.escala)}</td><td>${esc(r.backend)}</td><td>${esc(r.modo)}</td>
    <td class="num">${fmt(r.ratio_ideal)}</td><td class="num">${fmt(r.ratio_sin_mitigar)}</td><td class="num">${fmt(r.ratio_mitigado)}</td>
    <td class="num">${fmt(r.mejor_ratio)}</td><td>${r.mejor_es_optimo ? estado(true, "sí") : '<span class="estado omit">no</span>'}</td>
    <td>${r.run_url ? `<a href="${esc(r.run_url)}" target="_blank" rel="noopener"><code>${esc(r.sha)}</code></a>` : `<code>${esc(r.sha || "—")}</code>`}</td>
    <td>${estado(r.aprobado)}</td></tr>`).join("");
  el.innerHTML = `<thead><tr><th>Escala</th><th>Backend</th><th>Modo</th><th class="num">AR ideal</th><th class="num">AR sin mitigar</th><th class="num">AR mitigado</th><th class="num">Mejor muestra / óptimo</th><th>¿Óptimo?</th><th>Commit</th><th>Puertas</th></tr></thead><tbody>${filas}</tbody>`;
}

function tablaDeriva(lb, mon, ev) {
  const el = document.getElementById("deriva");
  const filas = [];
  const e5 = ev && ev.etapas.find((e) => e.id === "E5");
  if (e5) {
    const d = e5.salidas.deriva, m = e5.salidas.metricas;
    filas.push(`<tr><td>Esta ejecución</td><td>${esc(ev.backend_seleccionado)}</td><td class="num">${m.profundidad}</td><td class="num">${m.compuertas_2q}</td>
      <td class="num">${d.linea_base ? d.linea_base.profundidad : "—"}</td><td class="num">${d.linea_base ? d.linea_base.compuertas_2q : "—"}</td>
      <td class="num">${pct(d.peor_variacion)}</td><td>${veredicto(d.veredicto)}</td></tr>`);
  }
  for (const r of (mon || []).slice(-6).reverse()) {
    for (const x of r.resultados) {
      const d = x.deriva, m = x.metricas;
      filas.push(`<tr><td>Monitoreo ${esc(r.fecha_utc)}${r.real ? " (equipo real)" : ""}</td><td>${esc(x.backend)}</td><td class="num">${m.profundidad}</td><td class="num">${m.compuertas_2q}</td>
        <td class="num">${d.linea_base ? d.linea_base.profundidad : "—"}</td><td class="num">${d.linea_base ? d.linea_base.compuertas_2q : "—"}</td>
        <td class="num">${pct(d.peor_variacion)}</td><td>${veredicto(d.veredicto)}</td></tr>`);
    }
  }
  el.innerHTML = filas.length
    ? `<thead><tr><th>Origen</th><th>Backend</th><th class="num">Profundidad</th><th class="num">2q</th><th class="num">Prof. base</th><th class="num">2q base</th><th class="num">Peor variación</th><th>Veredicto</th></tr></thead><tbody>${filas.join("")}</tbody>`
    : '<tbody><tr><td class="vacio">Sin datos de deriva</td></tr></tbody>';
  document.getElementById("pie").innerHTML = lb && lb.generada_utc
    ? `Línea base: ${esc(lb.generada_utc)} · Qiskit ${esc(lb.qiskit)} · motivo: ${esc(lb.motivo)} · datos ${modoEstatico ? "estáticos (exportados por el pipeline)" : "en vivo desde la API"}`
    : "";
}
function veredicto(v) {
  return { pasa: '<span class="estado ok">✓ pasa</span>', advierte: '<span class="estado adv">▲ advierte</span>',
    falla: '<span class="estado mal">✕ falla</span>', sin_linea_base: '<span class="estado omit">— sin línea base</span>' }[v] || esc(v);
}

async function cargar() {
  document.querySelectorAll("[data-escala]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.escala === escala)));
  const [caso, ev, traza, res, lb, mon] = await Promise.all([
    obtener(`/api/casos/${escala}`), obtener(`/api/evidencias/ultima/${escala}`),
    obtener("/api/trazabilidad"), obtener("/api/resultados"), obtener("/api/linea-base"), obtener("/api/monitoreo"),
  ]);
  cabecera(ev); kpis(caso, ev); dibujarGrafo(caso, ev);
  tablaEtapas(traza || [], ev); tablaSelector(ev); tablaResultados(res); tablaDeriva(lb, mon, ev);
}

document.querySelectorAll("[data-escala]").forEach((b) => b.addEventListener("click", () => {
  escala = b.dataset.escala;
  history.replaceState(null, "", `?escala=${escala}`);
  cargar();
}));
window.addEventListener("resize", () => cargar());
cargar();

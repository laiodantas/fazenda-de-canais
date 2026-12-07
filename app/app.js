const CIVIC_WIDTH = 1640;
const HOUSE_W = 485;
const HOUSE_H = 290;
const HOUSE_GAP = 24;
const ROW_START_Y = 348;
const ROW_STEP_Y = 392;

const ROLE_META = {
  designer: { nome: "Designer", cor: "#f472b6", pill: "#db2777" },
  pauteiro: { nome: "Pauteiro", cor: "#fbbf24", pill: "#d97706" },
  roteirista: { nome: "Roteirista", cor: "#c084fc", pill: "#7c3aed" },
  narrador: { nome: "Narrador", cor: "#fb923c", pill: "#ea580c" },
  editor: { nome: "Editor", cor: "#2dd4bf", pill: "#0d9488" },
  auditor: { nome: "Auditor", cor: "#f87171", pill: "#dc2626" },
};

let estado = null;
let cam = { x: 20, y: 20, scale: 0.72 };
let isDragging = false;
let dragStart = { x: 0, y: 0 };
let didDrag = false;
let currentDrawer = null;
let activeBrainCasa = "";
let activeBrainConvId = "";
let lightsOff = false;
let lastApprovalCount = 0;
let audioCtx = null;
let liveLogTimer = null;
let deliveries = [];
let seenDeliverIds = new Set();
let pendingCleanTarget = null;

const cars = [
  { row: 0, x: 120, speed: 1.15, color: "#3b82f6", truck: false },
  { row: 0, x: 760, speed: 0.9, color: "#f8fafc", truck: true },
  { row: 1, x: 40, speed: 1.3, color: "#60a5fa", truck: false },
  { row: 1, x: 860, speed: -1.1, color: "#eab308", truck: false },
  { row: 2, x: 640, speed: 1.0, color: "#a855f7", truck: false },
  { row: 2, x: 1280, speed: -0.95, color: "#f59e0b", truck: false },
];

const $ = (s) => document.querySelector(s);

function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function isCensored() {
  return Boolean(estado?.config?.modo_gravacao);
}

function maskCasa(casa) {
  if (!casa) return "Casa";
  return isCensored() ? `${casa.nicho || "Nicho"} · ${casa.pais || "BR"}` : casa.nome || casa.slug;
}

function maskText(txt) {
  return isCensored() ? "«oculto (Censura ligada)»" : String(txt || "");
}

function showToast(message, tipo = "info") {
  const box = $("#toast-container");
  if (!box) return;
  const el = document.createElement("div");
  el.className = `toast ${tipo}`;
  el.textContent = message;
  box.appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

function playBell() {
  if (!estado?.config?.aviso_sonoro) return;
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    const now = audioCtx.currentTime;
    [880, 1318.5].forEach((freq, idx) => {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(freq, now + idx * 0.11);
      gain.gain.setValueAtTime(0.06, now + idx * 0.11);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + idx * 0.11 + 0.45);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now + idx * 0.11);
      osc.stop(now + idx * 0.11 + 0.5);
    });
  } catch (_) {}
}

async function apiGet(url) {
  const r = await fetch(url, { cache: "no-store" });
  const d = await r.json();
  if (!r.ok) throw new Error(d.erro || `Erro HTTP ${r.status}`);
  return d;
}

async function apiPost(url, body) {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const d = await r.json();
  if (!r.ok) throw new Error(d.erro || `Erro HTTP ${r.status}`);
  return d;
}

/* ==================== Camera Pan & Zoom ==================== */
function applyCamera() {
  const g = $("#world-transform");
  if (g) g.setAttribute("transform", `translate(${cam.x.toFixed(1)}, ${cam.y.toFixed(1)}) scale(${cam.scale.toFixed(3)})`);
}

function fitToScreen() {
  const vp = $("#village-viewport");
  if (!vp) return;
  const rect = vp.getBoundingClientRect();
  if (!rect.width || !rect.height) return;
  const casas = estado?.casas || [];
  const rows = Math.max(1, Math.ceil((casas.length + 1) / 3));
  const worldW = CIVIC_WIDTH;
  const worldH = ROW_START_Y + rows * ROW_STEP_Y + 20;
  const sx = (rect.width - 36) / worldW;
  const sy = (rect.height - 44) / worldH;
  cam.scale = Math.max(0.28, Math.min(1.05, Math.min(sx, sy)));
  cam.x = Math.max(16, (rect.width - worldW * cam.scale) / 2);
  cam.y = 32;
  applyCamera();
}

function focusWorldPoint(wx, wy) {
  const vp = $("#village-viewport");
  if (!vp) return;
  const rect = vp.getBoundingClientRect();
  cam.scale = Math.max(cam.scale, 0.78);
  cam.x = rect.width / 2 - wx * cam.scale;
  cam.y = rect.height / 2 - wy * cam.scale;
  applyCamera();
}

/* ==================== Pixel Sprite Helpers ==================== */
function svgPixelNpc(x, y, shirtColor, hatColor, status, label, pillColor) {
  const working = status === "fazendo";
  const sleeping = status === "dormindo" || status === "ocioso";
  return `
    <g transform="translate(${x}, ${y})">
      <g class="${working ? "npc-active" : ""}">
        <rect x="-7" y="2" width="14" height="12" rx="2" fill="${esc(shirtColor)}" stroke="#0f172a" stroke-width="1.2"/>
        <rect x="-5" y="-8" width="10" height="10" rx="2" fill="#fde68a" stroke="#0f172a" stroke-width="1.2"/>
        <rect x="-6" y="-11" width="12" height="4" rx="1" fill="${esc(hatColor)}"/>
        <rect x="-3" y="-4" width="2" height="2" fill="#0f172a"/>
        <rect x="1" y="-4" width="2" height="2" fill="#0f172a"/>
        ${sleeping ? '<text x="10" y="-8" font-size="9" font-weight="700" fill="#e2e8f0">z z</text>' : ""}
      </g>
      ${
        label
          ? `<rect x="-26" y="16" width="52" height="13" rx="6" fill="${esc(pillColor || "#334155")}" stroke="#0f172a" stroke-width="1"/>
             <text x="0" y="25.5" text-anchor="middle" font-size="8.5" font-weight="700" fill="#ffffff">${esc(label)}</text>`
          : ""
      }
    </g>`;
}

function svgPixelTree(x, y) {
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="-4" y="6" width="8" height="14" fill="#78350f"/>
      <rect x="-15" y="-14" width="30" height="22" rx="4" fill="#2e7d32" stroke="#1b5e20" stroke-width="1.5"/>
      <rect x="-10" y="-22" width="20" height="12" rx="3" fill="#43a047"/>
    </g>`;
}

function svgBench(x, y) {
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="-14" y="4" width="28" height="5" fill="#92400e" stroke="#451a03" stroke-width="1"/>
      <rect x="-12" y="9" width="4" height="6" fill="#451a03"/>
      <rect x="8" y="9" width="4" height="6" fill="#451a03"/>
    </g>`;
}

/* ==================== Render Village SVG ==================== */
function renderRoadsAndTrees(numHouseRows) {
  const roads = $("#roads-layer");
  const trees = $("#trees-layer");
  if (!roads || !trees) return;

  const roadYs = [258];
  for (let r = 0; r < numHouseRows; r++) {
    roadYs.push(ROW_START_Y + (r + 1) * HOUSE_H + r * 102 + 12);
  }

  roads.innerHTML = roadYs
    .map(
      (ry) => `
      <g>
        <rect x="20" y="${ry - 6}" width="1600" height="52" fill="#94a3b8"/>
        <rect x="20" y="${ry}" width="1600" height="40" fill="#2f3542"/>
        <line x1="20" y1="${ry + 20}" x2="1620" y2="${ry + 20}" stroke="#e2e8f0" stroke-width="3" stroke-dasharray="18 16" opacity="0.75"/>
      </g>`
    )
    .join("");

  let treeHtml = "";
  roadYs.forEach((ry) => {
    const py = ry + 54;
    for (let x = 70; x <= 1560; x += 130) {
      treeHtml += svgPixelTree(x, py);
      if (x + 60 <= 1560) treeHtml += svgBench(x + 60, py + 6);
    }
  });
  trees.innerHTML = treeHtml;
}

function renderCivicRow() {
  const layer = $("#civic-layer");
  if (!layer || !estado) return;
  const en = estado.energia?.motores || {};
  const padrao = estado.config?.motores?.padrao || "opencode";
  const mInfo = en[padrao] || { label: padrao, pct_semana: 0 };
  const pacotesProntos = (estado.correio || []).filter((p) => !p.postado).length;
  const totalRegs = estado.servidor?.total_registros || 0;
  const cons = estado.consultorio || { ocupados: 0, capacidade: 10 };

  let slotsHtml = "";
  for (let i = 0; i < 10; i++) {
    const col = i % 5;
    const row = Math.floor(i / 5);
    const filled = i < cons.ocupados;
    slotsHtml += `<rect x="${1212 + col * 24}" y="${96 + row * 18}" width="20" height="14" rx="2" fill="${filled ? "#475569" : "#ffffff"}" stroke="#64748b" stroke-width="1.2"/>`;
  }

  let battHtml = "";
  const segsOn = Math.max(1, Math.round(((100 - mInfo.pct_semana) / 100) * 8));
  for (let i = 0; i < 8; i++) {
    const on = 7 - i < segsOn;
    battHtml += `<rect x="408" y="${174 + i * 8}" width="22" height="6" rx="1" fill="${on ? "#22c55e" : "#1e293b"}"/>`;
  }

  layer.innerHTML = `
    <g class="clickable-node" data-civic="laboratorio">
      <rect x="40" y="40" width="340" height="205" fill="url(#wood-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="40" y="40" width="340" height="26" fill="#2563eb"/>
      <text x="52" y="57" fill="#ffffff" font-size="12" font-weight="800">LABORATÓRIO DE PESQUISA</text>
      <rect x="43" y="66" width="334" height="46" fill="#cbd5e1"/>
      <rect x="52" y="72" width="120" height="34" rx="2" fill="#0f172a"/>
      <rect x="60" y="84" width="10" height="16" fill="#2dd4bf"/>
      <rect x="76" y="78" width="10" height="22" fill="#38bdf8"/>
      <rect x="92" y="88" width="10" height="12" fill="#2dd4bf"/>
      <rect x="108" y="75" width="10" height="25" fill="#34d399"/>
      <rect x="124" y="82" width="10" height="18" fill="#38bdf8"/>
      <rect x="260" y="72" width="32" height="34" fill="#fef08a" stroke="#475569"/>
      <rect x="298" y="72" width="32" height="34" fill="#fca5a5" stroke="#475569"/>
      <rect x="336" y="72" width="32" height="34" fill="#93c5fd" stroke="#475569"/>
      <g class="clickable-node" data-civic="cacador">
        <rect x="66" y="138" width="56" height="24" rx="2" fill="#78350f" stroke="#451a03" stroke-width="1.5"/>
        <rect x="82" y="128" width="24" height="14" fill="#1e293b"/>
        ${svgPixelNpc(94, 156, "#38bdf8", "#0284c7", "ocioso", "Caçador", "#0284c7")}
      </g>
      <g class="clickable-node" data-civic="cerebro">
        <rect x="180" y="150" width="60" height="42" rx="4" fill="#334155" stroke="#0f172a" stroke-width="2"/>
        <rect x="190" y="136" width="40" height="26" rx="8" fill="#0f172a" stroke="#38bdf8" stroke-width="1.5"/>
        <ellipse cx="210" cy="149" rx="13" ry="9" fill="#f472b6"/>
        <circle cx="205" cy="147" r="3" fill="#fbcfe8"/>
        <rect x="196" y="114" width="28" height="16" rx="6" fill="#ffffff" stroke="#0f172a"/>
        <text x="210" y="125" text-anchor="middle" font-size="11" font-weight="800" fill="#0f172a">...</text>
        <text x="210" y="206" text-anchor="middle" font-size="9.5" font-weight="700" fill="#0f172a">clique para conversar</text>
      </g>
      <g class="clickable-node" data-civic="viabilidade">
        <rect x="296" y="138" width="56" height="24" rx="2" fill="#78350f" stroke="#451a03" stroke-width="1.5"/>
        <rect x="312" y="128" width="24" height="14" fill="#1e293b"/>
        ${svgPixelNpc(324, 156, "#22c55e", "#15803d", "ocioso", "Viabilidade", "#15803d")}
      </g>
      <path d="M 380 185 L 395 185" stroke="#334155" stroke-width="6"/>
    </g>

    <g class="clickable-node" data-civic="servidor">
      <rect x="395" y="40" width="205" height="96" fill="url(#dark-tile)" stroke="#0f172a" stroke-width="3"/>
      <rect x="395" y="40" width="205" height="24" fill="#4f46e5"/>
      <text x="405" y="56" fill="#ffffff" font-size="11.5" font-weight="800">SERVIDOR</text>
      <rect x="406" y="70" width="18" height="58" fill="#0f172a" stroke="#475569"/>
      <rect x="428" y="70" width="18" height="58" fill="#0f172a" stroke="#475569"/>
      <rect x="450" y="70" width="18" height="58" fill="#0f172a" stroke="#475569"/>
      <circle cx="415" cy="80" r="2" fill="#22c55e"/>
      <circle cx="437" cy="88" r="2" fill="#38bdf8"/>
      <circle cx="459" cy="80" r="2" fill="#f59e0b"/>
      <text x="530" y="84" text-anchor="middle" fill="#a5b4fc" font-size="10.5" font-weight="800">MEMÓRIA</text>
      <text x="530" y="102" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700">${totalRegs} registros</text>
      <text x="530" y="120" text-anchor="middle" fill="#94a3b8" font-size="9">clique: exportar TXT</text>
    </g>

    <g class="clickable-node" data-civic="energia">
      <rect x="395" y="144" width="205" height="101" fill="#475569" stroke="#0f172a" stroke-width="3"/>
      <rect x="395" y="144" width="205" height="24" fill="#eab308"/>
      <text x="405" y="160" fill="#111827" font-size="11.5" font-weight="800">ENERGIA</text>
      <rect x="405" y="172" width="28" height="68" rx="3" fill="#0f172a" stroke="#94a3b8" stroke-width="1.5"/>
      ${battHtml}
      <text x="516" y="186" text-anchor="middle" fill="#fde047" font-size="10.5" font-weight="800">${esc(mInfo.label.toUpperCase())}</text>
      <text x="516" y="206" text-anchor="middle" fill="#4ade80" font-size="12" font-weight="800">${(100 - Number(mInfo.pct_semana || 0)).toFixed(0)}% livre</text>
      <text x="516" y="224" text-anchor="middle" fill="#e2e8f0" font-size="9.5">semana ${Number(mInfo.pct_semana || 0).toFixed(1)}%</text>
      <text x="516" y="237" text-anchor="middle" fill="#cbd5e1" font-size="8.5">renova dom 21:00</text>
    </g>

    <g class="clickable-node" data-civic="correio">
      <rect x="615" y="40" width="210" height="205" fill="url(#wood-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="615" y="40" width="210" height="26" fill="#b45309"/>
      <text x="626" y="57" fill="#ffffff" font-size="12" font-weight="800">CORREIO</text>
      <rect x="618" y="66" width="204" height="46" fill="#e2e8f0"/>
      ${[0,1,2,3,4,5].map((i) => `<rect x="${626 + i * 31}" y="74" width="26" height="30" fill="#d97706" stroke="#78350f"/>`).join("")}
      <rect x="640" y="128" width="110" height="18" fill="#d97706" stroke="#78350f"/>
      <rect x="782" y="198" width="28" height="36" rx="2" fill="#2563eb" stroke="#1e3a8a"/>
      <text x="716" y="210" text-anchor="middle" fill="#111827" font-size="14" font-weight="800">${pacotesProntos} pacotes</text>
      <text x="716" y="226" text-anchor="middle" fill="#451a03" font-size="9" font-weight="700">PRONTOS PARA POSTAR</text>
      ${svgPixelNpc(694, 146, "#3b82f6", "#1d4ed8", "ocioso", "Carteiro", "#2563eb")}
    </g>

    <g class="clickable-node" data-civic="praca">
      <rect x="840" y="40" width="310" height="205" fill="url(#cobble-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="840" y="40" width="310" height="26" fill="#78716c"/>
      <text x="852" y="57" fill="#ffffff" font-size="12" font-weight="800">PRAÇA</text>
      <circle cx="995" cy="110" r="30" fill="#94a3b8" stroke="#475569" stroke-width="2"/>
      <circle cx="995" cy="110" r="22" fill="#38bdf8"/>
      <circle cx="995" cy="110" r="8" fill="#e2e8f0"/>
      <g class="clickable-node" data-civic="shorteiro">
        <rect x="1045" y="92" width="88" height="44" fill="#f8fafc" stroke="#0f172a" stroke-width="1.5"/>
        <rect x="1045" y="76" width="88" height="16" fill="#ec4899"/>
        <text x="1089" y="88" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="800">SHORTS</text>
        ${svgPixelNpc(1089, 156, "#fb923c", "#ea580c", "ocioso", "Shorteiro", "#ea580c")}
      </g>
      <g class="clickable-node" data-civic="pedreiro">${svgPixelNpc(882, 166, "#facc15", "#ca8a04", "ocioso", "Pedreiro", "#ca8a04")}</g>
      <g class="clickable-node" data-civic="analista">${svgPixelNpc(946, 166, "#64748b", "#334155", "ocioso", "Analista", "#475569")}</g>
      <g class="clickable-node" data-civic="demolidor">${svgPixelNpc(1012, 166, "#ef4444", "#991b1b", "ocioso", "Demolidor", "#b91c1c")}</g>
    </g>

    <g class="clickable-node" data-civic="consultorio">
      <rect x="1165" y="40" width="215" height="205" fill="#f8fafc" stroke="#0f172a" stroke-width="3"/>
      <rect x="1165" y="40" width="215" height="26" fill="#dc2626"/>
      <text x="1176" y="57" fill="#ffffff" font-size="12" font-weight="800">CONSULTÓRIO</text>
      <text x="1364" y="58" text-anchor="middle" fill="#ffffff" font-size="15" font-weight="900">+</text>
      <rect x="1196" y="74" width="154" height="66" rx="4" fill="#e2e8f0" stroke="#64748b"/>
      <text x="1273" y="88" text-anchor="middle" fill="#0f172a" font-size="9.5" font-weight="800">FILA AGENDADA</text>
      ${slotsHtml}
      <text x="1273" y="156" text-anchor="middle" fill="#0f172a" font-size="10.5" font-weight="700">${cons.ocupados}/${cons.capacidade} na fila</text>
      <rect x="1240" y="176" width="66" height="24" fill="#cbd5e1" stroke="#475569"/>
      ${svgPixelNpc(1273, 198, "#ffffff", "#dc2626", "dormindo", "Médico", "#dc2626")}
    </g>

    <g class="clickable-node" data-civic="organizador">
      <rect x="1395" y="40" width="205" height="205" fill="#f1f5f9" stroke="#0f172a" stroke-width="3"/>
      <rect x="1395" y="40" width="205" height="26" fill="#0d9488"/>
      <text x="1406" y="57" fill="#ffffff" font-size="12" font-weight="800">ORGANIZADOR</text>
      <rect x="1445" y="74" width="105" height="66" rx="3" fill="#ffffff" stroke="#475569"/>
      <rect x="1445" y="74" width="105" height="16" fill="#ef4444"/>
      <text x="1497" y="86" text-anchor="middle" fill="#ffffff" font-size="9.5" font-weight="800">CALENDÁRIO</text>
      ${[0,1,2,3,4,5,6,7].map((i) => `<rect x="${1455 + (i % 4) * 22}" y="${96 + Math.floor(i / 4) * 18}" width="16" height="12" fill="${i % 2 === 0 ? "#14b8a6" : "#cbd5e1"}"/>`).join("")}
      <rect x="1464" y="174" width="66" height="24" fill="#92400e" stroke="#451a03"/>
      ${svgPixelNpc(1497, 196, "#14b8a6", "#0f766e", "dormindo", "Organizador", "#0d9488")}
    </g>
  `;
}

function renderHouses() {
  const layer = $("#houses-layer");
  if (!layer || !estado) return;
  const casas = estado.casas || [];
  const rows = Math.max(1, Math.ceil((casas.length + 1) / 3));
  renderRoadsAndTrees(rows);

  const totalSlots = rows * 3;
  let html = "";

  for (let idx = 0; idx < totalSlots; idx++) {
    const col = idx % 3;
    const row = Math.floor(idx / 3);
    const x = 40 + col * (HOUSE_W + HOUSE_GAP);
    const y = ROW_START_Y + row * ROW_STEP_Y;

    if (idx >= casas.length) {
      html += `
        <g class="clickable-node" data-new-house="1" transform="translate(${x}, ${y})">
          <rect x="0" y="0" width="${HOUSE_W}" height="${HOUSE_H}" rx="4" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.55)" stroke-width="2.5" stroke-dasharray="10 8"/>
          <text x="${HOUSE_W / 2}" y="${HOUSE_H / 2 - 6}" text-anchor="middle" fill="#f8fafc" font-size="16" font-weight="800">+ Nova Casa (Canal)</text>
          <text x="${HOUSE_W / 2}" y="${HOUSE_H / 2 + 16}" text-anchor="middle" fill="#e2e8f0" font-size="11.5">Clique para construir outra operação</text>
        </g>`;
      continue;
    }

    const casa = casas[idx];
    const cor = casa.cor || "#ef4444";
    const est = casa.esteira || { roteiro: 0, voz_thumb: 0, edicao: 0, auditoria: 0, prontos: 0 };
    const pends = casa.pendentes_por_papel || {};
    const stPapel = casa.estado_por_papel || {};
    const isOff = Boolean(casa.pausado);
    const nota = casa.nota || "B";
    const notaColor = nota === "S" || nota === "A" ? "#22c55e" : nota === "B" ? "#2dd4bf" : nota === "C" ? "#60a5fa" : "#f59e0b";

    const estCols = [
      ["Roteiro", est.roteiro, false],
      ["Voz/Thumb", est.voz_thumb, false],
      ["Edição", est.edicao, false],
      ["Auditoria", est.auditoria, false],
      ["Prontos", est.prontos, est.prontos > 0],
    ];
    const estHtml = estCols
      .map(([lbl, val, green], i) => {
        const bx = 94 + i * 40;
        return `
          <g>
            <rect x="${bx}" y="38" width="36" height="22" rx="3" fill="${green ? "#bbf7d0" : "#f8fafc"}" stroke="${green ? "#16a34a" : "#94a3b8"}" stroke-width="1.4"/>
            <text x="${bx + 18}" y="53" text-anchor="middle" font-size="12" font-weight="800" fill="${green ? "#15803d" : "#0f172a"}">${val}</text>
            <text x="${bx + 18}" y="70" text-anchor="middle" font-size="7.5" font-weight="700" fill="#475569">${lbl}</text>
          </g>`;
      })
      .join("");

    // Thumbs 2x2: exibe imagens reais se existirem, senão placeholders
    const thumbSlots = [
      [313, 36, "#f472b6"],
      [343, 36, "#38bdf8"],
      [313, 55, "#fbbf24"],
      [343, 55, "#34d399"],
    ];
    const thumbs = casa.thumbs_recentes || [];
    const thumbsHtml = thumbSlots
      .map(([tx, ty, fallback], i) => {
        if (thumbs[i]) {
          return `<image x="${tx}" y="${ty}" width="26" height="16" href="/arquivo?c=${encodeURIComponent(thumbs[i])}" preserveAspectRatio="xMidYMid slice" class="blur-media"/>`;
        }
        return `<rect x="${tx}" y="${ty}" width="26" height="16" fill="${fallback}"/>`;
      })
      .join("");

    const rolesOrder = ["designer", "pauteiro", "roteirista", "narrador", "editor", "auditor"];
    const desksHtml = rolesOrder
      .map((papel, i) => {
        const dc = i % 3;
        const dr = Math.floor(i / 3);
        const dx = 42 + dc * 136;
        const dy = 112 + dr * 86;
        const meta = ROLE_META[papel];
        const pendCount = pends[papel] || 0;
        const rStatus = isOff ? "dormindo" : stPapel[papel] || "ocioso";
        const monClass = pendCount > 0 ? "monitor-alert" : "";
        const monFill = pendCount > 0 ? "#f59e0b" : rStatus === "fazendo" ? "#38bdf8" : "#1e293b";

        return `
          <g class="clickable-node" data-casa="${esc(casa.slug)}" data-role="${papel}" transform="translate(${dx}, ${dy})">
            <rect x="0" y="18" width="76" height="24" rx="2" fill="#78350f" stroke="#451a03" stroke-width="1.5"/>
            <rect x="20" y="3" width="36" height="20" rx="2" fill="${monFill}" class="${monClass}" stroke="#0f172a" stroke-width="1.5"/>
            <rect x="6" y="24" width="12" height="10" fill="${esc(meta.cor)}"/>
            ${pendCount > 0 ? `<rect x="52" y="-4" width="16" height="16" rx="3" fill="#f59e0b" stroke="#0f172a"/><text x="60" y="8" text-anchor="middle" font-size="10.5" font-weight="900" fill="#111827">${pendCount}</text>` : ""}
            ${svgPixelNpc(38, 42, meta.cor, meta.pill, rStatus, meta.nome, meta.pill)}
          </g>`;
      })
      .join("");

    html += `
      <g transform="translate(${x}, ${y})">
        <rect x="0" y="0" width="${HOUSE_W}" height="${HOUSE_H}" fill="url(#wood-floor)" stroke="#0f172a" stroke-width="3"/>
        <rect x="0" y="0" width="${HOUSE_W}" height="28" fill="${esc(cor)}"/>
        <text x="12" y="19" fill="#ffffff" font-size="12.5" font-weight="900">CASA ${casa.numero} · ${esc(maskCasa(casa).slice(0, 34))}</text>

        <g class="lamp-rocker" data-toggle-casa="${esc(casa.slug)}" transform="translate(${HOUSE_W - 62}, 4)">
          <rect x="0" y="0" width="54" height="20" rx="4" fill="#fef3c7" stroke="#0f172a" stroke-width="1.2"/>
          <rect x="4" y="4" width="12" height="12" rx="2" fill="${isOff ? "#64748b" : "#eab308"}"/>
          <text x="34" y="14" text-anchor="middle" font-size="10" font-weight="900" fill="#111827">${isOff ? "OFF" : "ON"}</text>
        </g>

        <rect x="3" y="28" width="${HOUSE_W - 6}" height="52" fill="#e2e8f0"/>

        <g class="clickable-node" data-widget="tv" data-casa="${esc(casa.slug)}">
          <rect x="10" y="33" width="68" height="42" rx="3" fill="#0f172a"/>
          <rect x="14" y="37" width="10" height="34" fill="#f8fafc"/>
          <rect x="24" y="37" width="10" height="34" fill="#fde047"/>
          <rect x="34" y="37" width="10" height="34" fill="#22d3ee"/>
          <rect x="44" y="37" width="10" height="34" fill="#4ade80"/>
          <rect x="54" y="37" width="10" height="34" fill="#e879f9"/>
          <rect x="64" y="37" width="10" height="34" fill="#ef4444"/>
        </g>

        <g class="clickable-node" data-widget="esteira" data-casa="${esc(casa.slug)}">
          <rect x="86" y="32" width="214" height="44" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
          ${estHtml}
        </g>

        <g class="clickable-node" data-widget="thumbs" data-casa="${esc(casa.slug)}">
          <rect x="308" y="32" width="68" height="44" rx="4" fill="#ffffff" stroke="#94a3b8"/>
          ${thumbsHtml}
        </g>

        <g class="clickable-node" data-widget="nota" data-casa="${esc(casa.slug)}">
          <rect x="384" y="32" width="90" height="44" rx="4" fill="#ffffff" stroke="#cbd5e1"/>
          <text x="429" y="42" text-anchor="middle" font-size="7.5" font-weight="800" fill="#475569">NOTA DA SEMANA</text>
          <rect x="415" y="46" width="28" height="26" rx="5" fill="${notaColor}"/>
          <text x="429" y="64" text-anchor="middle" font-size="16" font-weight="900" fill="#0f172a">${esc(nota)}</text>
        </g>

        ${desksHtml}

        <rect x="${HOUSE_W - 28}" y="232" width="18" height="46" rx="2" fill="#334155" stroke="#0f172a" stroke-width="1.5"/>
        <circle cx="${HOUSE_W - 19}" cy="242" r="2.5" fill="${isOff ? "#64748b" : "#22c55e"}"/>
      </g>`;
  }

  layer.innerHTML = html;
}

function animateCars() {
  const layer = $("#cars-layer");
  const delLayer = $("#delivery-layer");
  if (!layer || !estado) {
    requestAnimationFrame(animateCars);
    return;
  }
  const casas = estado.casas || [];
  const rows = Math.max(1, Math.ceil((casas.length + 1) / 3));
  const roadYs = [258];
  for (let r = 0; r < rows; r++) {
    roadYs.push(ROW_START_Y + (r + 1) * HOUSE_H + r * 102 + 12);
  }

  let html = "";
  cars.forEach((car) => {
    if (car.row >= roadYs.length) return;
    car.x += car.speed;
    if (car.x > 1630) car.x = -40;
    if (car.x < -50) car.x = 1620;
    const ry = roadYs[car.row];
    const laneY = car.speed > 0 ? ry + 24 : ry + 6;
    if (car.truck) {
      html += `<g transform="translate(${car.x.toFixed(1)}, ${laneY})"><rect width="34" height="12" rx="2" fill="${car.color}" stroke="#0f172a"/><rect x="24" y="2" width="8" height="8" fill="#38bdf8"/></g>`;
    } else {
      html += `<g transform="translate(${car.x.toFixed(1)}, ${laneY})"><rect width="22" height="10" rx="3" fill="${car.color}" stroke="#0f172a"/><rect x="5" y="2" width="10" height="6" fill="#0f172a"/></g>`;
    }
  });
  layer.innerHTML = html;

  if (delLayer) {
    const now = Date.now();
    deliveries = deliveries.filter((d) => now - d.start < 4000);
    delLayer.innerHTML = deliveries
      .map((d) => {
        const p = Math.min(1, (now - d.start) / 4000);
        const x = d.from.x + (d.to.x - d.from.x) * p;
        const y = d.from.y + (d.to.y - d.from.y) * p - Math.sin(p * Math.PI) * 20;
        return `<g transform="translate(${x.toFixed(1)}, ${y.toFixed(1)})"><circle r="13" fill="#fbbf24" stroke="#0f172a" stroke-width="2"/><text y="4" text-anchor="middle" font-size="13">📦</text></g>`;
      })
      .join("");
  }

  requestAnimationFrame(animateCars);
}

/* ==================== Top HUD & Left Sidebar ==================== */
function renderHUD() {
  if (!estado) return;
  const k = estado.kpis || {};
  $("#kpi-casas").textContent = k.total_casas ?? 0;
  $("#kpi-funcs").textContent = k.total_funcionarios ?? 0;
  $("#kpi-trab").textContent = k.trabalhando ?? 0;
  $("#kpi-ok").textContent = k.esperando_ok ?? 0;
  $("#kpi-energia").textContent = `${k.energia_pct ?? 100}%`;
  $("#badge-aprov").textContent = k.esperando_ok ?? 0;

  if ((k.esperando_ok || 0) > lastApprovalCount && lastApprovalCount > 0) {
    playBell();
    showToast("Nova entrega aguardando seu OK!", "warn");
  }
  lastApprovalCount = k.esperando_ok || 0;

  const modo = estado.config?.motores?.modo_execucao || "simulacao";
  const bMode = $("#badge-mode");
  bMode.textContent = modo === "real" ? "REAL" : "SIMULAÇÃO";
  bMode.className = `mode-badge ${modo === "real" ? "mode-real" : "mode-sim"}`;

  const cen = isCensored();
  $("#btn-censura").textContent = cen ? "Censura: LIGADA" : "Censura: DESLIGADA";
  document.body.classList.toggle("censura-on", cen);

  const opOn = Boolean(estado.operario_ligado);
  const btnOp = $("#btn-operario");
  btnOp.textContent = opOn ? "Operário: ON" : "Operário: OFF";
  btnOp.className = `hud-pill ${opOn ? "green" : "dark"}`;

  const msgs = estado.mensagens || [];
  msgs.forEach((m) => {
    if (!seenDeliverIds.has(m.id)) {
      seenDeliverIds.add(m.id);
      if (m.papel === "carteiro" && m.casa) {
        const idx = (estado.casas || []).findIndex((c) => c.slug === m.casa);
        if (idx >= 0) {
          deliveries.push({
            from: { x: 40 + (idx % 3) * (HOUSE_W + HOUSE_GAP) + HOUSE_W / 2, y: ROW_START_Y + Math.floor(idx / 3) * ROW_STEP_Y + 40 },
            to: { x: 720, y: 150 },
            start: Date.now(),
          });
        }
      }
    }
  });

  $("#activity-latest").textContent = msgs.length ? maskText(msgs[msgs.length - 1].texto) : "Sem atividade.";
  $("#activity-list").innerHTML = msgs
    .slice()
    .reverse()
    .map((m) => `<div class="act-row"><span style="color:#64748b">${esc((m.ts || "").slice(11, 19))}</span> ${esc(maskText(m.texto))}</div>`)
    .join("");
}

function renderSidebar() {
  const list = $("#sidebar-list");
  if (!list || !estado) return;
  const q = ($("#sidebar-filter").value || "").trim().toLowerCase();

  const labItems = [
    { key: "cacador", label: "Caçador de Nichos", dot: "#38bdf8" },
    { key: "viabilidade", label: "Analista de Viabilidade", dot: "#22c55e" },
    { key: "cerebro", label: "Grande Cérebro", dot: "#ec4899" },
  ].filter((i) => !q || i.label.toLowerCase().includes(q));

  const cityItems = [
    { key: "pedreiro", label: "Pedreiro", dot: "#facc15" },
    { key: "demolidor", label: "Demolidor", dot: "#ef4444" },
    { key: "analista", label: "Analista de Desempenho", dot: "#94a3b8" },
    { key: "correio", label: "Carteiro (Correio)", dot: "#3b82f6" },
    { key: "shorteiro", label: "Shorteiro", dot: "#fb923c" },
    { key: "consultorio", label: "Consultório (SUS)", dot: "#dc2626" },
    { key: "organizador", label: "Organizador", dot: "#14b8a6" },
  ].filter((i) => !q || i.label.toLowerCase().includes(q));

  let html = "";
  if (labItems.length) {
    html += `<div class="sb-group"><div class="sb-group-head"><span>Laboratório de Pesquisa</span><span>${labItems.length}</span></div>`;
    labItems.forEach((it) => {
      html += `<div class="sb-row" data-civic="${it.key}"><span class="sb-row-left"><span class="sb-dot" style="background:${it.dot}"></span><span>${esc(it.label)}</span></span></div>`;
    });
    html += `</div>`;
  }

  if (cityItems.length) {
    html += `<div class="sb-group"><div class="sb-group-head"><span>Cidade (fora das casas)</span><span>${cityItems.length}</span></div>`;
    cityItems.forEach((it) => {
      html += `<div class="sb-row" data-civic="${it.key}"><span class="sb-row-left"><span class="sb-dot" style="background:${it.dot}"></span><span>${esc(it.label)}</span></span></div>`;
    });
    html += `</div>`;
  }

  (estado.casas || []).forEach((casa) => {
    const pends = casa.pendentes_por_papel || {};
    const roles = ["designer", "pauteiro", "roteirista", "narrador", "editor", "auditor"];
    const matchCasa = !q || casa.nome.toLowerCase().includes(q) || roles.some((r) => ROLE_META[r].nome.toLowerCase().includes(q));
    if (!matchCasa) return;
    html += `
      <div class="sb-group">
        <div class="sb-group-head" data-focus-casa="${esc(casa.slug)}">
          <span class="${isCensored() ? "censored-text" : ""}">${esc(casa.nome)}</span>
          <span style="flex-shrink:0">${esc(casa.nota)} · ${casa.entregas || 0} ent.</span>
        </div>`;
    roles.forEach((r) => {
      const m = ROLE_META[r];
      const cnt = pends[r] || 0;
      html += `
        <div class="sb-row" data-casa="${esc(casa.slug)}" data-role="${r}">
          <span class="sb-row-left"><span class="sb-dot" style="background:${m.cor}"></span><span>${esc(m.nome)}</span></span>
          ${cnt > 0 ? `<span class="sb-alert">${cnt}</span>` : ""}
        </div>`;
    });
    html += `</div>`;
  });

  list.innerHTML = html;
}

/* ==================== Live Log Polling ==================== */
function stopLiveLog() {
  if (liveLogTimer) {
    clearInterval(liveLogTimer);
    liveLogTimer = null;
  }
}

function startLiveLog(tid) {
  stopLiveLog();
  const pull = async () => {
    const box = document.getElementById(`live-log-${tid}`);
    if (!box) return stopLiveLog();
    try {
      const res = await apiGet(`/api/tarefa/progresso?id=${encodeURIComponent(tid)}`);
      box.textContent = res.log || `Aguardando saída (${res.estado})...`;
      box.scrollTop = box.scrollHeight;
      if (!["fila", "fazendo", "esperando_energia"].includes(res.estado)) stopLiveLog();
    } catch (_) {}
  };
  pull();
  liveLogTimer = setInterval(pull, 1200);
}

/* ==================== Right-Side Inspector Drawer ==================== */
function openDrawer(title, sub, html, stateObj) {
  stopLiveLog();
  currentDrawer = stateObj;
  $("#drawer-title").textContent = title;
  $("#drawer-sub").textContent = sub || "";
  $("#drawer-body").innerHTML = html;
  $("#inspector-drawer").classList.remove("hidden");
}

function closeDrawer() {
  stopLiveLog();
  $("#inspector-drawer").classList.add("hidden");
  currentDrawer = null;
  pendingCleanTarget = null;
}

function openRoleDrawer(slug, papel) {
  const casa = (estado?.casas || []).find((c) => c.slug === slug);
  if (!casa) return;
  const meta = ROLE_META[papel] || { nome: papel };
  const tarefas = (estado.fila || []).filter((t) => t.casa === slug && t.papel === papel);
  const pend = tarefas.find((t) => t.estado === "aguardando_aprovacao");
  const ativa = tarefas.find((t) => ["fazendo", "fila", "esperando_energia"].includes(t.estado));

  let html = "";
  if (ativa) {
    html += `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong>⏳ Em andamento: ${esc(ativa.id)} (${esc(ativa.estado)})</strong>
          <button class="hud-pill red" onclick="cancelarTarefaUI('${esc(ativa.id)}')">✕ Cancelar</button>
        </div>
        <div id="live-log-${esc(ativa.id)}" class="live-log-box">Carregando log ao vivo...</div>
      </div>`;
  }

  if (papel === "pauteiro") {
    const temas = casa.temas_pendentes || [];
    const outliers = casa.outliers_resumo?.top || [];
    html += `
      <div class="card">
        <strong>Temas sugeridos para aprovação (${temas.length})</strong>
        <div style="margin-top:8px;">
          ${
            temas.length
              ? temas
                  .map(
                    (tm, i) => `<label class="tema-check">
                    <input type="checkbox" class="tema-chk" value="${esc(tm.id)}" ${i === 0 ? "checked" : ""}>
                    <div>
                      <strong>${esc(maskText(tm.titulo))}</strong>
                      <div style="color:#94a3b8;font-size:11px;">${esc(maskText(tm.gancho))} · ${esc(tm.duracao)} · Força ${tm.forca}/5</div>
                    </div>
                  </label>`
                  )
                  .join("")
              : `<p style="color:#94a3b8;">Nenhum tema pendente. Salve as referências e clique em Pesquisar.</p>`
          }
        </div>
        ${
          temas.length
            ? `<div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap;">
                <button class="hud-pill green" onclick="aprovarTemas('${esc(slug)}', false)">Aceitar as marcadas</button>
                <button class="hud-pill dark" onclick="aprovarTemas('${esc(slug)}', true)">Nenhuma serve: reprocurar</button>
              </div>`
            : ""
        }
      </div>
      <div class="card">
        <strong>PAUTEIRO — INÍCIO DA OPERAÇÃO</strong>
        <div class="form-row" style="margin-top:8px;">
          <label>Seu prompt para o Pauteiro</label>
          <textarea id="paut-prompt" rows="3">${esc(casa.prompt_pauteiro || "")}</textarea>
        </div>
        <div class="form-row">
          <label>Canais de referência (1 link por linha, mínimo 3) — ${(casa.referencias || []).length} cadastrado(s)</label>
          <textarea id="paut-refs" rows="4">${esc((casa.referencias || []).join("\n"))}</textarea>
        </div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill dark" onclick="salvarPauteiro('${esc(slug)}', false)">Salvar</button>
          <button class="hud-pill purple" onclick="coletarOutliers('${esc(slug)}')">⚡ Coletar Outliers (yt-dlp)</button>
          <button class="hud-pill blue" onclick="salvarPauteiro('${esc(slug)}', true)">Pesquisar 5 temas</button>
        </div>
      </div>
      <div class="card">
        <strong>Outliers coletados via yt-dlp (${outliers.length})</strong>
        <div id="outliers-box">
          ${
            outliers.length
              ? outliers
                  .map(
                    (o) => `<div class="outlier-item"><strong>${esc(o.outlier_score)}x</strong> · ${Number(o.views || 0).toLocaleString("pt-BR")} views — ${esc(maskText(o.titulo))}</div>`
                  )
                  .join("")
              : `<p style="color:#94a3b8;margin:4px 0 0;">Clique em "Coletar Outliers (yt-dlp)" para puxar os vídeos virais reais sem gastar tokens.</p>`
          }
        </div>
      </div>`;
  } else if (papel === "auditor") {
    const r = casa.auditor_regras || {};
    html += `
      ${
        pend
          ? `<div class="card"><strong>Entrega aguardando Auditoria</strong><p>${esc(maskText(pend.resumo))}</p>
             <button class="hud-pill green" onclick="aprovarUnica('${esc(pend.id)}','aprovar')">Liberar para Carteiro</button></div>`
          : ""
      }
      <div class="card">
        <strong>Correção Direta (Auditor → Responsável)</strong>
        <div class="form-row" style="margin-top:6px;">
          <label>Enviar correção para</label>
          <select id="aud-destino">
            <option value="roteirista">Roteirista</option>
            <option value="narrador">Narrador</option>
            <option value="editor" selected>Editor</option>
            <option value="designer">Designer</option>
            <option value="pauteiro">Pauteiro</option>
          </select>
        </div>
        <div class="form-row"><label>O que corrigir (salva regra permanente no servidor)</label><textarea id="aud-corr-txt" rows="3" placeholder="Ex.: Gancho fraco nos primeiros 15s, ou narração com pausa longa..."></textarea></div>
        <button class="hud-pill red" onclick="enviarCorrecaoAuditor('${esc(slug)}')">Enviar correção ao responsável</button>
      </div>
      <div class="card">
        <strong>Parâmetros automáticos & Loop do Auditor</strong>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px;">
          <div class="form-row"><label>Duração mín (min)</label><input id="aud-dmin" type="number" value="${r.duracao_min ?? 8}"></div>
          <div class="form-row"><label>Duração máx (min)</label><input id="aud-dmax" type="number" value="${r.duracao_max ?? 15}"></div>
          <div class="form-row"><label>Nota mínima (0–10)</label><input id="aud-nmin" type="number" step="0.5" min="1" max="10" value="${r.nota_minima ?? 8.0}"></div>
          <div class="form-row"><label>Máx. devoluções auto</label><input id="aud-mdev" type="number" min="0" max="3" value="${r.max_devolucoes ?? 2}"></div>
        </div>
        <div class="form-row"><label>Regras extras</label><textarea id="aud-notas" rows="2">${esc(r.notas_extras || "")}</textarea></div>
        <button class="hud-pill dark" onclick="salvarRegrasAuditor('${esc(slug)}')">Salvar parâmetros</button>
      </div>`;
  } else if (papel === "narrador") {
    const cur = casa.tts_motor || "edge-tts";
    html += `
      <div class="card">
        <strong>Motor de Voz do Narrador</strong>
        <div class="form-row" style="margin-top:8px;">
          <label>Provedor TTS</label>
          <select id="nar-motor">
            <option value="edge-tts" ${cur === "edge-tts" ? "selected" : ""}>Microsoft Edge TTS (Grátis · Pipeline Híbrido)</option>
            <option value="chatterbox" ${cur === "chatterbox" ? "selected" : ""}>Chatterbox (Open-Source Local)</option>
            <option value="darkplanner" ${cur === "darkplanner" ? "selected" : ""}>Dark Planner (API)</option>
            <option value="elevenlabs" ${cur === "elevenlabs" ? "selected" : ""}>ElevenLabs (API)</option>
            <option value="gemini" ${cur === "gemini" ? "selected" : ""}>Gemini TTS (API)</option>
          </select>
        </div>
        <div class="form-row"><label>ID da Voz</label><input id="nar-voz" value="${esc(casa.tts_voz || "pt-BR-AntonioNeural")}"></div>
        <div class="form-row"><label>Frase de teste (opcional)</label><input id="nar-frase" placeholder="Ex.: Em 1900, mergulhadores descobriram algo impossível..."></div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill dark" onclick="salvarNarrador('${esc(slug)}')">Salvar voz</button>
          <button class="hud-pill blue" onclick="testarVozNarrador('${esc(slug)}')">🎙️ Testar Voz (Edge TTS)</button>
        </div>
        <div id="nar-audio-box" style="margin-top:8px;"></div>
      </div>`;
  } else {
    html += `
      ${
        pend
          ? `<div class="card"><strong>Aguardando seu OK (${esc(pend.id)})</strong><p>${esc(maskText(pend.resumo))}</p>
             <div class="form-row"><input id="apv-cmt-${esc(pend.id)}" placeholder="Comentário opcional..."></div>
             <div style="display:flex;gap:6px;">
               <button class="hud-pill green" onclick="aprovarUnica('${esc(pend.id)}','aprovar')">Aprovar</button>
               <button class="hud-pill red" onclick="aprovarUnica('${esc(pend.id)}','ajuste')">Pedir ajuste</button>
             </div></div>`
          : ""
      }
      <div class="card">
        <strong>Enviar missão para ${esc(meta.nome)}</strong>
        <div class="form-row" style="margin-top:6px;"><textarea id="role-instr" rows="3" placeholder="Instrução para ${esc(meta.nome)}..."></textarea></div>
        <button class="hud-pill blue" onclick="enviarMissaoPapel('${esc(slug)}','${papel}')">Executar na fila</button>
      </div>`;
  }

  if (tarefas.length) {
    html += `<div class="card"><strong>Histórico recente</strong>${tarefas
      .slice()
      .reverse()
      .slice(0, 6)
      .map(
        (t) => `<div class="act-row"><strong>${esc(t.estado)}</strong> · ${esc(maskText(t.resumo || t.instrucao))} <button class="mini-btn" onclick="verLog('${esc(t.id)}')">Log</button></div>`
      )
      .join("")}</div>`;
  }

  openDrawer(`${meta.nome} — CASA ${casa.numero}`, maskCasa(casa), html, { type: "role", slug, papel });
  if (ativa) startLiveLog(ativa.id);
}

async function openCivicDrawer(key) {
  if (key === "cerebro") {
    openBrainOverlay();
    return;
  }
  const casas = estado?.casas || [];
  const optsCasas = casas.map((c) => `<option value="${esc(c.slug)}">CASA ${c.numero} · ${esc(maskCasa(c))}</option>`).join("");

  if (key === "energia") {
    const cfg = estado.config || {};
    const en = estado.energia || {};
    const modo = cfg.motores?.modo_execucao || "simulacao";
    const hib = cfg.pipeline_hibrido !== false;
    let chaves = {};
    try {
      const chRes = await apiGet("/api/chaves");
      chaves = chRes.chaves || {};
    } catch (_) {}

    const keyLabels = [
      ["PEXELS_API_KEY", "Pexels (mídia grátis)"],
      ["PIXABAY_API_KEY", "Pixabay (mídia grátis)"],
      ["ELEVENLABS_API_KEY", "ElevenLabs (voz)"],
      ["GEMINI_API_KEY", "Gemini API (voz/imagem)"],
      ["DARKPLANNER_API_KEY", "DarkPlanner (voz)"],
      ["YOUTUBE_API_KEY", "YouTube Data API v3"],
    ];

    const html = `
      <div class="card">
        <strong>Modo de Execução, Híbrido & Rodízio 95%</strong>
        <div class="form-row" style="margin-top:6px;">
          <label>Modo</label>
          <select id="en-modo">
            <option value="simulacao" ${modo === "simulacao" ? "selected" : ""}>Simulação (testar sem gastar tokens)</option>
            <option value="real" ${modo === "real" ? "selected" : ""}>Real (OpenCode Go + Codex CLIs)</option>
          </select>
        </div>
        <div class="form-row"><label>Motor Principal</label>
          <select id="en-padrao">
            <option value="opencode" ${cfg.motores?.padrao === "opencode" ? "selected" : ""}>OpenCode Go</option>
            <option value="codex" ${cfg.motores?.padrao === "codex" ? "selected" : ""}>Codex</option>
            <option value="claude" ${cfg.motores?.padrao === "claude" ? "selected" : ""}>Claude Code</option>
          </select>
        </div>
        <div class="form-row"><label>Motor Reserva (auto-troca aos 95%)</label>
          <select id="en-reserva">
            <option value="codex" ${cfg.motores?.reserva === "codex" ? "selected" : ""}>Codex</option>
            <option value="opencode" ${cfg.motores?.reserva === "opencode" ? "selected" : ""}>OpenCode Go</option>
            <option value="claude" ${cfg.motores?.reserva === "claude" ? "selected" : ""}>Claude Code</option>
          </select>
        </div>
        <label class="check-inline">
          <input id="en-hibrido" type="checkbox" ${hib ? "checked" : ""}>
          <span>Pipeline Híbrido (rodar Edge TTS / FFmpeg direto em Python — 0 tokens)</span>
        </label>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill blue" onclick="salvarEnergiaConfig()">Salvar</button>
          <button class="hud-pill dark" onclick="testarMotores()">🔌 Testar Conexão CLIs</button>
        </div>
        <div id="cli-test-result" class="cli-badge-row"></div>
      </div>
      <div class="card">
        <strong>Calibrar Uso Semanal (%)</strong>
        ${["opencode", "codex", "claude"]
          .map((k) => {
            const m = en.motores?.[k] || { label: k, pct_semana: 0 };
            return `<div class="form-row"><label>${esc(m.label)}: ${m.pct_semana}%</label>
              <div style="display:flex;gap:6px;"><input id="cal-${k}" type="number" step="0.5" value="${m.pct_semana}" style="flex:1"><button class="mini-btn" onclick="calibrar('${k}')">Calibrar</button></div></div>`;
          })
          .join("")}
      </div>
      <div class="card">
        <strong>Chaves de API (.env — mascaradas)</strong>
        <p class="drawer-sub">Gravadas apenas no .env local. Nunca exibidas completas.</p>
        ${keyLabels
          .map(([k, lbl]) => {
            const info = chaves[k] || { configurada: false, mascara: "" };
            return `<div class="form-row" style="margin-top:6px;">
              <label>${esc(lbl)} ${info.configurada ? `<span style="color:#4ade80">(${esc(info.mascara)})</span>` : `<span style="color:#64748b">(vazia)</span>`}</label>
              <input id="env-${k}" type="password" placeholder="${info.configurada ? "Digite nova chave para trocar..." : "Cole a chave aqui..."}">
            </div>`;
          })
          .join("")}
        <button class="hud-pill green" onclick="salvarChavesEnv()">🔐 Salvar chaves no .env</button>
      </div>`;
    return openDrawer("⚡ Energia & Config. — OpenCode Go & Codex", "Rodízio 95%, Pipeline Híbrido e .env", html, { type: "civic", key });
  }

  if (key === "servidor") {
    const html = `
      <div class="card">
        <p><strong>${estado.servidor?.total_registros || 0} registros</strong> armazenados entre memórias das casas, lições do Auditor e conversas do Grande Cérebro.</p>
        <a class="hud-pill blue" href="/api/memoria/exportar" download style="text-decoration:none;">⬇ Exportar Memória (TXT)</a>
      </div>
      <div class="card">
        <button class="hud-pill dark" onclick="dispararGlobal('bibliotecario','Organizar lições e gerar relatório do dia.')">📚 Organizar Memória (Bibliotecário)</button>
      </div>`;
    return openDrawer("🖥️ Servidor de Memória", "Histórico permanente da Vila", html, { type: "civic", key });
  }

  if (key === "consultorio") {
    const ags = estado.consultorio?.agendamentos || [];
    const html = `
      <div class="card">
        <strong>Agendar na Fila do Consultório (SUS)</strong>
        <p class="drawer-sub">Executa automaticamente assim que a casa concluir as tarefas atuais.</p>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="sus-casa">${optsCasas}</select></div>
        <div class="form-row"><label>Papel inicial</label><select id="sus-papel"><option value="pauteiro">Vídeos Longos (Pauteiro)</option><option value="shorteiro">Shorts (Shorteiro)</option></select></div>
        <div class="form-row"><label>Quantidade (1–10)</label><input id="sus-qtd" type="number" min="1" max="10" value="3"></div>
        <div class="form-row"><label>Instrução</label><input id="sus-instr" value="Produzir próximo lote após finalizar fila atual."></div>
        <button class="hud-pill red" onclick="agendarConsultorio()">+ Agendar no Consultório</button>
      </div>
      <div class="card">
        <strong>Fila Agendada (${ags.length})</strong>
        ${ags
          .slice()
          .reverse()
          .slice(0, 12)
          .map(
            (a) => `<div class="act-row"><strong>[${esc(a.estado)}]</strong> ${esc(a.casa)} · ${esc(a.papel)} ${a.estado === "pendente" ? `<button class="mini-btn" onclick="removerAgendamento('${esc(a.id)}')">✕</button>` : ""}</div>`
          )
          .join("") || "<p>Nenhum agendamento.</p>"}
      </div>`;
    return openDrawer("🏥 Consultório (SUS)", "Fila sequencial inteligente", html, { type: "civic", key });
  }

  if (key === "organizador") {
    const html = `
      <div class="card">
        <strong>Organizador de Canal & Agendamento</strong>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="org-casa">${optsCasas}</select></div>
        <div class="form-row"><label>Pedido livre (subir vídeos do Correio, agendar privados, playlists, comunidade, comentário fixado)</label>
          <textarea id="org-instr" rows="4" placeholder="Ex.: Pegar vídeos prontos do Correio, otimizar tags/descrições, organizar playlists e preparar post da comunidade."></textarea>
        </div>
        <button class="hud-pill blue" onclick="enviarOrganizador()">📅 Enviar ao Organizador</button>
      </div>`;
    return openDrawer("📅 Organizador", "Publicação, playlists e comunidade", html, { type: "civic", key });
  }

  if (key === "shorteiro") {
    const html = `
      <div class="card">
        <strong>Quiosque de Shorts (1 a 30)</strong>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="sh-casa">${optsCasas}</select></div>
        <div class="form-row"><label>Quantidade de Shorts (1–30)</label><input id="sh-qtd" type="number" min="1" max="30" value="5"></div>
        <div class="form-row"><label>Link de Short referência (opcional)</label><input id="sh-ref" placeholder="https://youtube.com/shorts/..."></div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill blue" onclick="enviarShorteiro(false)">✂️ Criar Agora</button>
          <button class="hud-pill dark" onclick="enviarShorteiro(true)">🏥 Agendar no Consultório</button>
        </div>
      </div>`;
    return openDrawer("✂️ Shorteiro (Quiosque)", "Adapta Shorts virais para qualquer nicho", html, { type: "civic", key });
  }

  if (key === "correio") {
    const pkgs = estado.correio || [];
    const html = pkgs.length
      ? pkgs
          .map(
            (p) => `<div class="card">
              <strong>📦 ${esc(maskText(p.casa + " / " + p.video))}</strong>
              <div class="code-view" style="margin:6px 0;">${esc(maskText(p.pacote_md))}</div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                ${!p.postado ? `<button class="hud-pill green" onclick="marcarPostado('${esc(p.caminho)}')">✓ Postei</button>` : '<span style="color:#4ade80;">Postado</span>'}
                <button class="hud-pill dark" onclick="prepararLimpeza('${esc(p.casa)}','${esc(p.video)}')">🗑️ Limpar 04-Material</button>
              </div>
              <div id="clean-confirm-${esc(p.casa)}-${esc(p.video)}"></div>
            </div>`
          )
          .join("")
      : `<div class="card">Nenhum pacote no Correio ainda.</div>`;
    return openDrawer("📮 Correio", "Pacotes prontos para postar", html, { type: "civic", key });
  }

  if (key === "cacador" || key === "viabilidade" || key === "laboratorio") {
    const html = `
      <div class="card">
        <div class="form-row"><label>Foco de pesquisa</label><input id="lab-q" value="Buscar 5 nichos dark em alta no Brasil e exterior com baixo risco."></div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill blue" onclick="dispararGlobal('cacador', document.getElementById('lab-q').value)">🔭 Caçador de Nichos</button>
          <button class="hud-pill green" onclick="dispararGlobal('viabilidade', document.getElementById('lab-q').value)">📐 Viabilidade</button>
          <button class="hud-pill purple" onclick="openBrainOverlay()">🧠 Abrir Grande Cérebro</button>
        </div>
      </div>`;
    return openDrawer("🔬 Laboratório de Pesquisa", "Caçador, Viabilidade e Grande Cérebro", html, { type: "civic", key });
  }

  if (key === "pedreiro" || key === "praca") {
    openNewChannelModal();
    return;
  }

  if (key === "analista") {
    const html = `<div class="card"><p>O Analista avalia as entregas semanais e atribui notas <strong>S, A, B, C, D ou E</strong> em cada casa.</p>
      <button class="hud-pill blue" onclick="rodarAnalista()">📊 Rodar Análise Semanal</button></div>`;
    return openDrawer("📊 Analista de Desempenho", "Notas semanais da Vila", html, { type: "civic", key });
  }

  if (key === "demolidor") {
    const html = `
      <div class="card">
        <strong>Demolidor (Enviar Casa para Lixeira)</strong>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="dem-slug">${optsCasas}</select></div>
        <div class="form-row"><label>Confirme digitando o nome exato do canal</label><input id="dem-conf" placeholder="Nome exato"></div>
        <button class="hud-pill red" onclick="demolirCasaDrawer()">🏚️ Demolir Casa (Lixeira)</button>
      </div>`;
    return openDrawer("🏚️ Demolidor", "Arquiva e envia pastas para a Lixeira", html, { type: "civic", key });
  }
}

function openApprovalDrawer() {
  const aprovs = estado?.aprovacoes || [];
  const emAndamento = (estado?.fila || []).filter((t) => ["fazendo", "fila", "esperando_energia"].includes(t.estado));
  const html =
    (aprovs.length
      ? aprovs
          .map((t) => {
            const casa = (estado.casas || []).find((c) => c.slug === t.casa);
            return `<div class="card">
              <strong>CASA ${casa?.numero || "?"} · ${esc(t.papel.toUpperCase())}</strong>
              <p>${esc(maskText(t.resumo || t.pergunta))}</p>
              <div class="form-row"><input id="apv-cmt-${esc(t.id)}" placeholder="Comentário..."></div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                <button class="hud-pill green" onclick="aprovarUnica('${esc(t.id)}','aprovar')">Aprovar</button>
                <button class="hud-pill red" onclick="aprovarUnica('${esc(t.id)}','ajuste')">Ajuste</button>
                <button class="mini-btn" onclick="verLog('${esc(t.id)}')">Ver</button>
              </div>
            </div>`;
          })
          .join("")
      : `<div class="card">Nenhuma aprovação pendente no momento!</div>`) +
    (emAndamento.length
      ? `<div class="card"><strong>Fila ativa (${emAndamento.length})</strong>${emAndamento
          .map(
            (t) => `<div class="act-row" style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
              <span><strong>${esc(t.papel)}</strong> [${esc(t.estado)}]</span>
              <button class="mini-btn" onclick="cancelarTarefaUI('${esc(t.id)}')">✕ Cancelar</button>
            </div>`
          )
          .join("")}</div>`
      : "");
  openDrawer("Caixa de Aprovação", `${aprovs.length} pendente(s)`, html, { type: "approvals" });
}

function openWidgetDrawer(slug, widget) {
  const casa = (estado?.casas || []).find((c) => c.slug === slug);
  if (!casa) return;
  if (widget === "esteira" || widget === "nota") {
    const tasks = (estado.fila || []).filter((t) => t.casa === slug);
    const html = `<div class="card"><strong>Esteira de Vídeos — CASA ${casa.numero}</strong>
      ${tasks
        .slice()
        .reverse()
        .slice(0, 12)
        .map(
          (t) => `<div class="act-row"><strong>${esc(t.papel)}</strong> [${esc(t.estado)}] · ${esc(maskText(t.resumo || t.instrucao))} ${["fila", "fazendo", "esperando_energia"].includes(t.estado) ? `<button class="mini-btn" onclick="cancelarTarefaUI('${esc(t.id)}')">✕</button>` : ""}</div>`
        )
        .join("") || "<p>Nenhuma tarefa registrada ainda.</p>"}</div>`;
    return openDrawer(`Esteira · CASA ${casa.numero}`, maskCasa(casa), html, { type: "widget", slug, widget });
  }
  apiGet(`/api/casa/midia?casa=${encodeURIComponent(slug)}`).then((midia) => {
    if (widget === "tv") {
      const html = midia.videos.length
        ? midia.videos
            .map((v) => `<div class="card"><strong>${esc(v.nome)}</strong><video class="blur-media" controls style="width:100%;margin-top:6px;" src="/arquivo?c=${encodeURIComponent(v.caminho)}"></video></div>`)
            .join("")
        : `<div class="card">Nenhum MP4 pronto ainda. Quando o Editor finalizar em 1080p, você assiste aqui na TV da casa.</div>`;
      openDrawer(`📺 TV · CASA ${casa.numero}`, maskCasa(casa), html, { type: "widget", slug, widget });
    } else {
      const html = midia.capas.length
        ? midia.capas.map((c) => `<div class="card"><strong>${esc(c.nome)}</strong><img class="blur-media" style="width:100%;margin-top:6px;" src="/arquivo?c=${encodeURIComponent(c.caminho)}"></div>`).join("")
        : `<div class="card">Nenhuma thumbnail salva ainda. O Designer salva as opções aqui.</div>`;
      openDrawer(`🖼️ Thumbs · CASA ${casa.numero}`, maskCasa(casa), html, { type: "widget", slug, widget });
    }
  });
}

/* ==================== Grande Cérebro Full-Screen Overlay ==================== */
async function openBrainOverlay() {
  const casas = estado?.casas || [];
  const sel = $("#brain-casa-select");
  sel.innerHTML = casas.map((c) => `<option value="${esc(c.slug)}">CASA ${c.numero} · ${esc(maskCasa(c))}</option>`).join("");
  if (!activeBrainCasa && casas.length) activeBrainCasa = casas[0].slug;
  sel.value = activeBrainCasa;
  $("#brain-overlay").classList.remove("hidden");
  await loadBrainHistory();
}

async function loadBrainHistory() {
  if (!activeBrainCasa) return;
  const res = await apiGet(`/api/cerebro/historico?casa=${encodeURIComponent(activeBrainCasa)}`);
  const convs = res.conversas || [];
  const histSel = $("#brain-hist-select");
  histSel.innerHTML = `<option value="">Conversas anteriores (${convs.length})</option>` + convs.map((c) => `<option value="${esc(c.id)}">${esc(maskText(c.titulo))}</option>`).join("");
  if (activeBrainConvId && convs.some((c) => c.id === activeBrainConvId)) histSel.value = activeBrainConvId;
  else activeBrainConvId = convs.length ? convs[convs.length - 1].id : "";

  const activeConv = convs.find((c) => c.id === activeBrainConvId);
  const box = $("#brain-messages");
  box.innerHTML = `<div class="brain-notice">Cada conversa usa só a memória do canal escolhido (<code>${esc(activeBrainCasa)}</code>) e é guardada só nele. Nada se mistura entre canais.</div>`;
  if (activeConv) {
    activeConv.mensagens.forEach((m) => {
      const div = document.createElement("div");
      div.className = `brain-bubble ${m.autor === "voce" ? "voce" : "cerebro"}`;
      div.textContent = maskText(m.texto);
      box.appendChild(div);
    });
    box.scrollTop = box.scrollHeight;
  }
}

/* ==================== Center Modals (+ Canal / Logs) ==================== */
function openCenterModal(title, sub, html) {
  $("#cmodal-title").textContent = title;
  $("#cmodal-sub").textContent = sub || "";
  $("#cmodal-body").innerHTML = html;
  $("#center-modal").classList.remove("hidden");
}

function closeCenterModal() {
  $("#center-modal").classList.add("hidden");
}

function openNewChannelModal() {
  const html = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
      <div class="form-row"><label>Nome do Canal</label><input id="nc-nome" placeholder="Ex.: Mistérios da História"></div>
      <div class="form-row"><label>Nicho</label><input id="nc-nicho" placeholder="Ex.: História / Curiosidades"></div>
      <div class="form-row"><label>Idioma</label><input id="nc-idioma" value="pt-BR"></div>
      <div class="form-row"><label>País</label><input id="nc-pais" value="BR"></div>
      <div class="form-row"><label>Formato</label><select id="nc-formato"><option>Vídeo longo (8–12 min)</option><option>Vídeo longo (15–30 min)</option></select></div>
      <div class="form-row"><label>Cor do cabeçalho da Casa</label><input id="nc-cor" type="color" value="#f59e0b"></div>
    </div>
    <div class="form-row"><label>Canais de referência (mínimo 3 links, um por linha)</label><textarea id="nc-refs" rows="3" placeholder="https://youtube.com/@..."></textarea></div>
    <div class="form-row"><label>Prompt inicial para o Pauteiro</label><textarea id="nc-prompt" rows="2">Pesquisar os vídeos mais virais das referências e sugerir 5 pautas com gancho forte.</textarea></div>
    <button class="hud-pill blue" onclick="criarCasa()">🧱 Pedreiro: Construir Casa</button>`;
  openCenterModal("+ Nova Casa (Canal Dark)", "O Pedreiro cria as pastas, memória e abre a linha de produção", html);
}

/* ==================== Global Action Handlers ==================== */
window.aprovarTemas = async (slug, reprocurar) => {
  try {
    const checks = Array.from(document.querySelectorAll(".tema-chk:checked")).map((el) => el.value);
    const res = await apiPost("/api/pauteiro/aprovar_temas", { casa: slug, selecionados: checks, reprocurar });
    await refreshEstado();
    openRoleDrawer(slug, "pauteiro");
    showToast(reprocurar ? "Pauteiro vai buscar novas pautas!" : `${(res.criadas || []).length} pauta(s) enviada(s) ao Roteirista!`, "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.salvarPauteiro = async (slug, pesquisar) => {
  try {
    await apiPost("/api/pauteiro/config", { casa: slug, prompt_pauteiro: $("#paut-prompt").value, referencias: $("#paut-refs").value, pesquisar });
    await refreshEstado();
    showToast(pesquisar ? "Pauteiro adicionado à fila para pesquisar 5 temas!" : "Configuração do Pauteiro salva!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.coletarOutliers = async (slug) => {
  showToast("Coletando vídeos reais das referências via yt-dlp (0 tokens)...", "info");
  try {
    const refs = $("#paut-refs")?.value || "";
    await apiPost("/api/pauteiro/config", { casa: slug, prompt_pauteiro: $("#paut-prompt")?.value || "", referencias: refs, pesquisar: false });
    const res = await apiPost("/api/pauteiro/coletar_outliers", { casa: slug, referencias: refs });
    await refreshEstado();
    openRoleDrawer(slug, "pauteiro");
    showToast(`Coletados ${res.total_videos} vídeos de ${res.canais_lidos} referência(s)!`, "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.testarVozNarrador = async (slug) => {
  showToast("Gerando amostra gratuita via Edge TTS...", "info");
  try {
    const res = await apiPost("/api/narrador/amostra", {
      casa: slug,
      tts_motor: $("#nar-motor").value,
      tts_voz: $("#nar-voz").value,
      texto: $("#nar-frase").value,
    });
    const box = $("#nar-audio-box");
    if (box) box.innerHTML = `<audio controls autoplay style="width:100%;" src="${esc(res.url)}"></audio>`;
    showToast(`Amostra gerada (${res.voz})!`, "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.enviarCorrecaoAuditor = async (slug) => {
  try {
    await apiPost("/api/auditor/correcao", { casa: slug, papel_destino: $("#aud-destino").value, texto: $("#aud-corr-txt").value, salvar_regra: true });
    await refreshEstado();
    showToast("Correção enviada ao responsável e regra salva no servidor!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.salvarRegrasAuditor = async (slug) => {
  try {
    await apiPost("/api/auditor/config", {
      casa: slug,
      regras: {
        duracao_min: Number($("#aud-dmin").value || 8),
        duracao_max: Number($("#aud-dmax").value || 15),
        nota_minima: Number($("#aud-nmin").value || 8.0),
        max_devolucoes: Number($("#aud-mdev").value || 2),
        notas_extras: $("#aud-notas").value,
      },
    });
    await refreshEstado();
    showToast("Parâmetros e loop do Auditor salvos!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.salvarNarrador = async (slug) => {
  try {
    await apiPost("/api/narrador/config", { casa: slug, tts_motor: $("#nar-motor").value, tts_voz: $("#nar-voz").value });
    await refreshEstado();
    showToast("Voz do Narrador salva!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.enviarMissaoPapel = async (slug, papel) => {
  try {
    await apiPost("/api/tarefa", { casa: slug, papel, instrucao: $("#role-instr").value });
    await refreshEstado();
    openRoleDrawer(slug, papel);
    showToast("Missão adicionada à fila!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.cancelarTarefaUI = async (tid) => {
  try {
    await apiPost("/api/tarefa/cancelar", { id: tid });
    await refreshEstado();
    showToast(`Tarefa ${tid} cancelada.`, "warn");
    if (currentDrawer?.type === "role") openRoleDrawer(currentDrawer.slug, currentDrawer.papel);
    else if (currentDrawer?.type === "approvals") openApprovalDrawer();
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.aprovarUnica = async (tid, decisao) => {
  try {
    const cmt = document.getElementById(`apv-cmt-${tid}`);
    await apiPost("/api/aprovar", { tarefa: tid, decisao, comentario: cmt ? cmt.value : "" });
    await refreshEstado();
    showToast(decisao === "aprovar" ? "Etapa aprovada!" : "Ajuste enviado para revisão.", "ok");
    if (currentDrawer?.type === "approvals") openApprovalDrawer();
    else if (currentDrawer?.type === "role") openRoleDrawer(currentDrawer.slug, currentDrawer.papel);
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.verLog = async (tid) => {
  try {
    const res = await apiGet(`/api/tarefa/log?id=${encodeURIComponent(tid)}`);
    openCenterModal(`Log ${tid}`, "Relatório salvo no servidor", `<div class="code-view">${esc(maskText(res.conteudo))}</div>`);
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.dispararGlobal = async (papel, instrucao) => {
  try {
    await apiPost("/api/tarefa", { casa: "", papel, instrucao });
    await refreshEstado();
    showToast(`Missão enviada para ${papel}!`, "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.rodarAnalista = async () => {
  try {
    await apiPost("/api/analista/rodar", {});
    await refreshEstado();
    showToast("Análise semanal adicionada à fila!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.salvarEnergiaConfig = async () => {
  try {
    await apiPost("/api/energia/regras", {
      modo_execucao: $("#en-modo").value,
      padrao: $("#en-padrao").value,
      reserva: $("#en-reserva").value,
      pipeline_hibrido: $("#en-hibrido").checked,
    });
    await refreshEstado();
    showToast("Configurações de energia e motores salvas!", "ok");
    openCivicDrawer("energia");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.testarMotores = async () => {
  showToast("Testando CLIs locais (OpenCode, Codex, FFmpeg, yt-dlp)...", "info");
  try {
    const res = await apiPost("/api/motores/testar", {});
    const box = $("#cli-test-result");
    if (box) {
      box.innerHTML = Object.values(res.resultados || {})
        .map((r) => `<span class="cli-badge ${r.ok ? "ok" : "err"}" title="${esc(r.versao || r.detalhe)}">${esc(r.motor)}: ${r.ok ? `OK (${r.tempo_ms}ms)` : "Off"}</span>`)
        .join("");
    }
    showToast("Teste de conexão concluído!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.salvarChavesEnv = async () => {
  const payload = {};
  ["PEXELS_API_KEY", "PIXABAY_API_KEY", "ELEVENLABS_API_KEY", "GEMINI_API_KEY", "DARKPLANNER_API_KEY", "YOUTUBE_API_KEY"].forEach((k) => {
    const el = document.getElementById(`env-${k}`);
    if (el && el.value.trim()) payload[k] = el.value.trim();
  });
  if (!Object.keys(payload).length) return showToast("Digite ao menos uma chave para salvar.", "warn");
  try {
    await apiPost("/api/chaves", { chaves: payload });
    await refreshEstado();
    showToast("Chaves gravadas com segurança no .env!", "ok");
    openCivicDrawer("energia");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.calibrar = async (motor) => {
  try {
    await apiPost("/api/energia/calibrar", { motor, pct: Number($(`#cal-${motor}`).value || 0) });
    await refreshEstado();
    showToast(`Energia de ${motor} calibrada!`, "ok");
    openCivicDrawer("energia");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.agendarConsultorio = async () => {
  try {
    await apiPost("/api/consultorio", {
      acao: "adicionar",
      casa: $("#sus-casa").value,
      papel: $("#sus-papel").value,
      quantidade: Number($("#sus-qtd").value || 1),
      instrucao: $("#sus-instr").value,
    });
    await refreshEstado();
    showToast("Lote agendado no Consultório (SUS)!", "ok");
    openCivicDrawer("consultorio");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.removerAgendamento = async (id) => {
  try {
    await apiPost("/api/consultorio", { acao: "remover", id });
    await refreshEstado();
    openCivicDrawer("consultorio");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.enviarOrganizador = async () => {
  try {
    await apiPost("/api/organizador", { casa: $("#org-casa").value, instrucao: $("#org-instr").value });
    await refreshEstado();
    showToast("Pedido enviado ao Organizador!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.enviarShorteiro = async (agendar) => {
  try {
    await apiPost("/api/shorteiro", {
      casa: $("#sh-casa").value,
      quantidade: Number($("#sh-qtd").value || 3),
      referencia: $("#sh-ref").value,
      agendar_consultorio: agendar,
    });
    await refreshEstado();
    showToast(agendar ? "Shorts agendados no Consultório!" : "Shorteiro adicionado à fila!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.marcarPostado = async (caminho) => {
  try {
    await apiPost("/api/correio/postei", { caminho });
    await refreshEstado();
    showToast("Vídeo marcado como POSTADO!", "ok");
    openCivicDrawer("correio");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.prepararLimpeza = async (casa, video) => {
  try {
    const prev = await apiPost("/api/correio/limpar", { casa, video, simular: true });
    if (!prev.arquivos.length) return showToast("Nenhum temporário em 04-Material.", "info");
    const box = document.getElementById(`clean-confirm-${casa}-${video}`);
    if (box) {
      box.innerHTML = `<div class="card" style="margin-top:8px;border-color:#f59e0b;">
        <p style="margin:0 0 6px;">Enviar <strong>${prev.arquivos.length}</strong> arquivo(s) de 04-Material para a Lixeira?</p>
        <div style="display:flex;gap:6px;">
          <button class="hud-pill red" onclick="confirmarLimpeza('${esc(casa)}','${esc(video)}')">Confirmar envio à Lixeira</button>
          <button class="mini-btn" onclick="this.closest('.card').remove()">Cancelar</button>
        </div>
      </div>`;
    }
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.confirmarLimpeza = async (casa, video) => {
  try {
    await apiPost("/api/correio/limpar", { casa, video, simular: false });
    await refreshEstado();
    showToast("Arquivos enviados para a Lixeira com segurança!", "ok");
    openCivicDrawer("correio");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.criarCasa = async () => {
  try {
    await apiPost("/api/casa", {
      acao: "criar",
      nome: $("#nc-nome").value,
      nicho: $("#nc-nicho").value,
      idioma: $("#nc-idioma").value,
      pais: $("#nc-pais").value,
      formato: $("#nc-formato").value,
      cor: $("#nc-cor").value,
      referencias: $("#nc-refs").value,
      prompt_pauteiro: $("#nc-prompt").value,
    });
    closeCenterModal();
    await refreshEstado();
    fitToScreen();
    showToast("Nova casa construída pelo Pedreiro!", "ok");
  } catch (e) {
    showToast(e.message, "err");
  }
};

window.demolirCasaDrawer = async () => {
  try {
    const slug = $("#dem-slug").value;
    await apiPost("/api/casa", { acao: "apagar", slug, confirmacao: $("#dem-conf").value });
    closeDrawer();
    await refreshEstado();
    showToast("Casa arquivada e pastas enviadas para a Lixeira.", "warn");
  } catch (e) {
    showToast(e.message, "err");
  }
};

/* ==================== Refresh & Event Binding ==================== */
async function refreshEstado() {
  try {
    estado = await apiGet("/api/estado");
    renderHUD();
    renderSidebar();
    renderCivicRow();
    renderHouses();
  } catch (err) {
    console.error(err);
  }
}

function bindEvents() {
  const vp = $("#village-viewport");
  vp.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return;
    isDragging = true;
    didDrag = false;
    dragStart = { x: e.clientX - cam.x, y: e.clientY - cam.y };
  });
  window.addEventListener("mousemove", (e) => {
    if (!isDragging) return;
    const nx = e.clientX - dragStart.x;
    const ny = e.clientY - dragStart.y;
    if (Math.hypot(nx - cam.x, ny - cam.y) > 4) didDrag = true;
    cam.x = nx;
    cam.y = ny;
    applyCamera();
  });
  window.addEventListener("mouseup", () => {
    isDragging = false;
  });
  vp.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const rect = vp.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const factor = e.deltaY < 0 ? 1.1 : 0.9;
      const nextScale = Math.max(0.28, Math.min(2.0, cam.scale * factor));
      cam.x = mx - ((mx - cam.x) / cam.scale) * nextScale;
      cam.y = my - ((my - cam.y) / cam.scale) * nextScale;
      cam.scale = nextScale;
      applyCamera();
    },
    { passive: false }
  );

  $("#village-svg").addEventListener("click", async (e) => {
    if (didDrag) return;
    const lamp = e.target.closest("[data-toggle-casa]");
    if (lamp) {
      const slug = lamp.getAttribute("data-toggle-casa");
      const casa = (estado?.casas || []).find((c) => c.slug === slug);
      await apiPost("/api/casa", { acao: casa?.pausado ? "retomar" : "pausar", slug });
      await refreshEstado();
      showToast(`CASA ${casa?.numero || ""} ${casa?.pausado ? "ligada (ON)" : "pausada (OFF)"}.`, "info");
      return;
    }
    const newH = e.target.closest("[data-new-house]");
    if (newH) return openNewChannelModal();

    const roleEl = e.target.closest("[data-role]");
    if (roleEl) {
      openRoleDrawer(roleEl.getAttribute("data-casa"), roleEl.getAttribute("data-role"));
      return;
    }
    const widgetEl = e.target.closest("[data-widget]");
    if (widgetEl) {
      openWidgetDrawer(widgetEl.getAttribute("data-casa"), widgetEl.getAttribute("data-widget"));
      return;
    }
    const civicEl = e.target.closest("[data-civic]");
    if (civicEl) openCivicDrawer(civicEl.getAttribute("data-civic"));
  });

  $("#sidebar-list").addEventListener("click", (e) => {
    const roleEl = e.target.closest("[data-role]");
    if (roleEl) {
      const slug = roleEl.getAttribute("data-casa");
      const idx = (estado?.casas || []).findIndex((c) => c.slug === slug);
      if (idx >= 0) focusWorldPoint(40 + (idx % 3) * (HOUSE_W + HOUSE_GAP) + HOUSE_W / 2, ROW_START_Y + Math.floor(idx / 3) * ROW_STEP_Y + HOUSE_H / 2);
      openRoleDrawer(slug, roleEl.getAttribute("data-role"));
      return;
    }
    const houseHead = e.target.closest("[data-focus-casa]");
    if (houseHead) {
      const slug = houseHead.getAttribute("data-focus-casa");
      const idx = (estado?.casas || []).findIndex((c) => c.slug === slug);
      if (idx >= 0) focusWorldPoint(40 + (idx % 3) * (HOUSE_W + HOUSE_GAP) + HOUSE_W / 2, ROW_START_Y + Math.floor(idx / 3) * ROW_STEP_Y + HOUSE_H / 2);
      return;
    }
    const civicEl = e.target.closest("[data-civic]");
    if (civicEl) openCivicDrawer(civicEl.getAttribute("data-civic"));
  });

  $("#sidebar-filter").addEventListener("input", renderSidebar);
  $("#btn-caixa-aprov").addEventListener("click", openApprovalDrawer);
  $("#btn-novo-canal").addEventListener("click", openNewChannelModal);
  $("#btn-config").addEventListener("click", () => openCivicDrawer("energia"));
  $("#badge-mode").addEventListener("click", () => openCivicDrawer("energia"));
  $("#btn-enquadrar").addEventListener("click", fitToScreen);
  $("#btn-luzes").addEventListener("click", () => {
    lightsOff = !lightsOff;
    $("#night-overlay").classList.toggle("hidden", !lightsOff);
  });
  $("#btn-censura").addEventListener("click", async () => {
    await apiPost("/api/config/tema", { modo_gravacao: !isCensored() });
    await refreshEstado();
  });
  $("#btn-operario").addEventListener("click", async () => {
    const next = estado?.operario_ligado ? "desligar" : "ligar";
    await apiPost("/api/operario", { acao: next });
    await refreshEstado();
    showToast(next === "ligar" ? "Operário da Vila LIGADO!" : "Operário desligado.", next === "ligar" ? "ok" : "info");
  });
  $("#btn-ciclo-unico").addEventListener("click", async () => {
    const res = await apiPost("/api/operario", { acao: "rodar_uma" });
    await refreshEstado();
    showToast(`1 ciclo executado (${(res.resultados || []).length} tarefa(s) processada(s)).`, "ok");
  });
  $("#btn-toggle-activity").addEventListener("click", () => {
    const hidden = $("#activity-list").classList.toggle("hidden");
    $("#btn-toggle-activity").textContent = hidden ? "—" : "✕";
  });
  $("#drawer-close").addEventListener("click", closeDrawer);
  $("#cmodal-close").addEventListener("click", closeCenterModal);
  $("#center-modal").addEventListener("click", (e) => {
    if (e.target.id === "center-modal") closeCenterModal();
  });

  $("#brain-casa-select").addEventListener("change", async (e) => {
    activeBrainCasa = e.target.value;
    activeBrainConvId = "";
    await loadBrainHistory();
  });
  $("#brain-hist-select").addEventListener("change", async (e) => {
    activeBrainConvId = e.target.value;
    await loadBrainHistory();
  });
  $("#brain-send").addEventListener("click", async () => {
    const inp = $("#brain-input");
    const msg = inp.value.trim();
    if (!msg || !activeBrainCasa) return;
    inp.value = "";
    const res = await apiPost("/api/cerebro/mensagem", { casa: activeBrainCasa, conversa_id: activeBrainConvId, mensagem: msg });
    activeBrainConvId = res.conversa.id;
    await loadBrainHistory();
    await refreshEstado();
  });
  $("#brain-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") $("#brain-send").click();
  });
  [
    ["#brain-send-pauteiro", "enviar_pauteiro", "Ideias enviadas ao Pauteiro!"],
    ["#brain-send-shorts", "pedir_shorts", "Pedido enviado ao Shorteiro!"],
    ["#brain-send-medico", "mandar_medico", "Pedido agendado no Consultório!"],
    ["#brain-save-close", "encerrar_guardar", "Conversa guardada na memória da casa!"],
  ].forEach(([sel, acao, msg]) => {
    $(sel).addEventListener("click", async () => {
      await apiPost("/api/cerebro/acao", { casa: activeBrainCasa, conversa_id: activeBrainConvId, acao });
      await refreshEstado();
      showToast(msg, "ok");
      if (acao === "encerrar_guardar") $("#brain-overlay").classList.add("hidden");
    });
  });
  $("#brain-minimize").addEventListener("click", () => $("#brain-overlay").classList.add("hidden"));
  $("#brain-close").addEventListener("click", () => $("#brain-overlay").classList.add("hidden"));
}

bindEvents();
window.addEventListener("resize", fitToScreen);
refreshEstado().then(() => requestAnimationFrame(fitToScreen));
setInterval(refreshEstado, 3000);
requestAnimationFrame(animateCars);

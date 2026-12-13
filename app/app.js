const CIVIC_WIDTH = 1640;
const HOUSE_W = 485;
const HOUSE_H = 290;
const HOUSE_GAP = 24;
const ROW_START_Y = 348;
const ROW_STEP_Y = 392;

const ONE_PIECE_ROSTER = {
  operador:      { char: "Shanks",   funcao: "Operador",      cor: "#dc2626", pill: "#991b1b", skin: "#f6c9a0", hair: "#dc2626", shirt: "#f8fafc", coat: "#111827", pants: "#334155", style: "shanks" },
  pauteiro:      { char: "Luffy",    funcao: "Pauteiro",      cor: "#ef4444", pill: "#b91c1c", skin: "#f6c9a0", hair: "#111827", shirt: "#dc2626", coat: "#dc2626", pants: "#2563eb", style: "luffy" },
  roteirista:    { char: "Robin",    funcao: "Roteirista",    cor: "#a855f7", pill: "#6d28d9", skin: "#f8d3b4", hair: "#1e1b4b", shirt: "#7c3aed", coat: "#5b21b6", pants: "#312e81", style: "robin" },
  narrador:      { char: "Brook",    funcao: "Narrador",      cor: "#fb923c", pill: "#1e293b", skin: "#f8fafc", hair: "#0f172a", shirt: "#1e293b", coat: "#0f172a", pants: "#0f172a", style: "brook" },
  designer:      { char: "Usopp",    funcao: "Designer",      cor: "#eab308", pill: "#a16207", skin: "#e7b285", hair: "#18181b", shirt: "#ca8a04", coat: "#854d0e", pants: "#713f12", style: "usopp" },
  editor:        { char: "Franky",   funcao: "Editor",        cor: "#38bdf8", pill: "#0284c7", skin: "#f3c59b", hair: "#38bdf8", shirt: "#ef4444", coat: "#0ea5e9", pants: "#1e293b", style: "franky" },
  auditor:       { char: "Zoro",     funcao: "Auditor",       cor: "#22c55e", pill: "#15803d", skin: "#f3c59b", hair: "#22c55e", shirt: "#15803d", coat: "#14532d", pants: "#111827", style: "zoro" },
  cacador:       { char: "Nami",     funcao: "Caçadora",      cor: "#f97316", pill: "#c2410c", skin: "#f8d3b4", hair: "#f97316", shirt: "#38bdf8", coat: "#0284c7", pants: "#1d4ed8", style: "nami" },
  viabilidade:   { char: "Law",      funcao: "Viabilidade",   cor: "#facc15", pill: "#334155", skin: "#f3c59b", hair: "#111827", shirt: "#facc15", coat: "#111827", pants: "#1e3a8a", style: "law" },
  cerebro:       { char: "Vegapunk", funcao: "Cérebro",       cor: "#ec4899", pill: "#be185d", skin: "#f6c9a0", hair: "#e2e8f0", shirt: "#f8fafc", coat: "#cbd5e1", pants: "#475569", style: "vegapunk" },
  estrategista:  { char: "Vegapunk", funcao: "Cérebro",       cor: "#ec4899", pill: "#be185d", skin: "#f6c9a0", hair: "#e2e8f0", shirt: "#f8fafc", coat: "#cbd5e1", pants: "#475569", style: "vegapunk" },
  bibliotecario: { char: "Rayleigh", funcao: "Bibliotecário", cor: "#818cf8", pill: "#4338ca", skin: "#f3c59b", hair: "#e2e8f0", shirt: "#e2e8f0", coat: "#6366f1", pants: "#334155", style: "rayleigh" },
  carteiro:      { char: "Sanji",    funcao: "Carteiro",      cor: "#3b82f6", pill: "#1d4ed8", skin: "#f8d3b4", hair: "#facc15", shirt: "#0f172a", coat: "#0f172a", pants: "#020617", style: "sanji" },
  pedreiro:      { char: "Jinbe",    funcao: "Pedreiro",      cor: "#f59e0b", pill: "#b45309", skin: "#60a5fa", hair: "#0f172a", shirt: "#f59e0b", coat: "#ea580c", pants: "#1e3a8a", style: "jinbe" },
  analista:      { char: "Mihawk",   funcao: "Analista",      cor: "#94a3b8", pill: "#7f1d1d", skin: "#f6c9a0", hair: "#111827", shirt: "#7f1d1d", coat: "#18181b", pants: "#111827", style: "mihawk" },
  demolidor:     { char: "Garp",     funcao: "Demolidor",     cor: "#ef4444", pill: "#991b1b", skin: "#e7b285", hair: "#cbd5e1", shirt: "#f8fafc", coat: "#e2e8f0", pants: "#334155", style: "garp" },
  shorteiro:     { char: "Ace",      funcao: "Shorteiro",     cor: "#fb923c", pill: "#c2410c", skin: "#f3c59b", hair: "#111827", shirt: "#f3c59b", coat: "#ea580c", pants: "#111827", style: "ace" },
  medico:        { char: "Chopper",  funcao: "Médico",        cor: "#f472b6", pill: "#be123c", skin: "#d99b66", hair: "#92400e", shirt: "#f43f5e", coat: "#be123c", pants: "#78350f", style: "chopper" },
  organizador:   { char: "Sabo",     funcao: "Organizador",   cor: "#14b8a6", pill: "#0f766e", skin: "#f8d3b4", hair: "#fde047", shirt: "#1d4ed8", coat: "#1e3a8a", pants: "#0f172a", style: "sabo" },
};

function getCharMeta(role) {
  const c = ONE_PIECE_ROSTER[role] || ONE_PIECE_ROSTER.pauteiro;
  return { ...c, nome: `${c.char} - ${c.funcao}` };
}

const ROLE_META = {
  designer: getCharMeta("designer"),
  pauteiro: getCharMeta("pauteiro"),
  roteirista: getCharMeta("roteirista"),
  narrador: getCharMeta("narrador"),
  editor: getCharMeta("editor"),
  auditor: getCharMeta("auditor"),
};

const ZOOM_STEPS = [0.4, 0.5, 0.6, 0.75, 1, 1.25, 1.5, 2];
const SKIN_TONES = ["#f6d3b3", "#e8b98f", "#d09a6a", "#a66b3f", "#7c4a26"];
const HAIR_COLORS = ["#2b1b12", "#4a2c17", "#111827", "#5b3a1e", "#8a5a2b", "#3f3f46"];
const STATE_META = {
  fazendo: { label: "trabalhando", balloon: "", color: "#38bdf8" },
  aguardando_aprovacao: { label: "seu OK", balloon: "!", color: "#f59e0b" },
  fila: { label: "na fila", balloon: "…", color: "#64748b" },
  esperando_energia: { label: "sem energia", balloon: "…", color: "#f59e0b" },
  falhou: { label: "falhou", balloon: "✖", color: "#ef4444" },
  parcial: { label: "revisar", balloon: "…", color: "#f97316" },
  ocioso: { label: "livre", balloon: "", color: "#22c55e" },
  dormindo: { label: "dormindo", balloon: "zZ", color: "#64748b" },
  pausado: { label: "pausado", balloon: "zZ", color: "#475569" },
};

function hashStr(text) {
  let h = 2166136261;
  const s = String(text || "");
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

function pickTextColor(hex) {
  const m = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(String(hex || ""));
  if (!m) return "#ffffff";
  const canais = [m[1], m[2], m[3]].map((v) => {
    const c = parseInt(v, 16) / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  const lum = 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2];
  return lum > 0.3 ? "#0f172a" : "#ffffff";
}

function stateMeta(status) {
  return STATE_META[status] || STATE_META.ocioso;
}

function civicStatus(papel, fallback) {
  const tasks = (estado?.fila || []).filter((t) => t.papel === papel);
  const last = tasks[tasks.length - 1];
  if (last && ["fazendo", "aguardando_aprovacao", "fila", "esperando_energia", "falhou", "parcial"].includes(last.estado)) {
    return last.estado;
  }
  return fallback || "ocioso";
}

let estado = null;
let cam = { x: 20, y: 20, scale: 0.72 };
let isDragging = false;
let dragStart = { x: 0, y: 0 };
let didDrag = false;
let currentDrawer = null;
let activeBrainCasa = "";
let activeBrainConvId = "";
let lightsOff = false;
let nightManual = false;
let lastApprovalCount = 0;
let audioCtx = null;
let liveLogTimer = null;
let deliveries = [];
let seenDeliverIds = new Set();
let firstStateLoad = true;
let pendingCleanTarget = null;
let refreshing = false;
const approvalsInFlight = new Set();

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
  el.setAttribute("role", tipo === "err" ? "alert" : "status");
  el.textContent = message;
  el.addEventListener("click", () => el.remove());
  box.appendChild(el);
  const ms = tipo === "err" ? 9000 : tipo === "warn" ? 6500 : 4200;
  setTimeout(() => el.remove(), ms);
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

async function readApiResponse(r) {
  const text = await r.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (_) {
      data = { erro: text.slice(0, 300) };
    }
  }
  if (!r.ok) throw new Error(data.erro || `Erro HTTP ${r.status}`);
  return data;
}

async function apiGet(url) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 20000);
  try {
    const r = await fetch(url, { cache: "no-store", signal: ctrl.signal });
    return await readApiResponse(r);
  } catch (e) {
    if (e.name === "AbortError") throw new Error("O servidor demorou demais para responder.");
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

function getCsrfToken() {
  const meta = document.querySelector('meta[name="vila-csrf"]');
  return (meta && meta.getAttribute("content")) || estado?.csrf_token || "";
}

async function waitBgJob(jobId, maxWaitMs = 900000) {
  const deadline = Date.now() + maxWaitMs;
  while (Date.now() < deadline) {
    await new Promise((res) => setTimeout(res, 650));
    const job = await apiGet(`/api/job?id=${encodeURIComponent(jobId)}`);
    if (job.estado === "concluido") {
      const res = job.resultado || {};
      if (res && res.ok === false && res.erro) throw new Error(res.erro);
      return res;
    }
    if (job.estado === "erro") {
      throw new Error(job.erro || "Erro ao executar operação em segundo plano.");
    }
  }
  throw new Error("A operação em segundo plano demorou demais.");
}

async function apiPost(url, body, timeoutMs = 45000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const headers = { "Content-Type": "application/json" };
    const csrf = getCsrfToken();
    if (csrf) headers["X-Vila-CSRF"] = csrf;
    const r = await fetch(url, {
      method: "POST",
      headers,
      body: JSON.stringify(body || {}),
      signal: ctrl.signal,
    });
    const data = await readApiResponse(r);
    if (r.status === 202 && data?.assincrono && data?.job_id) {
      clearTimeout(timer);
      return await waitBgJob(data.job_id);
    }
    return data;
  } catch (e) {
    if (e.name === "AbortError") throw new Error("A operação demorou demais. Verifique o operário e tente de novo.");
    throw e;
  } finally {
    clearTimeout(timer);
  }
}

async function withBusy(btn, fn, busyLabel) {
  const el = typeof btn === "string" ? $(btn) : btn;
  if (!el) return fn();
  if (el.dataset.busy === "1") return;
  el.dataset.busy = "1";
  const old = el.textContent;
  el.disabled = true;
  el.style.opacity = ".6";
  if (busyLabel) el.textContent = busyLabel;
  try {
    return await fn();
  } finally {
    el.disabled = false;
    el.style.opacity = "";
    el.textContent = old;
    delete el.dataset.busy;
  }
}

/* ==================== Camera Pan & Zoom ==================== */
function applyCamera() {
  const g = $("#world-transform");
  if (g) g.setAttribute("transform", `translate(${cam.x.toFixed(1)}, ${cam.y.toFixed(1)}) scale(${cam.scale.toFixed(3)})`);
  const far = cam.scale < 0.55;
  document.body.classList.toggle("zoom-far", far);
  const zl = $("#zoom-label");
  if (zl) zl.textContent = `${Math.round(cam.scale * 100)}%`;
}

function focusHouse(slug) {
  const idx = (estado?.casas || []).findIndex((c) => c.slug === slug);
  if (idx < 0) return;
  cam.scale = Math.max(cam.scale, 0.75);
  focusWorldPoint(40 + (idx % 3) * (HOUSE_W + HOUSE_GAP) + HOUSE_W / 2, ROW_START_Y + Math.floor(idx / 3) * ROW_STEP_Y + HOUSE_H / 2);
}

function isNightHour() {
  const h = new Date().getHours();
  return h >= 19 || h < 6;
}

function applyNight(on) {
  lightsOff = Boolean(on);
  document.body.classList.toggle("night-mode", lightsOff);
  const ov = $("#night-overlay");
  if (ov) ov.classList.toggle("hidden", !lightsOff);
  const btn = $("#btn-luzes");
  if (btn) btn.textContent = lightsOff ? "☀ Dia" : "🌙 Noite";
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

/* ==================== One Piece Pixel Sprite Helpers ==================== */
function svgOnePieceFeatures(style, hair) {
  switch (style) {
    case "shanks":
      return `
        <rect x="-6" y="-29" width="12" height="5" fill="#dc2626"/>
        <rect x="-6" y="-25" width="3" height="5" fill="#dc2626"/>
        <rect x="3" y="-25" width="3" height="4" fill="#dc2626"/>
        <rect x="1" y="-24" width="1" height="4" fill="#991b1b"/>
        <rect x="3" y="-24" width="1" height="4" fill="#991b1b"/>
        <rect x="-7" y="-17" width="3" height="10" fill="#111827"/>
        <rect x="4" y="-17" width="3" height="10" fill="#111827"/>`;
    case "luffy":
      return `
        <rect x="-9" y="-27" width="18" height="3" fill="#facc15" stroke="#a16207" stroke-width=".6"/>
        <rect x="-6" y="-31" width="12" height="4.5" fill="#facc15" stroke="#a16207" stroke-width=".6"/>
        <rect x="-6" y="-28" width="12" height="1.8" fill="#dc2626"/>
        <rect x="1" y="-21" width="3" height="1" fill="#7c2d12"/>`;
    case "zoro":
      return `
        <rect x="-6" y="-29" width="12" height="5" fill="#22c55e"/>
        <rect x="-5" y="-31" width="3" height="2" fill="#22c55e"/>
        <rect x="0" y="-31" width="4" height="2" fill="#22c55e"/>
        <rect x="5" y="-13" width="5" height="1.6" fill="#facc15"/>
        <rect x="5" y="-11" width="5" height="1.6" fill="#e2e8f0"/>
        <rect x="6" y="-9.5" width="3" height="6" fill="#14532d"/>`;
    case "robin":
      return `
        <rect x="-6" y="-29" width="12" height="5" fill="#1e1b4b"/>
        <rect x="-7" y="-25" width="3" height="11" fill="#1e1b4b"/>
        <rect x="4" y="-25" width="3" height="11" fill="#1e1b4b"/>
        <rect x="-5" y="-28" width="10" height="2" fill="#38bdf8" opacity=".85"/>`;
    case "brook":
      return `
        <rect x="-8" y="-33" width="16" height="9" rx="4" fill="#0f172a"/>
        <rect x="-5" y="-35" width="10" height="3" fill="#334155"/>
        <rect x="-3" y="-19.5" width="6" height="2" fill="#0f172a"/>
        <rect x="-2" y="-19.5" width="1" height="2" fill="#f8fafc"/>
        <rect x="1" y="-19.5" width="1" height="2" fill="#f8fafc"/>
        <rect x="-2" y="-16" width="4" height="2.5" fill="#ef4444"/>`;
    case "usopp":
      return `
        <rect x="-7" y="-30" width="14" height="6" fill="#18181b"/>
        <rect x="-6" y="-27" width="12" height="3" fill="#78350f"/>
        <rect x="-4.5" y="-26.5" width="3.5" height="2.2" fill="#38bdf8"/>
        <rect x="1" y="-26.5" width="3.5" height="2.2" fill="#38bdf8"/>
        <rect x="-1" y="-21.5" width="5" height="1.6" fill="#e7b285" stroke="#9a5b3b" stroke-width=".5"/>`;
    case "franky":
      return `
        <rect x="-5" y="-33" width="10" height="7" fill="#38bdf8"/>
        <rect x="-3" y="-34" width="6" height="2" fill="#7dd3fc"/>
        <rect x="-5.5" y="-24" width="11" height="2.8" fill="#0f172a"/>
        <rect x="-2" y="-15" width="4" height="2" fill="#facc15"/>`;
    case "chopper":
      return `
        <rect x="-8" y="-32" width="16" height="7" rx="1" fill="#f472b6" stroke="#9d174d" stroke-width=".6"/>
        <rect x="-9" y="-26" width="18" height="2.2" fill="#f472b6"/>
        <rect x="-1" y="-31" width="2" height="5" fill="#ffffff"/>
        <rect x="-2.5" y="-29.5" width="5" height="2" fill="#ffffff"/>
        <rect x="-10" y="-31" width="2" height="5" fill="#78350f"/>
        <rect x="8" y="-31" width="2" height="5" fill="#78350f"/>
        <rect x="-1" y="-21" width="2" height="2" fill="#2563eb"/>`;
    case "nami":
      return `
        <rect x="-6" y="-29" width="12" height="5" fill="#f97316"/>
        <rect x="-7" y="-25" width="3" height="11" fill="#f97316"/>
        <rect x="4" y="-25" width="3" height="11" fill="#f97316"/>
        <rect x="-10" y="-15" width="4" height="5" fill="#fef08a" stroke="#a16207" stroke-width=".5"/>`;
    case "law":
      return `
        <rect x="-7" y="-31" width="14" height="6.5" rx="2" fill="#f8fafc" stroke="#334155" stroke-width=".7"/>
        <rect x="-4" y="-29" width="2" height="2" fill="#0f172a"/>
        <rect x="2" y="-29.5" width="2" height="2" fill="#0f172a"/>
        <rect x="-1" y="-27" width="2" height="1.8" fill="#0f172a"/>
        <rect x="-1" y="-19" width="2" height="1.8" fill="#111827"/>`;
    case "vegapunk":
      return `
        <rect x="-6" y="-34" width="12" height="7.5" rx="3" fill="#ef4444" stroke="#991b1b" stroke-width=".7"/>
        <rect x="-1" y="-36" width="2" height="2.5" fill="#78350f"/>
        <rect x="1" y="-35.5" width="3" height="1.5" fill="#22c55e"/>
        <rect x="-4" y="-23" width="8" height="2" fill="#38bdf8" opacity=".8"/>`;
    case "rayleigh":
      return `
        <rect x="-7" y="-29" width="14" height="5" fill="#e2e8f0"/>
        <rect x="-7" y="-25" width="2.5" height="9" fill="#cbd5e1"/>
        <rect x="4.5" y="-25" width="2.5" height="9" fill="#cbd5e1"/>
        <rect x="-5" y="-24" width="4" height="3" fill="none" stroke="#0f172a" stroke-width=".9"/>
        <rect x="1" y="-24" width="4" height="3" fill="none" stroke="#0f172a" stroke-width=".9"/>
        <rect x="-4" y="-19.5" width="8" height="2.5" fill="#e2e8f0"/>`;
    case "sanji":
      return `
        <rect x="-6" y="-29" width="12" height="5" fill="#facc15"/>
        <rect x="0" y="-25" width="5" height="4.5" fill="#facc15"/>
        <rect x="-1" y="-16" width="2" height="6" fill="#38bdf8"/>`;
    case "jinbe":
      return `
        <rect x="-6" y="-28" width="12" height="4" fill="#0f172a"/>
        <rect x="-2" y="-32" width="4" height="4" fill="#0f172a"/>
        <rect x="-4" y="-20" width="8" height="2.2" fill="#0f172a"/>
        <rect x="-4" y="-16" width="8" height="1.5" fill="#ef4444"/>`;
    case "mihawk":
      return `
        <rect x="-10" y="-27" width="20" height="2.5" fill="#18181b"/>
        <rect x="-6" y="-31" width="12" height="4.5" fill="#18181b"/>
        <rect x="3" y="-32" width="6" height="2.4" fill="#f8fafc"/>
        <rect x="-4" y="-23" width="2" height="2" fill="#facc15"/>
        <rect x="2" y="-23" width="2" height="2" fill="#facc15"/>
        <rect x="-2" y="-19" width="4" height="1.5" fill="#111827"/>`;
    case "garp":
      return `
        <rect x="-6" y="-29" width="12" height="5" fill="#cbd5e1"/>
        <rect x="-4" y="-19.5" width="8" height="2" fill="#cbd5e1"/>
        <rect x="-8" y="-17" width="3" height="2" fill="#facc15"/>
        <rect x="5" y="-17" width="3" height="2" fill="#facc15"/>`;
    case "ace":
      return `
        <rect x="-9" y="-27" width="18" height="2.6" fill="#f97316" stroke="#9a3412" stroke-width=".6"/>
        <rect x="-6" y="-31" width="12" height="4.5" fill="#f97316"/>
        <rect x="-3.5" y="-29" width="2.5" height="2" fill="#ef4444"/>
        <rect x="1" y="-29" width="2.5" height="2" fill="#ef4444"/>
        <rect x="-4" y="-17" width="8" height="2" fill="#ef4444"/>`;
    case "sabo":
      return `
        <rect x="-8" y="-27" width="16" height="2.2" fill="#1e293b"/>
        <rect x="-6" y="-32" width="12" height="5.5" fill="#1e293b"/>
        <rect x="-4.5" y="-29.5" width="3.5" height="2.2" fill="#38bdf8"/>
        <rect x="1" y="-29.5" width="3.5" height="2.2" fill="#38bdf8"/>
        <rect x="-6" y="-25" width="2" height="4" fill="#fde047"/>
        <rect x="4" y="-25" width="2" height="4" fill="#fde047"/>`;
    default:
      return `<rect x="-6" y="-29" width="12" height="5" fill="${hair}"/>`;
  }
}

function svgBalloon(status, x, y) {
  const meta = stateMeta(status);
  if (!meta.balloon) return "";
  const ball = status === "aguardando_aprovacao" || status === "parcial" ? "balloon-wait" : status === "falhou" ? "balloon-fail" : "balloon-idle";
  const fontSize = meta.balloon === "zZ" ? 7.5 : 10;
  return `
    <g class="state-balloon ${ball}" transform="translate(${x}, ${y - 40})">
      <rect x="-9" y="-14" width="18" height="15" rx="4" fill="${meta.color}" stroke="#0f172a" stroke-width="1"/>
      <path d="M -3 1 L 0 5 L 3 1" fill="${meta.color}" stroke="#0f172a" stroke-width="1" stroke-linejoin="round"/>
      <text x="0" y="-2.5" text-anchor="middle" font-size="${fontSize}" font-weight="900" fill="${pickTextColor(meta.color)}">${esc(meta.balloon)}</text>
    </g>`;
}

function svgPixelNpc(x, y, opts) {
  const o = opts || {};
  const status = o.status || "ocioso";
  const role = o.role || "pauteiro";
  const ch = ONE_PIECE_ROSTER[role] || ONE_PIECE_ROSTER.pauteiro;
  const h = hashStr(o.seed || role || "npc");
  const skin = ch.skin;
  const hair = ch.hair;
  const shirt = ch.shirt;
  const coat = ch.coat;
  const pants = ch.pants;
  const sleeping = status === "dormindo" || status === "pausado";
  const typing = status === "fazendo";
  const waiting = status === "aguardando_aprovacao";
  const failed = status === "falhou";
  const animClass = sleeping ? "npc-sleep" : typing ? "npc-type" : waiting ? "npc-wave" : failed ? "npc-fail" : "npc-breathe";
  const delay = (-(h % 900) / 1000).toFixed(2);
  const stroke = "#0f172a";

  let arms = `
    <rect x="-8" y="-16" width="3" height="8" rx="1" fill="${skin}"/>
    <rect x="5" y="-16" width="3" height="8" rx="1" fill="${skin}"/>`;
  if (typing) {
    arms = `
      <rect x="-8" y="-15" width="5" height="2.6" rx="1" fill="${skin}" class="arm arm-l"/>
      <rect x="3" y="-15" width="5" height="2.6" rx="1" fill="${skin}" class="arm arm-r"/>`;
  } else if (waiting) {
    arms = `
      <rect x="-8" y="-16" width="3" height="7" rx="1" fill="${skin}"/>
      <g class="arm arm-wave"><rect x="5" y="-23" width="3" height="8" rx="1" fill="${skin}"/><rect x="5" y="-25" width="3" height="3" rx="1" fill="${skin}"/></g>`;
  } else if (failed) {
    arms = `
      <rect x="-8" y="-16" width="3" height="7" rx="1" fill="${skin}"/>
      <rect x="5" y="-25" width="3" height="9" rx="1" fill="${skin}"/>
      <rect x="2" y="-25" width="4" height="3" rx="1" fill="${skin}"/>`;
  } else if (sleeping) {
    arms = `
      <rect x="-9" y="-13" width="5" height="3" rx="1" fill="${skin}"/>
      <rect x="4" y="-13" width="5" height="3" rx="1" fill="${skin}"/>`;
  }

  const eyes = sleeping
    ? `<rect x="-4" y="-23" width="3" height="1" fill="${stroke}"/><rect x="1" y="-23" width="3" height="1" fill="${stroke}"/>`
    : `<rect x="-4" y="-23" width="2" height="2" fill="${stroke}"/><rect x="2" y="-23" width="2" height="2" fill="${stroke}"/>`;

  return `
    <g transform="translate(${x}, ${y}) scale(1.12)">
      <g class="npc-sprite ${animClass}" style="animation-delay:${delay}s">
        <ellipse cx="0" cy="0.5" rx="9" ry="2.4" fill="rgba(0,0,0,0.2)"/>
        <rect x="-5" y="-7" width="4" height="7" fill="${pants}" stroke="${stroke}" stroke-width=".7"/>
        <rect x="1" y="-7" width="4" height="7" fill="${pants}" stroke="${stroke}" stroke-width=".7"/>
        <rect x="-5" y="-2" width="4" height="2" rx="1" fill="#1f2937"/>
        <rect x="1" y="-2" width="4" height="2" rx="1" fill="#1f2937"/>
        <rect x="-6.5" y="-17" width="13" height="10" rx="2" fill="${coat}" stroke="${stroke}" stroke-width="1"/>
        <rect x="-3.5" y="-17" width="7" height="10" fill="${shirt}"/>
        ${arms}
        <rect x="-5" y="-27" width="10" height="10" rx="2" fill="${skin}" stroke="${stroke}" stroke-width="1"/>
        ${eyes}
        <rect x="-1.5" y="-19.5" width="3" height="1" rx=".5" fill="#9a5b3b" opacity=".65"/>
        ${svgOnePieceFeatures(ch.style, hair)}
      </g>
    </g>`;
}

function svgFence(x, y, posts) {
  const n = Math.max(2, posts || 5);
  const w = (n - 1) * 18;
  let ps = "";
  for (let i = 0; i < n; i++) {
    ps += `<rect x="${i * 18}" y="-11" width="4" height="12" fill="#8b5a2b" stroke="#451a03" stroke-width=".7"/>`;
  }
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="0" y="-9" width="${w + 4}" height="3" fill="#a87448" stroke="#451a03" stroke-width=".7"/>
      <rect x="0" y="-4" width="${w + 4}" height="3" fill="#a87448" stroke="#451a03" stroke-width=".7"/>
      ${ps}
    </g>`;
}

function svgHayBale(x, y) {
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="-12" y="-10" width="24" height="12" rx="2" fill="#eab308" stroke="#854d0e" stroke-width="1.2"/>
      <rect x="-10" y="-8" width="20" height="3" fill="#fde047" opacity=".7"/>
      <line x1="-5" y1="-10" x2="-5" y2="2" stroke="#a16207" stroke-width="1.4"/>
      <line x1="5" y1="-10" x2="5" y2="2" stroke="#a16207" stroke-width="1.4"/>
    </g>`;
}

function svgFlowerPatch(x, y, variant) {
  const c1 = ["#f472b6", "#fde047", "#fb923c", "#60a5fa"][variant % 4];
  const c2 = ["#fde047", "#f8fafc", "#f472b6", "#fde047"][variant % 4];
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="-8" y="-3" width="16" height="5" rx="2" fill="#3f8f3a" opacity=".7"/>
      <rect x="-6" y="-5" width="3" height="3" fill="${c1}"/>
      <rect x="1" y="-4" width="3" height="3" fill="${c2}"/>
      <rect x="5" y="-6" width="3" height="3" fill="${c1}"/>
    </g>`;
}

function svgPixelTree(x, y, variant) {
  const s = 0.86 + ((variant || 0) % 3) * 0.07;
  const copa = ["#2e7d32", "#2f7a35", "#357f39"][(variant || 0) % 3];
  return `
    <g transform="translate(${x}, ${y}) scale(${s})">
      <rect x="-3" y="2" width="6" height="14" fill="#6b3f21" stroke="#451a03" stroke-width="1"/>
      <rect x="-12" y="-12" width="24" height="18" rx="3" fill="${copa}" stroke="#1b5e20" stroke-width="1.2"/>
      <rect x="-8" y="-19" width="16" height="10" rx="2" fill="#43a047"/>
      <rect x="-4" y="-16" width="4" height="4" fill="#66bb6a"/>
      <rect x="3" y="-8" width="3" height="3" fill="#81c784" opacity=".8"/>
    </g>`;
}

function svgBush(x, y, variant) {
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="-7" y="-5" width="14" height="7" rx="3" fill="${variant % 2 ? "#3f8f3a" : "#469132"}" stroke="#245a20" stroke-width="1"/>
      <rect x="-4" y="-8" width="8" height="4" rx="2" fill="#4fa347"/>
    </g>`;
}

function svgLamp(x, y) {
  return `
    <g transform="translate(${x}, ${y})">
      <circle cx="0" cy="-23" r="13" fill="#fde047" opacity=".22" class="lamp-glow"/>
      <rect x="-1" y="-18" width="2" height="18" fill="#334155"/>
      <rect x="-4" y="-25" width="8" height="7" rx="1" fill="#fbbf24" stroke="#78350f" stroke-width="1"/>
      <rect x="-3" y="-24" width="6" height="5" fill="#fef08a" class="lamp-core"/>
    </g>`;
}

function svgBench(x, y) {
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="-14" y="2" width="28" height="4" fill="#92400e" stroke="#451a03" stroke-width="1"/>
      <rect x="-14" y="-2" width="28" height="3" fill="#a16207" stroke="#451a03" stroke-width=".8"/>
      <rect x="-11" y="6" width="3" height="5" fill="#451a03"/>
      <rect x="8" y="6" width="3" height="5" fill="#451a03"/>
    </g>`;
}

/* ==================== Render Village SVG ==================== */
let roadsSig = "";

function computeRoadYs(numHouseRows) {
  const ys = [258];
  for (let r = 0; r < numHouseRows; r++) {
    ys.push(ROW_START_Y + (r + 1) * HOUSE_H + r * 102 + 12);
  }
  return ys;
}

function renderRoadsAndTrees(numHouseRows) {
  const roads = $("#roads-layer");
  const trees = $("#trees-layer");
  if (!roads || !trees) return;
  const sig = `rows:${numHouseRows}`;
  if (sig === roadsSig) return;
  roadsSig = sig;

  const roadYs = computeRoadYs(numHouseRows);
  const worldBottom = roadYs[roadYs.length - 1] + 95;
  const creekX = 1648;

  // Riozinho da fazenda na margem direita com margem de areia/terra
  const creekHtml = `
    <g>
      <rect x="${creekX - 8}" y="20" width="68" height="${worldBottom}" rx="8" fill="#b48b56"/>
      <rect x="${creekX}" y="20" width="52" height="${worldBottom}" rx="6" fill="url(#farm-water)" stroke="#1e6fa3" stroke-width="2"/>
    </g>`;

  const roadsHtml =
    creekHtml +
    roadYs
      .map((ry, ri) => {
        // Pontezinha de madeira onde a estrada de terra cruza o riozinho
        const bridge = `
          <g transform="translate(${creekX - 10}, ${ry - 2})">
            <rect x="0" y="0" width="72" height="44" fill="#8b5a2b" stroke="#451a03" stroke-width="1.5"/>
            ${Array.from({ length: 8 }, (_, p) => `<line x1="${p * 9 + 4}" y1="2" x2="${p * 9 + 4}" y2="42" stroke="#5c3818" stroke-width="1.2"/>`).join("")}
            <rect x="0" y="-3" width="72" height="4" fill="#a87448" stroke="#451a03" stroke-width="1"/>
            <rect x="0" y="43" width="72" height="4" fill="#a87448" stroke="#451a03" stroke-width="1"/>
          </g>`;
        const lampX = [];
        for (let x = 110; x <= 1540; x += 240) lampX.push(x);
        const lamps = lampX
          .map((x, i) => `${svgLamp(x, ry + 56)}${i % 2 === 0 ? svgBush(x + 52, ry + 50, i) : svgFlowerPatch(x + 56, ry + 52, i + ri)}`)
          .join("");
        return `
          <g>
            <rect x="16" y="${ry - 6}" width="1624" height="52" rx="4" fill="#9c7140"/>
            <rect x="18" y="${ry}" width="1620" height="40" fill="url(#dirt-road)"/>
            <line x1="18" y1="${ry + 1}" x2="1638" y2="${ry + 1}" stroke="#7c552b" stroke-width="2"/>
            <line x1="18" y1="${ry + 39}" x2="1638" y2="${ry + 39}" stroke="#7c552b" stroke-width="2"/>
            ${bridge}
            ${lamps}
          </g>`;
      })
      .join("");

  let treeHtml = "";
  // Cerca de fazenda no topo da vila
  for (let fx = 36; fx <= 1560; fx += 140) {
    treeHtml += svgFence(fx, 28, 6);
  }
  roadYs.forEach((ry, ri) => {
    const base = ry + 70;
    for (let x = 110; x <= 1540; x += 190) {
      const seed = hashStr(`tree-${ri}-${x}`);
      treeHtml += svgPixelTree(x + (seed % 25), base, seed);
      if (seed % 3 === 0 && x + 68 < 1540) treeHtml += svgHayBale(x + 68, base + 4);
      else if (seed % 4 === 0 && x + 70 < 1540) treeHtml += svgBench(x + 74, base + 4);
      if (x + 110 < 1520) treeHtml += svgFence(x + 102, base + 6, 4);
    }
  });
  for (let r = 0; r < numHouseRows; r++) {
    const yy = ROW_START_Y + r * ROW_STEP_Y + 170;
    treeHtml += svgPixelTree(16, yy, 1);
    treeHtml += svgHayBale(18, yy + 48);
    treeHtml += svgPixelTree(1716, yy + 20, 2);
    treeHtml += svgFlowerPatch(1712, yy + 62, r);
  }
  trees.innerHTML = treeHtml;
  roads.innerHTML = roadsHtml;
}

let civicSig = "";

function svgCivicNpc(x, y, role, status, customLabel) {
  const meta = getCharMeta(role);
  const label = customLabel || meta.nome;
  const w = Math.max(54, String(label).length * 4.8 + 10);
  return `
    <g class="civic-npc">
      ${svgPixelNpc(x, y, { role, status, seed: role })}
      ${svgBalloon(status, x, y)}
      <g class="civic-label" transform="translate(${x}, ${y + 7})">
        <rect x="${(-w / 2).toFixed(1)}" y="0" width="${w.toFixed(1)}" height="11.5" rx="5" fill="${esc(meta.pill)}" stroke="#0f172a" stroke-width=".8"/>
        <text x="0" y="8.4" text-anchor="middle" font-size="7.8" font-weight="800" fill="#ffffff">${esc(label)}</text>
      </g>
    </g>`;
}

function svgBed(x, y, occupied) {
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="0" y="3" width="24" height="12" rx="2" fill="#f8fafc" stroke="#94a3b8" stroke-width="1"/>
      <rect x="1" y="10" width="22" height="4" rx="1" fill="${occupied ? "#fca5a5" : "#cbd5e1"}"/>
      <rect x="2" y="5" width="6" height="4" rx="1" fill="#e2e8f0" stroke="#cbd5e1" stroke-width=".5"/>
      ${
        occupied
          ? `<circle cx="17" cy="8" r="3" fill="#fde68a" stroke="#92400e" stroke-width=".6"/><rect x="14" y="11" width="7" height="3.5" fill="#ef4444"/>`
          : `<rect x="14" y="10" width="7" height="3" fill="#e2e8f0"/>`
      }
    </g>`;
}

function svgCalendar(x, y) {
  const hoje = new Date();
  const ano = hoje.getFullYear();
  const mes = hoje.getMonth();
  const dias = new Date(ano, mes + 1, 0).getDate();
  const primeiro = new Date(ano, mes, 1).getDay();
  const nomes = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"];
  let cells = "";
  for (let i = 0; i < 28; i++) {
    const dia = i - primeiro + 1;
    const valido = dia >= 1 && dia <= dias;
    const cx = x + 4 + (i % 7) * 14;
    const cy = y + 20 + Math.floor(i / 7) * 11;
    const ehHoje = valido && dia === hoje.getDate();
    cells += `<rect x="${cx}" y="${cy}" width="11" height="8" rx="1" fill="${ehHoje ? "#14b8a6" : valido ? "#e2e8f0" : "#f1f5f9"}" stroke="${ehHoje ? "#0f766e" : "#cbd5e1"}" stroke-width=".5"/>`;
    if (valido && dias <= 28) cells += `<text x="${cx + 5.5}" y="${cy + 6}" text-anchor="middle" font-size="5" fill="${ehHoje ? "#ffffff" : "#334155"}">${dia}</text>`;
  }
  return `
    <g>
      <rect x="${x}" y="${y}" width="105" height="66" rx="3" fill="#ffffff" stroke="#475569"/>
      <rect x="${x}" y="${y}" width="105" height="16" fill="#ef4444"/>
      <text x="${x + 52}" y="${y + 11}" text-anchor="middle" font-size="9" font-weight="800" fill="#ffffff">${nomes[mes]} ${ano}</text>
      ${cells}
      ${dias > 28 ? `<text x="${x + 52}" y="${y + 62}" text-anchor="middle" font-size="5.5" fill="#64748b">${hoje.getDate()}/${mes + 1}</text>` : ""}
    </g>`;
}

function renderCivicRow() {
  const layer = $("#civic-layer");
  if (!layer || !estado) return;
  const en = estado.energia || {};
  const motores = en.motores || {};
  const padrao = estado.config?.motores?.padrao || "opencode";
  const mInfo = motores[padrao] || { label: padrao, pct_semana: 0 };
  const pctSemana = Number(mInfo.pct_semana || 0);
  const livre = Math.max(0, 100 - pctSemana);
  const pacotesProntos = (estado.correio || []).filter((p) => p.pronto && !p.postado).length;
  const totalRegs = estado.servidor?.total_registros || 0;
  const cons = estado.consultorio || { ocupados: 0, capacidade: 10 };
  const trabalhando = estado.kpis?.trabalhando || 0;
  const resetDia = en.reset_dia || "domingo";
  const resetHora = en.reset_hora || "21:00";

  const civicTaskSig = (estado.fila || [])
    .filter((t) => ["cacador", "viabilidade", "pedreiro", "analista", "demolidor", "shorteiro", "carteiro", "organizador", "bibliotecario"].includes(t.papel))
    .map((t) => `${t.papel}:${t.estado}`)
    .join(",");
  const opLigado = Boolean(estado.operario_ligado);
  const sig = [totalRegs, pacotesProntos, cons.ocupados, cons.capacidade, mInfo.label, pctSemana, resetDia, resetHora, civicTaskSig, opLigado, new Date().toDateString()].join("|");
  if (sig === civicSig) return;
  civicSig = sig;

  const bedsHtml = Array.from({ length: 10 }, (_, i) => {
    const col = i % 5;
    const row = Math.floor(i / 5);
    return svgBed(1198 + col * 28.5, 84 + row * 21, i < cons.ocupados);
  }).join("");

  const pacotesVisiveis = Math.min(8, pacotesProntos);
  const caixasHtml = Array.from({ length: 8 }, (_, i) => {
    const col = i % 4;
    const row = Math.floor(i / 4);
    const cheia = i < pacotesVisiveis;
    return `<g transform="translate(${626 + col * 48}, ${72 + row * 21})">
      <rect x="0" y="0" width="42" height="16" rx="1.5" fill="${cheia ? "#b45309" : "#cbd5e1"}" stroke="${cheia ? "#78350f" : "#94a3b8"}" stroke-width="1"/>
      ${cheia ? `<rect x="0" y="6" width="42" height="3" fill="#f59e0b" opacity=".55"/><rect x="19" y="0" width="4" height="16" fill="#fde68a" opacity=".8"/><rect x="4" y="10" width="10" height="4" fill="#fef3c7" opacity=".9"/>` : ""}
    </g>`;
  }).join("");

  const segsOn = Math.max(0, Math.min(8, Math.round((livre / 100) * 8)));
  const battHtml = Array.from({ length: 8 }, (_, i) => {
    const on = 7 - i < segsOn;
    const cor = livre > 50 ? "#22c55e" : livre > 20 ? "#f59e0b" : "#ef4444";
    return `<rect x="408" y="${174 + i * 8}" width="22" height="6" rx="1" fill="${on ? cor : "#1e293b"}"/>`;
  }).join("");

  const turbinaAtiva = pctSemana < 99.5;
  const ledAtivo = trabalhando > 0;

  layer.innerHTML = `
    <g class="clickable-node" data-civic="laboratorio" tabindex="0" role="button" aria-label="Laboratório de pesquisa">
      <rect x="40" y="40" width="340" height="205" fill="url(#wood-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="40" y="40" width="340" height="26" fill="#1e40af"/>
      <rect x="40" y="40" width="340" height="4" fill="#3b82f6" opacity=".6"/>
      <text x="52" y="57" fill="#ffffff" font-size="12" font-weight="800">LABORATÓRIO DE PESQUISA</text>
      <path d="M 182 40 A 30 18 0 0 1 238 40" fill="#1e3a8a" stroke="#0f172a" stroke-width="2"/>
      <rect x="209" y="14" width="3" height="20" fill="#94a3b8"/>
      <circle cx="210.5" cy="12" r="3" fill="#ef4444" class="led led-a"/>
      <rect x="43" y="70" width="334" height="40" fill="#cbd5e1"/>
      <rect x="52" y="76" width="120" height="28" rx="2" fill="#0f172a"/>
      <rect x="60" y="88" width="9" height="13" fill="#2dd4bf"/>
      <rect x="75" y="82" width="9" height="19" fill="#38bdf8"/>
      <rect x="90" y="92" width="9" height="9" fill="#2dd4bf"/>
      <rect x="105" y="79" width="9" height="22" fill="#34d399"/>
      <rect x="120" y="86" width="9" height="15" fill="#38bdf8"/>
      <rect x="135" y="83" width="9" height="18" fill="#a78bfa"/>
      <rect x="150" y="90" width="9" height="11" fill="#f472b6"/>
      <rect x="258" y="76" width="34" height="28" fill="#fef08a" stroke="#475569"/>
      <rect x="298" y="76" width="34" height="28" fill="#fca5a5" stroke="#475569"/>
      <rect x="338" y="76" width="34" height="28" fill="#93c5fd" stroke="#475569"/>
      <rect x="56" y="142" width="58" height="11" rx="1" fill="#8b5a2b" stroke="#4a2c17" stroke-width="1"/>
      <rect x="78" y="124" width="22" height="18" rx="2" fill="#0f172a" stroke="#334155"/>
      <rect x="81" y="127" width="16" height="12" fill="#1e3a8a" class="screen-work"/>
      <rect x="308" y="142" width="58" height="11" rx="1" fill="#8b5a2b" stroke="#4a2c17" stroke-width="1"/>
      <rect x="330" y="124" width="22" height="18" rx="2" fill="#0f172a" stroke="#334155"/>
      <rect x="333" y="127" width="16" height="12" fill="#14532d"/>
      <g class="clickable-node" data-civic="cacador" tabindex="0" role="button" aria-label="Nami - Caçadora">
        ${svgCivicNpc(94, 198, "cacador", civicStatus("cacador"))}
      </g>
      <g class="clickable-node" data-civic="viabilidade" tabindex="0" role="button" aria-label="Law - Viabilidade">
        ${svgCivicNpc(324, 198, "viabilidade", civicStatus("viabilidade"))}
      </g>
      <g class="clickable-node" data-civic="cerebro" tabindex="0" role="button" aria-label="Vegapunk - Grande Cérebro">
        <rect x="180" y="138" width="60" height="22" rx="4" fill="#1e293b" stroke="#38bdf8" stroke-width="1.4"/>
        <text x="210" y="152" text-anchor="middle" font-size="8.5" font-weight="800" fill="#bae6fd">CHAT IA</text>
        ${svgCivicNpc(210, 198, "cerebro", "ocioso")}
      </g>
    </g>

    <g class="clickable-node" data-civic="servidor" tabindex="0" role="button" aria-label="Servidor de memória — Rayleigh - Bibliotecário">
      <rect x="395" y="40" width="205" height="96" fill="url(#dark-tile)" stroke="#0f172a" stroke-width="3"/>
      <rect x="395" y="40" width="205" height="22" fill="#4f46e5"/>
      <text x="405" y="55" fill="#ffffff" font-size="11" font-weight="800">SERVIDOR · MEMÓRIA</text>
      <rect x="404" y="68" width="16" height="58" fill="#0f172a" stroke="#475569"/>
      <rect x="424" y="68" width="16" height="58" fill="#0f172a" stroke="#475569"/>
      <circle cx="412" cy="78" r="2" fill="#22c55e" class="led ${ledAtivo ? "led-a" : ""}"/>
      <circle cx="412" cy="88" r="2" fill="#38bdf8" class="led ${ledAtivo ? "led-b" : ""}"/>
      <circle cx="432" cy="84" r="2" fill="#38bdf8" class="led ${ledAtivo ? "led-c" : ""}"/>
      <circle cx="432" cy="96" r="2" fill="#f59e0b" class="led ${ledAtivo ? "led-a" : ""}"/>
      <text x="562" y="80" text-anchor="middle" fill="#f8fafc" font-size="10.5" font-weight="800">${totalRegs} reg.</text>
      <text x="562" y="94" text-anchor="middle" fill="#94a3b8" font-size="8">exportar TXT</text>
      ${svgCivicNpc(492, 114, "bibliotecario", civicStatus("bibliotecario"))}
    </g>

    <g class="clickable-node" data-civic="energia" tabindex="0" role="button" aria-label="Energia e Shanks - Operador">
      <rect x="395" y="144" width="205" height="101" fill="#475569" stroke="#0f172a" stroke-width="3"/>
      <rect x="395" y="144" width="205" height="22" fill="#b45309"/>
      <text x="405" y="159" fill="#fef3c7" font-size="11" font-weight="800">MOINHO · ENERGIA</text>
      <rect x="404" y="170" width="26" height="68" rx="3" fill="#0f172a" stroke="#94a3b8" stroke-width="1.5"/>
      ${battHtml}
      <text x="466" y="180" text-anchor="middle" fill="#fde047" font-size="9" font-weight="800">${esc(String(mInfo.label).toUpperCase())}</text>
      <text x="466" y="194" text-anchor="middle" fill="${livre > 20 ? "#4ade80" : "#f87171"}" font-size="11" font-weight="800">${livre.toFixed(0)}% livre</text>
      <text x="466" y="206" text-anchor="middle" fill="#cbd5e1" font-size="7.4">renova ${esc(resetDia)} ${esc(resetHora)}</text>
      <g transform="translate(576, 186)">
        <rect x="-3.5" y="0" width="7" height="32" fill="#78350f" stroke="#451a03"/>
        <circle r="15" fill="rgba(15,23,42,.35)" stroke="#d97706" stroke-width="1.2"/>
        <g class="${turbinaAtiva ? "turbine-spin" : ""}">
          <rect x="-2" y="-14" width="4" height="14" rx="1" fill="#fef3c7" stroke="#92400e" stroke-width=".6"/>
          <rect x="-2" y="-14" width="4" height="14" rx="1" fill="#fef3c7" stroke="#92400e" stroke-width=".6" transform="rotate(90)"/>
          <rect x="-2" y="-14" width="4" height="14" rx="1" fill="#fef3c7" stroke="#92400e" stroke-width=".6" transform="rotate(180)"/>
          <rect x="-2" y="-14" width="4" height="14" rx="1" fill="#fef3c7" stroke="#92400e" stroke-width=".6" transform="rotate(270)"/>
        </g>
        <circle r="3" fill="#f59e0b" stroke="#78350f"/>
      </g>
      ${svgCivicNpc(528, 224, "operador", opLigado ? "fazendo" : "ocioso")}
    </g>

    <g class="clickable-node" data-civic="correio" tabindex="0" role="button" aria-label="Correio — Sanji - Carteiro">
      <rect x="615" y="40" width="210" height="205" fill="url(#wood-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="615" y="40" width="210" height="26" fill="#b45309"/>
      <text x="626" y="57" fill="#ffffff" font-size="12" font-weight="800">CORREIO · CELEIRO</text>
      <rect x="618" y="66" width="204" height="48" fill="#e2e8f0" stroke="#94a3b8"/>
      ${caixasHtml}
      ${pacotesProntos > 0 ? `
        <g transform="translate(778, 188)">
          <rect x="0" y="0" width="34" height="14" rx="2" fill="#2563eb" stroke="#1e3a8a"/>
          <rect x="22" y="2" width="10" height="8" fill="#38bdf8"/>
          <circle cx="8" cy="15" r="3" fill="#0f172a"/>
          <circle cx="27" cy="15" r="3" fill="#0f172a"/>
        </g>` : `<rect x="778" y="188" width="34" height="16" fill="#78350f" stroke="#451a03"/>`}
      <text x="716" y="216" text-anchor="middle" fill="#111827" font-size="13" font-weight="800">${pacotesProntos} pacote${pacotesProntos === 1 ? "" : "s"}</text>
      <text x="716" y="230" text-anchor="middle" fill="#451a03" font-size="8.5" font-weight="700">PRONTOS PARA POSTAR</text>
      ${svgCivicNpc(694, 184, "carteiro", pacotesProntos > 0 ? "aguardando_aprovacao" : civicStatus("carteiro"))}
    </g>

    <g class="clickable-node" data-civic="praca" tabindex="0" role="button" aria-label="Praça da fazenda">
      <rect x="840" y="40" width="310" height="205" fill="url(#cobble-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="840" y="40" width="310" height="26" fill="#78716c"/>
      <text x="852" y="57" fill="#ffffff" font-size="12" font-weight="800">PRAÇA DA FAZENDA</text>
      <g class="fountain" transform="translate(995, 112)">
        <circle r="34" fill="#94a3b8" stroke="#475569" stroke-width="2"/>
        <circle r="25" fill="#0ea5e9" stroke="#0369a1" stroke-width="1.5"/>
        <circle r="9" fill="#e2e8f0" stroke="#475569"/>
        <g class="water-jets">
          <path d="M 0 -9 q -14 -16 -26 -6" fill="none" stroke="#bae6fd" stroke-width="2.2" stroke-linecap="round"/>
          <path d="M 0 -9 q 14 -16 26 -6" fill="none" stroke="#bae6fd" stroke-width="2.2" stroke-linecap="round"/>
          <path d="M 0 -9 q 0 -20 0 -18" fill="none" stroke="#bae6fd" stroke-width="2.2" stroke-linecap="round"/>
        </g>
        <circle cx="-8" cy="6" r="2" fill="#7dd3fc"/>
        <circle cx="9" cy="10" r="1.6" fill="#7dd3fc"/>
      </g>
      <g class="clickable-node" data-civic="shorteiro" tabindex="0" role="button" aria-label="Ace - Shorteiro">
        <rect x="1045" y="92" width="88" height="40" fill="#f8fafc" stroke="#0f172a" stroke-width="1.5"/>
        <rect x="1045" y="76" width="88" height="16" fill="#ec4899"/>
        <text x="1089" y="88" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="800">SHORTS</text>
        <rect x="1062" y="101" width="12" height="24" rx="1" fill="#0f172a"/>
        <rect x="1064" y="104" width="8" height="18" fill="#38bdf8"/>
        <rect x="1084" y="101" width="34" height="5" fill="#f472b6"/>
        <rect x="1084" y="110" width="26" height="4" fill="#cbd5e1"/>
        <rect x="1084" y="118" width="30" height="4" fill="#cbd5e1"/>
      </g>
      <g class="clickable-node" data-civic="pedreiro" tabindex="0" role="button" aria-label="Jinbe - Pedreiro">
        ${svgCivicNpc(892, 148, "pedreiro", civicStatus("pedreiro"))}
      </g>
      <g class="clickable-node" data-civic="analista" tabindex="0" role="button" aria-label="Mihawk - Analista">
        ${svgCivicNpc(902, 218, "analista", civicStatus("analista"))}
      </g>
      <g class="clickable-node" data-civic="demolidor" tabindex="0" role="button" aria-label="Garp - Demolidor">
        ${svgCivicNpc(1012, 218, "demolidor", civicStatus("demolidor"))}
      </g>
      <g class="clickable-node" data-civic="shorteiro" tabindex="0" role="button" aria-label="Ace - Shorteiro">
        ${svgCivicNpc(1096, 186, "shorteiro", civicStatus("shorteiro"))}
      </g>
      ${svgBench(1106, 228)}
    </g>

    <g class="clickable-node" data-civic="consultorio" tabindex="0" role="button" aria-label="Consultório — Chopper - Médico">
      <rect x="1165" y="40" width="215" height="205" fill="#f8fafc" stroke="#0f172a" stroke-width="3"/>
      <rect x="1165" y="40" width="215" height="26" fill="#dc2626"/>
      <text x="1176" y="57" fill="#ffffff" font-size="12" font-weight="800">CONSULTÓRIO</text>
      <text x="1364" y="60" text-anchor="middle" fill="#ffffff" font-size="17" font-weight="900">+</text>
      <rect x="1186" y="74" width="172" height="80" rx="4" fill="#e2e8f0" stroke="#64748b"/>
      <text x="1272" y="86" text-anchor="middle" fill="#0f172a" font-size="9" font-weight="800">FILA AGENDADA</text>
      ${bedsHtml}
      <text x="1272" y="164" text-anchor="middle" fill="#0f172a" font-size="10.5" font-weight="700">${cons.ocupados}/${cons.capacidade} na fila</text>
      <g transform="translate(1200, 176)">
        <rect x="0" y="0" width="34" height="18" rx="2" fill="#0f172a"/>
        <path class="ecg-line" d="M 3 12 h 6 l 3 -7 l 4 12 l 3 -8 l 3 3 h 9" fill="none" stroke="#4ade80" stroke-width="1.4"/>
      </g>
      <rect x="1240" y="194" width="66" height="10" rx="1" fill="#cbd5e1" stroke="#475569"/>
      <rect x="1258" y="180" width="30" height="14" rx="1" fill="#0f172a" stroke="#334155"/>
      <rect x="1261" y="183" width="24" height="8" fill="#14532d"/>
      ${svgCivicNpc(1273, 224, "medico", cons.ocupados > 0 ? "fazendo" : "ocioso")}
    </g>

    <g class="clickable-node" data-civic="organizador" tabindex="0" role="button" aria-label="Organizador — Sabo - Organizador">
      <rect x="1395" y="40" width="205" height="205" fill="#f1f5f9" stroke="#0f172a" stroke-width="3"/>
      <rect x="1395" y="40" width="205" height="26" fill="#0d9488"/>
      <text x="1406" y="57" fill="#ffffff" font-size="12" font-weight="800">ORGANIZADOR</text>
      ${svgCalendar(1445, 72)}
      <g transform="translate(1404, 146)">
        <rect x="0" y="0" width="186" height="26" rx="2" fill="#ffffff" stroke="#94a3b8"/>
        <rect x="5" y="4" width="56" height="18" rx="2" fill="#ccfbf1" stroke="#14b8a6"/>
        <rect x="9" y="8" width="34" height="3" fill="#0f766e"/>
        <rect x="9" y="14" width="42" height="3" fill="#99f6e4"/>
        <rect x="66" y="4" width="56" height="18" rx="2" fill="#fef3c7" stroke="#f59e0b"/>
        <rect x="70" y="8" width="36" height="3" fill="#92400e"/>
        <rect x="70" y="14" width="44" height="3" fill="#fde68a"/>
        <rect x="127" y="4" width="54" height="18" rx="2" fill="#ede9fe" stroke="#8b5cf6"/>
        <rect x="131" y="8" width="32" height="3" fill="#6d28d9"/>
        <rect x="131" y="14" width="40" height="3" fill="#ddd6fe"/>
      </g>
      <rect x="1452" y="190" width="88" height="10" rx="1" fill="#92400e" stroke="#451a03"/>
      <rect x="1480" y="174" width="32" height="18" rx="1" fill="#0f172a" stroke="#334155"/>
      <rect x="1483" y="177" width="26" height="12" fill="#0f766e"/>
      ${svgCivicNpc(1497, 224, "organizador", civicStatus("organizador"))}
    </g>
  `;
}

function setSvgInner(el, html) {
  const tmp = document.createElementNS("http://www.w3.org/2000/svg", "g");
  tmp.innerHTML = html;
  el.replaceChildren(...Array.from(tmp.childNodes));
}

function svgStateChip(x, y, status, paused) {
  const st = paused ? "pausado" : status;
  const m = stateMeta(st);
  const txt = pickTextColor(m.color);
  return `
    <g transform="translate(${x}, ${y})">
      <rect x="0" y="0" width="92" height="20" rx="10" fill="${m.color}" stroke="#0f172a" stroke-width="1"/>
      <circle cx="12" cy="10" r="3.2" fill="${txt}" opacity=".55"/>
      <text x="21" y="13.5" font-size="9.5" font-weight="800" fill="${txt}">${esc(m.label.toUpperCase())}</text>
    </g>`;
}

function svgWindow(x, y, status, paused) {
  const fill = paused
    ? "#1e293b"
    : status === "falhou"
    ? "#ef4444"
    : status === "aguardando_aprovacao"
    ? "#fbbf24"
    : status === "parcial"
    ? "#f97316"
    : status === "fazendo"
    ? "#fde68a"
    : status === "fila" || status === "esperando_energia"
    ? "#60a5fa"
    : "#334155";
  const cls = paused
    ? "win-off"
    : status === "fazendo"
    ? "win-work"
    : status === "aguardando_aprovacao"
    ? "win-wait"
    : status === "parcial"
    ? "win-wait"
    : status === "falhou"
    ? "win-fail"
    : status === "fila" || status === "esperando_energia"
    ? "win-queue"
    : "win-off";
  return `
    <g class="house-window ${cls}" transform="translate(${x}, ${y})">
      <rect x="0" y="0" width="30" height="18" rx="1" fill="#0f172a" stroke="#4a2c17" stroke-width="1.5"/>
      <rect x="2" y="2" width="26" height="14" fill="${fill}"/>
      <line x1="15" y1="2" x2="15" y2="16" stroke="#4a2c17" stroke-width="1"/>
      <line x1="2" y1="9" x2="28" y2="9" stroke="#4a2c17" stroke-width="1"/>
    </g>`;
}

function svgPlant(x, baseY, altura, saude, flor) {
  const cor = saude === "ruim" ? "#a16207" : saude === "otima" ? "#22c55e" : "#4ade80";
  const escura = saude === "ruim" ? "#78350f" : "#15803d";
  return `
    <g transform="translate(${x}, ${baseY})">
      <rect x="-1" y="${-altura}" width="2" height="${altura}" fill="${escura}"/>
      <rect x="-6" y="${-altura + 2}" width="6" height="2" rx="1" fill="${cor}" transform="rotate(-18 -6 ${-altura + 2})"/>
      <rect x="0" y="${-altura + 5}" width="6" height="2" rx="1" fill="${cor}" transform="rotate(18 0 ${-altura + 5})"/>
      <rect x="-5" y="${-altura + 8}" width="5" height="2" rx="1" fill="${cor}" transform="rotate(-18 -5 ${-altura + 8})"/>
      ${flor ? `<circle cx="0" cy="${-altura - 1}" r="2.4" fill="#f472b6" stroke="#9d174d" stroke-width=".6"/><circle cx="0" cy="${-altura - 1}" r=".8" fill="#fde047"/>` : ""}
    </g>`;
}

function svgGarden(esteira, nota, pausado) {
  const est = esteira || { roteiro: 0, voz_thumb: 0, edicao: 0, auditoria: 0, prontos: 0 };
  const saude = pausado ? "ruim" : nota === "S" || nota === "A" ? "otima" : nota === "D" || nota === "E" ? "ruim" : "ok";
  const estagios = [
    ["Roteiro", est.roteiro],
    ["Voz/Thumb", est.voz_thumb],
    ["Edição", est.edicao],
    ["Auditoria", est.auditoria],
  ];
  let plantas = "";
  estagios.forEach(([label, qtd], i) => {
    const px = 18 + i * 88;
    const alturaBase = 7 + i * 3;
    const n = Math.min(3, Number(qtd) || 0);
    for (let j = 0; j < 3; j++) {
      if (j < n) {
        plantas += svgPlant(px + 16 + j * 22, 276, alturaBase + (j % 2) * 2, saude, saude === "otima" && i >= 2);
      } else {
        plantas += `<ellipse cx="${px + 16 + j * 22}" cy="276" rx="4" ry="1.5" fill="#4a2c17" opacity=".55"/>`;
      }
    }
    plantas += `<text x="${px + 34}" y="284" text-anchor="middle" font-size="8.2" font-weight="700" fill="#f5deb3">${esc(label)} ${Number(qtd) || 0}</text>`;
  });
  const prontos = Number(est.prontos) || 0;
  const colheita = prontos > 0
    ? `<g transform="translate(384, 254)">
        <rect x="0" y="6" width="76" height="20" rx="2" fill="#b45309" stroke="#78350f" stroke-width="1.5"/>
        <path d="M 6 14 L 34 14 M 42 14 L 70 14" stroke="#f59e0b" stroke-width="2"/>
        <rect x="10" y="0" width="4" height="12" fill="#f97316" transform="rotate(-12 10 0)"/>
        <rect x="18" y="-2" width="4" height="13" fill="#fb923c" transform="rotate(6 18 -2)"/>
        <rect x="26" y="0" width="4" height="12" fill="#f97316" transform="rotate(-6 26 0)"/>
        <text x="52" y="21" text-anchor="middle" font-size="11" font-weight="900" fill="#fef3c7">+${prontos}</text>
        <text x="52" y="34" text-anchor="middle" font-size="8" font-weight="700" fill="#f5deb3">COLHEITA</text>
      </g>`
    : `<g transform="translate(384, 254)">
        <rect x="0" y="6" width="76" height="20" rx="2" fill="#5b3a1e" stroke="#4a2c17" stroke-width="1"/>
        <text x="38" y="20" text-anchor="middle" font-size="8.2" font-weight="700" fill="#d6b98c">HORTA VAZIA</text>
      </g>`;
  return `
    <g class="garden">
      <rect x="12" y="250" width="461" height="36" rx="3" fill="#6b4423" stroke="#4a2c17" stroke-width="2"/>
      <rect x="14" y="252" width="457" height="3" fill="#7c5130" opacity=".8"/>
      ${plantas}
      ${colheita}
    </g>`;
}

function svgDesk(casaSlug, papel, status, pendCount) {
  const meta = ROLE_META[papel] || { nome: papel, cor: "#64748b", pill: "#334155" };
  const sm = stateMeta(status);
  const seed = `${casaSlug}:${papel}`;
  const screenFill =
    status === "falhou"
      ? "#ef4444"
      : status === "fazendo"
      ? "#38bdf8"
      : status === "aguardando_aprovacao"
      ? "#f59e0b"
      : status === "parcial"
      ? "#f97316"
      : status === "fila" || status === "esperando_energia"
      ? "#1e40af"
      : "#0f172a";
  const screenCls = status === "falhou" ? "screen-fail" : status === "parcial" ? "screen-wait" : status === "fazendo" ? "screen-work" : status === "aguardando_aprovacao" ? "screen-wait" : "screen-idle";
  const labelW = Math.min(144, Math.max(66, meta.nome.length * 5.2 + 12));
  return `
    <g class="clickable-node desk-cell" data-casa="${esc(casaSlug)}" data-role="${papel}" tabindex="0" role="button" aria-label="${esc(meta.nome)}: ${esc(sm.label)}">
      <rect x="0" y="52" width="150" height="16" fill="rgba(0,0,0,0.06)"/>
      ${svgPixelNpc(96, 54, { role: papel, status, seed })}
      <g class="monitor">
        <rect x="20" y="10" width="40" height="26" rx="2" fill="#0f172a" stroke="#1e293b" stroke-width="1"/>
        <rect x="23" y="13" width="34" height="20" fill="${screenFill}" class="${screenCls}"/>
        <g class="screen-lines">
          <rect x="26" y="16" width="23" height="2" fill="rgba(15,23,42,.55)"/>
          <rect x="26" y="20" width="16" height="2" fill="rgba(15,23,42,.45)"/>
          <rect x="26" y="24" width="21" height="2" fill="rgba(15,23,42,.4)"/>
        </g>
        <rect x="38" y="36" width="4" height="4" fill="#334155"/>
        <rect x="34" y="40" width="12" height="2" fill="#334155"/>
      </g>
      <g class="desk">
        <rect x="10" y="40" width="130" height="10" rx="1" fill="#8b5a2b" stroke="#4a2c17" stroke-width="1"/>
        <rect x="14" y="50" width="122" height="5" fill="#6b3f21"/>
        <rect x="16" y="55" width="4" height="4" fill="#4a2c17"/>
        <rect x="130" y="55" width="4" height="4" fill="#4a2c17"/>
        <rect x="62" y="43" width="22" height="3" rx="1" fill="#334155"/>
        <rect x="88" y="44" width="4" height="2" rx="1" fill="#334155"/>
      </g>
      ${
        pendCount > 0
          ? `<g transform="translate(124, 2)">
               <rect x="-10" y="0" width="20" height="15" rx="4" fill="#f59e0b" stroke="#0f172a" stroke-width="1"/>
               <text x="0" y="11" text-anchor="middle" font-size="10" font-weight="900" fill="#111827">${pendCount}</text>
             </g>`
          : ""
      }
      <g class="role-label" transform="translate(75, 55.5)">
        <rect x="${(-labelW / 2).toFixed(1)}" y="0" width="${labelW.toFixed(1)}" height="13.5" rx="6" fill="${meta.pill}" stroke="#0f172a" stroke-width="1"/>
        <text x="0" y="10" text-anchor="middle" font-size="8.6" font-weight="800" fill="#ffffff">${esc(meta.nome)}</text>
      </g>
      ${svgBalloon(status, 96, 54)}
      <rect class="hit-area" x="0" y="0" width="150" height="70" fill="transparent" pointer-events="all" aria-hidden="true"/>
    </g>`;
}

function svgHouseClose(casa, idx) {
  const cor = casa.cor || "#ef4444";
  const txt = pickTextColor(cor);
  const est = casa.esteira || { roteiro: 0, voz_thumb: 0, edicao: 0, auditoria: 0, prontos: 0 };
  const pends = casa.pendentes_por_papel || {};
  const stPapel = casa.estado_por_papel || {};
  const isOff = Boolean(casa.pausado);
  const nota = casa.nota || "B";
  const notaColor = nota === "S" || nota === "A" ? "#22c55e" : nota === "B" ? "#2dd4bf" : nota === "C" ? "#60a5fa" : "#f59e0b";
  const estadoCasa = isOff ? "pausado" : casa.estado_visual || "ocioso";
  const nomeCompleto = maskCasa(casa);
  const nome = nomeCompleto.length > 27 ? `${nomeCompleto.slice(0, 26)}…` : nomeCompleto;
  const smoke = estadoCasa === "fazendo" ? `<circle cx="300" cy="-14" r="3" fill="#cbd5e1" opacity=".7" class="smoke smoke-a"/><circle cx="302" cy="-20" r="4" fill="#cbd5e1" opacity=".5" class="smoke smoke-b"/>` : "";

  const estCols = [
    ["Roteiro", est.roteiro, false],
    ["Voz/Thumb", est.voz_thumb, false],
    ["Edição", est.edicao, false],
    ["Auditoria", est.auditoria, false],
    ["Prontos", est.prontos, est.prontos > 0],
  ];
  const estHtml = estCols
    .map(([lbl, val, green], i) => {
      const bx = 92 + i * 41;
      return `
        <g>
          <rect x="${bx}" y="42" width="37" height="26" rx="3" fill="${green ? "#bbf7d0" : "#f8fafc"}" stroke="${green ? "#16a34a" : "#94a3b8"}" stroke-width="1.4"/>
          <text x="${bx + 18.5}" y="58" text-anchor="middle" font-size="12" font-weight="800" fill="${green ? "#15803d" : "#0f172a"}">${val}</text>
          <text x="${bx + 18.5}" y="66" text-anchor="middle" font-size="8.2" font-weight="700" fill="#475569">${lbl}</text>
        </g>`;
    })
    .join("");

  const thumbSlots = [
    [309, 41],
    [341, 41],
    [309, 56],
    [341, 56],
  ];
  const thumbs = casa.thumbs_recentes || [];
  const thumbsHtml = thumbSlots
    .map(([tx, ty], i) => {
      if (thumbs[i]) {
        return `<image x="${tx}" y="${ty}" width="28" height="13" href="/arquivo?c=${encodeURIComponent(thumbs[i])}" preserveAspectRatio="xMidYMid slice" class="blur-media"/>`;
      }
      const fallback = ["#f472b6", "#38bdf8", "#fbbf24", "#34d399"][i];
      return `<rect x="${tx}" y="${ty}" width="28" height="13" fill="${fallback}" opacity=".8"/>`;
    })
    .join("");

  const rolesOrder = ["designer", "pauteiro", "roteirista", "narrador", "editor", "auditor"];
  const desksHtml = rolesOrder
    .map((papel, i) => {
      const col = i % 3;
      const row = Math.floor(i / 3);
      const dx = 6 + col * 158;
      const dy = 108 + row * 70;
      const status = isOff ? "dormindo" : stPapel[papel] || "ocioso";
      return `<g transform="translate(${dx}, ${dy})">${svgDesk(casa.slug, papel, status, pends[papel] || 0)}</g>`;
    })
    .join("");

  return `
    <g class="house-close">
      <rect x="3" y="0" width="485" height="290" fill="rgba(0,0,0,.2)"/>
      <rect x="0" y="0" width="485" height="290" fill="url(#wood-floor)" stroke="#0f172a" stroke-width="3"/>
      <rect x="0" y="0" width="485" height="34" fill="${esc(cor)}"/>
      <path d="M 0 12 H 485 M 0 24 H 485" stroke="rgba(0,0,0,.14)" stroke-width="1"/>
      <path d="M 0 31 H 485" stroke="rgba(0,0,0,.28)" stroke-width="3"/>
      <g transform="translate(292, -9)">
        <rect x="0" y="0" width="16" height="19" fill="#7c2d12" stroke="#451a03" stroke-width="1"/>
        <line x1="0" y1="6" x2="16" y2="6" stroke="#451a03" stroke-width="1"/>
        <line x1="0" y1="13" x2="16" y2="13" stroke="#451a03" stroke-width="1"/>
        ${smoke}
      </g>
      <text x="14" y="22" font-size="13.5" font-weight="900" fill="${txt}">CASA ${casa.numero} · ${esc(nome)}</text>
      ${svgStateChip(316, 7, estadoCasa, isOff)}
      <g class="lamp-rocker" data-toggle-casa="${esc(casa.slug)}" tabindex="0" role="button" aria-label="Ligar ou pausar a casa" transform="translate(424, 7)">
        <rect x="0" y="0" width="54" height="20" rx="4" fill="#fef3c7" stroke="#0f172a" stroke-width="1.2"/>
        <rect x="4" y="4" width="12" height="12" rx="2" fill="${isOff ? "#64748b" : "#eab308"}"/>
        <text x="34" y="14" text-anchor="middle" font-size="10" font-weight="900" fill="#111827">${isOff ? "OFF" : "ON"}</text>
      </g>

      <rect x="0" y="34" width="485" height="44" fill="#e7d7bf"/>
      <rect x="0" y="75" width="485" height="3" fill="#b08d62"/>

      <g class="clickable-node" data-widget="tv" data-casa="${esc(casa.slug)}" tabindex="0" role="button" aria-label="TV da casa">
        <rect x="10" y="38" width="72" height="34" rx="3" fill="#0f172a" stroke="#334155"/>
        <rect x="14" y="41" width="9" height="28" fill="#f8fafc"/>
        <rect x="24" y="41" width="9" height="28" fill="#fde047"/>
        <rect x="34" y="41" width="9" height="28" fill="#22d3ee"/>
        <rect x="44" y="41" width="9" height="28" fill="#4ade80"/>
        <rect x="54" y="41" width="9" height="28" fill="#e879f9"/>
        <rect x="64" y="41" width="9" height="28" fill="#ef4444"/>
        <rect x="72" y="29" width="2" height="9" fill="#334155"/>
      </g>

      <g class="clickable-node" data-widget="esteira" data-casa="${esc(casa.slug)}" tabindex="0" role="button" aria-label="Esteira de vídeos">
        <rect x="88" y="38" width="212" height="34" rx="3" fill="#ffffff" stroke="#cbd5e1"/>
        ${estHtml}
      </g>

      <g class="clickable-node" data-widget="thumbs" data-casa="${esc(casa.slug)}" tabindex="0" role="button" aria-label="Miniaturas recentes">
        <rect x="304" y="38" width="72" height="34" rx="3" fill="#ffffff" stroke="#94a3b8"/>
        ${thumbsHtml}
      </g>

      <g class="clickable-node" data-widget="nota" data-casa="${esc(casa.slug)}" tabindex="0" role="button" aria-label="Nota da semana">
        <rect x="382" y="38" width="90" height="34" rx="3" fill="#ffffff" stroke="#cbd5e1"/>
        <text x="427" y="47" text-anchor="middle" font-size="8" font-weight="800" fill="#475569">NOTA DA SEMANA</text>
        <rect x="414" y="49" width="26" height="20" rx="4" fill="${notaColor}"/>
        <text x="427" y="64" text-anchor="middle" font-size="14" font-weight="900" fill="#0f172a">${esc(nota)}</text>
      </g>

      ${svgWindow(50, 82, estadoCasa, isOff)}
      ${svgWindow(228, 82, estadoCasa, isOff)}
      ${svgWindow(406, 82, estadoCasa, isOff)}

      ${desksHtml}
      ${svgGarden(est, nota, isOff)}
      ${svgFence(8, 304, 8)}
      ${svgFence(340, 304, 8)}
    </g>`;
}

function svgHouseFar(casa) {
  const cor = casa.cor || "#ef4444";
  const txt = pickTextColor(cor);
  const isOff = Boolean(casa.pausado);
  const estadoCasa = isOff ? "pausado" : casa.estado_visual || "ocioso";
  const sm = stateMeta(estadoCasa);
  const nota = casa.nota || "B";
  const est = casa.esteira || { roteiro: 0, voz_thumb: 0, edicao: 0, auditoria: 0, prontos: 0 };
  const nomeCompleto = maskCasa(casa);
  const nome = nomeCompleto.length > 34 ? `${nomeCompleto.slice(0, 33)}…` : nomeCompleto;
  const stPapel = casa.estado_por_papel || {};
  const roles = ["designer", "pauteiro", "roteirista", "narrador", "editor", "auditor"];
  const dots = roles
    .map((r, i) => {
      const st = isOff ? "pausado" : stPapel[r] || "ocioso";
      const corDot = stateMeta(st).color;
      return `<circle cx="${-62 + i * 25}" cy="0" r="6" fill="${corDot}" stroke="#0f172a" stroke-width="1"/>`;
    })
    .join("");
  return `
    <g class="house-far">
      <rect x="3" y="4" width="485" height="290" fill="rgba(0,0,0,.22)"/>
      <rect x="0" y="0" width="485" height="290" fill="${esc(cor)}" stroke="#0f172a" stroke-width="3"/>
      <path d="M 0 18 H 485 M 0 38 H 485 M 0 58 H 485" stroke="rgba(0,0,0,.15)" stroke-width="1.5"/>
      <path d="M 16 74 H 469 V 274 H 16 Z" fill="none" stroke="rgba(255,255,255,.35)" stroke-width="3"/>
      <line x1="18" y1="76" x2="72" y2="128" stroke="rgba(255,255,255,.32)" stroke-width="4"/>
      <line x1="72" y1="76" x2="18" y2="128" stroke="rgba(255,255,255,.32)" stroke-width="4"/>
      <line x1="413" y1="76" x2="467" y2="128" stroke="rgba(255,255,255,.32)" stroke-width="4"/>
      <line x1="467" y1="76" x2="413" y2="128" stroke="rgba(255,255,255,.32)" stroke-width="4"/>
      <path d="M 0 286 H 485" stroke="rgba(0,0,0,.28)" stroke-width="6"/>
      <g transform="translate(410, -10)">
        <rect x="0" y="0" width="18" height="22" fill="#7c2d12" stroke="#451a03" stroke-width="1.2"/>
        <line x1="0" y1="7" x2="18" y2="7" stroke="#451a03" stroke-width="1"/>
        <line x1="0" y1="14" x2="18" y2="14" stroke="#451a03" stroke-width="1"/>
      </g>
      <text x="242" y="128" text-anchor="middle" font-size="36" font-weight="900" fill="${txt}">CASA ${casa.numero}</text>
      <text x="242" y="162" text-anchor="middle" font-size="${nome.length > 26 ? 15 : 18}" font-weight="800" fill="${txt}" opacity=".92">${esc(nome)}</text>
      <g transform="translate(242, 196)">
        <rect x="-72" y="-17" width="144" height="34" rx="17" fill="${sm.color}" stroke="#0f172a" stroke-width="1.5"/>
        <circle cx="-54" cy="0" r="4" fill="${pickTextColor(sm.color)}" opacity=".55"/>
        <text x="6" y="5" text-anchor="middle" font-size="13" font-weight="900" fill="${pickTextColor(sm.color)}">${esc(sm.label.toUpperCase())}</text>
      </g>
      <text x="242" y="232" text-anchor="middle" font-size="12" font-weight="700" fill="${txt}" opacity=".9">Nota ${esc(nota)} · ${casa.entregas || 0} entregas · ${est.prontos || 0} prontos</text>
      <g transform="translate(242, 260)">${dots}</g>
    </g>`;
}

function renderHouses() {
  const layer = $("#houses-layer");
  if (!layer || !estado) return;
  const casas = estado.casas || [];
  const rows = Math.max(1, Math.ceil((casas.length + 1) / 3));
  renderRoadsAndTrees(rows);

  const totalSlots = rows * 3;
  const existentes = new Map(
    Array.from(layer.querySelectorAll(":scope > g[data-slot]")).map((el) => [Number(el.dataset.slot), el])
  );

  for (let idx = 0; idx < totalSlots; idx++) {
    const col = idx % 3;
    const row = Math.floor(idx / 3);
    const x = 40 + col * (HOUSE_W + HOUSE_GAP);
    const y = ROW_START_Y + row * ROW_STEP_Y;
    const casa = idx < casas.length ? casas[idx] : null;

    let html = "";
    let sig = "";
    if (!casa) {
      sig = "vazio";
      html = `
        <g class="clickable-node" data-new-house="1" tabindex="0" role="button" aria-label="Criar nova casa">
          <rect x="0" y="0" width="${HOUSE_W}" height="${HOUSE_H}" rx="4" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.55)" stroke-width="2.5" stroke-dasharray="10 8"/>
          <circle cx="${HOUSE_W / 2}" cy="${HOUSE_H / 2 - 26}" r="22" fill="rgba(255,255,255,.12)" stroke="rgba(255,255,255,.5)" stroke-width="2"/>
          <text x="${HOUSE_W / 2}" y="${HOUSE_H / 2 - 19}" text-anchor="middle" fill="#f8fafc" font-size="28" font-weight="800">+</text>
          <text x="${HOUSE_W / 2}" y="${HOUSE_H / 2 + 18}" text-anchor="middle" fill="#f8fafc" font-size="16" font-weight="800">Nova Casa (Canal)</text>
          <text x="${HOUSE_W / 2}" y="${HOUSE_H / 2 + 40}" text-anchor="middle" fill="#e2e8f0" font-size="11.5">Clique para construir outra operação</text>
        </g>`;
    } else {
      sig = JSON.stringify([
        casa.slug, casa.numero, casa.nome, maskCasa(casa), casa.cor, casa.nota, casa.pausado,
        casa.entregas, casa.esteira, casa.pendentes_por_papel, casa.estado_por_papel,
        casa.estado_visual, casa.thumbs_recentes,
      ]);
      html = `
        <g class="house-group" data-house="${esc(casa.slug)}">
          ${svgHouseClose(casa, idx)}
          ${svgHouseFar(casa)}
        </g>`;
    }

    let el = existentes.get(idx);
    if (!el) {
      el = document.createElementNS("http://www.w3.org/2000/svg", "g");
      el.dataset.slot = String(idx);
      layer.appendChild(el);
    }
    if (el.dataset.sig !== sig) {
      el.dataset.sig = sig;
      setSvgInner(el, html);
    }
    el.setAttribute("transform", `translate(${x}, ${y})`);
    existentes.delete(idx);
  }

  existentes.forEach((el) => el.remove());
}

let carNodes = [];
let carRoadsCount = -1;
let lastCarTs = 0;
const COURIER_MS = 6500;

function svgWalker(frame) {
  // Sanji - Carteiro caminhando com o pacote pronto
  return `
    <g>
      <ellipse cx="0" cy="1" rx="6" ry="1.8" fill="rgba(0,0,0,.22)"/>
      <rect x="${frame ? -2 : -4}" y="-6" width="2.5" height="6" fill="#020617"/>
      <rect x="${frame ? 2 : 1}" y="-6" width="2.5" height="6" fill="#020617"/>
      <rect x="-4" y="-13" width="8" height="8" rx="1" fill="#0f172a" stroke="#020617" stroke-width=".7"/>
      <rect x="-1" y="-12" width="2" height="5" fill="#38bdf8"/>
      <rect x="-3" y="-17" width="6" height="5" rx="1" fill="#f8d3b4" stroke="#0f172a" stroke-width=".6"/>
      <rect x="-3.5" y="-19" width="7" height="2.8" fill="#facc15"/>
      <rect x="0" y="-17" width="3" height="2.5" fill="#facc15"/>
      <rect x="4" y="-11" width="6" height="5" rx="1" fill="#b45309" stroke="#78350f" stroke-width=".6"/>
      <rect x="5" y="-10" width="4" height="1.4" fill="#fde68a"/>
    </g>`;
}

function ensureCarNodes(roadYs) {
  const layer = $("#cars-layer");
  if (!layer) return;
  if (carNodes.length === cars.length && carRoadsCount === roadYs.length) {
    if (carNodes.some((n) => !n.isConnected)) carNodes.forEach((n) => layer.appendChild(n));
    return;
  }
  layer.innerHTML = "";
  carNodes = cars.map((car) => {
    const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
    // Tratorzinho com carreta de feno / trator de fazenda leve em SVG
    g.innerHTML = car.truck
      ? `<rect x="0" y="2" width="16" height="10" rx="1" fill="#8b5a2b" stroke="#451a03"/>
         <rect x="2" y="0" width="12" height="6" rx="1" fill="#eab308" stroke="#854d0e"/>
         <rect x="16" y="7" width="4" height="2" fill="#451a03"/>
         <rect x="20" y="3" width="14" height="10" rx="2" fill="#dc2626" stroke="#7f1d1d"/>
         <rect x="22" y="-2" width="7" height="6" fill="#fef08a" stroke="#7f1d1d"/>
         <circle cx="5" cy="13" r="2.5" fill="#111827"/>
         <circle cx="13" cy="13" r="2.5" fill="#111827"/>
         <circle cx="24" cy="14" r="3.5" fill="#111827" stroke="#eab308" stroke-width=".8"/>
         <circle cx="32" cy="14" r="2.2" fill="#111827"/>
         <rect class="car-light" x="33" y="6" width="3" height="3" fill="#fde047"/>`
      : `<rect x="0" y="3" width="18" height="9" rx="2" fill="${car.color}" stroke="#0f172a"/>
         <rect x="3" y="-1" width="8" height="5" fill="#e2e8f0" stroke="#0f172a" stroke-width=".8"/>
         <circle cx="5" cy="13" r="3.2" fill="#111827" stroke="#facc15" stroke-width=".8"/>
         <circle cx="15" cy="13" r="2.2" fill="#111827"/>
         <rect class="car-light" x="17" y="5" width="3" height="3" fill="#fde047"/>`;
    layer.appendChild(g);
    return g;
  });
  carRoadsCount = roadYs.length;
}

function animateCars(ts) {
  const layer = $("#cars-layer");
  const delLayer = $("#delivery-layer");
  if (!layer || !estado) {
    requestAnimationFrame(animateCars);
    return;
  }
  const casas = estado.casas || [];
  const rows = Math.max(1, Math.ceil((casas.length + 1) / 3));
  const roadYs = computeRoadYs(rows);
  ensureCarNodes(roadYs);

  const dt = Math.min(0.05, lastCarTs ? (ts - lastCarTs) / 1000 : 0.016);
  lastCarTs = ts;

  if (!document.hidden) {
    cars.forEach((car, i) => {
      const node = carNodes[i];
      if (!node) return;
      if (car.row >= roadYs.length) {
        node.setAttribute("display", "none");
        return;
      }
      node.removeAttribute("display");
      car.x += car.speed * dt * 60;
      if (car.x > 1630) car.x = -40;
      if (car.x < -50) car.x = 1620;
      const ry = roadYs[car.row];
      const laneY = car.speed > 0 ? ry + 24 : ry + 5;
      node.setAttribute("transform", `translate(${car.x.toFixed(1)}, ${laneY})`);
    });

    if (delLayer) {
      const now = Date.now();
      deliveries = deliveries.filter((d) => now - d.start < COURIER_MS);
      if (deliveries.length) {
        delLayer.innerHTML = deliveries
          .map((d) => {
            const p = Math.min(1, (now - d.start) / COURIER_MS);
            const x = d.from.x + (d.to.x - d.from.x) * p;
            const y = d.from.y + (d.to.y - d.from.y) * p - Math.sin(p * Math.PI) * 16;
            const frame = Math.floor(p * 16) % 2;
            return `<g transform="translate(${x.toFixed(1)}, ${y.toFixed(1)})">${svgWalker(frame)}</g>`;
          })
          .join("");
      } else if (delLayer.childElementCount) {
        delLayer.innerHTML = "";
      }
    }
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
  btnOp.textContent = opOn ? "Shanks - Operador: ON" : "Shanks - Operador: OFF";
  btnOp.className = `hud-pill ${opOn ? "green" : "dark"}`;

  const msgs = estado.mensagens || [];
  if (firstStateLoad) {
    msgs.forEach((m) => seenDeliverIds.add(m.id));
    firstStateLoad = false;
  } else {
    msgs.forEach((m) => {
      if (!seenDeliverIds.has(m.id)) {
        seenDeliverIds.add(m.id);
        if (m.papel === "carteiro" && m.casa) {
          const idx = (estado.casas || []).findIndex((c) => c.slug === m.casa);
          if (idx >= 0) {
            deliveries.push({
              from: {
                x: 40 + (idx % 3) * (HOUSE_W + HOUSE_GAP) + HOUSE_W / 2,
                y: ROW_START_Y + Math.floor(idx / 3) * ROW_STEP_Y + HOUSE_H + 4,
              },
              to: { x: 720, y: 248 },
              start: Date.now(),
            });
          }
        }
      }
    });
  }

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
    { key: "cacador", label: "Nami - Caçadora de Nichos", dot: "#f97316" },
    { key: "viabilidade", label: "Law - Analista de Viabilidade", dot: "#facc15" },
    { key: "cerebro", label: "Vegapunk - Grande Cérebro", dot: "#ec4899" },
  ].filter((i) => !q || i.label.toLowerCase().includes(q));

  const cityItems = [
    { key: "energia", label: "Shanks - Operador (Energia)", dot: "#dc2626" },
    { key: "servidor", label: "Rayleigh - Bibliotecário", dot: "#818cf8" },
    { key: "pedreiro", label: "Jinbe - Pedreiro", dot: "#f59e0b" },
    { key: "demolidor", label: "Garp - Demolidor", dot: "#ef4444" },
    { key: "analista", label: "Mihawk - Analista", dot: "#94a3b8" },
    { key: "correio", label: "Sanji - Carteiro (Correio)", dot: "#3b82f6" },
    { key: "shorteiro", label: "Ace - Shorteiro", dot: "#fb923c" },
    { key: "consultorio", label: "Chopper - Médico (SUS)", dot: "#f472b6" },
    { key: "organizador", label: "Sabo - Organizador", dot: "#14b8a6" },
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
          <span>${esc(isCensored() ? maskCasa(casa) : casa.nome)}</span>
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
  const pend = tarefas.find((t) => t.estado === "aguardando_aprovacao" || t.estado === "parcial");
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
          <label>Canais de referência (1 por linha, até 10 por coleta) — ${(casa.referencias || []).length} cadastrado(s)</label>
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
          ? `<div class="card"><strong>Auditoria · ${esc(maskText(pend.video_pasta || pend.id))}</strong><p>${esc(maskText(pend.resumo))}</p>
             ${pend.estado === "parcial" ? "Peça uma correção abaixo." : `<button class="hud-pill green" onclick="aprovarUnica('${esc(pend.id)}','aprovar')">Liberar para Carteiro</button>`}</div>`
          : ""
      }
      <div class="card">
        <strong>Correção Direta (Auditor → Responsável)</strong>
        <div class="form-row" style="margin-top:6px;">
          <label>Enviar correção para</label>
          <select id="aud-destino">
            <option value="roteirista">Robin - Roteirista</option>
            <option value="narrador">Brook - Narrador</option>
            <option value="editor" selected>Franky - Editor</option>
            <option value="designer">Usopp - Designer</option>
            <option value="pauteiro">Luffy - Pauteiro</option>
          </select>
        </div>
        <div class="form-row"><label>O que corrigir (salva regra permanente no servidor)</label><textarea id="aud-corr-txt" rows="3" placeholder="Ex.: Gancho fraco nos primeiros 15s, ou narração com pausa longa..."></textarea></div>
        <button class="hud-pill red" onclick="enviarCorrecaoAuditor('${esc(slug)}','${esc(pend?.id || "")}')">Enviar correção ao responsável</button>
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
    let envNoRepo = Boolean(estado.env_no_repo);
    try {
      const chRes = await apiGet("/api/chaves");
      chaves = chRes.chaves || {};
      if (typeof chRes.env_no_repo === "boolean") envNoRepo = chRes.env_no_repo;
    } catch (_) {}

    const keyLabels = [
      ["PEXELS_API_KEY", "Pexels (mídia grátis)"],
      ["PIXABAY_API_KEY", "Pixabay (mídia grátis)"],
      ["ELEVENLABS_API_KEY", "ElevenLabs (voz)"],
      ["GEMINI_API_KEY", "Gemini API (voz/imagem)"],
      ["OPENAI_API_KEY", "OpenAI API"],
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
        <strong>Chaves de API (.env externo — mascaradas)</strong>
        <p class="drawer-sub">Gravadas fora do repositório (pasta de perfil do usuário). Nunca exibidas completas nem expostas aos CLIs.</p>
        ${envNoRepo ? `<p class="drawer-sub" style="color:#fbbf24;">⚠ Existe um .env antigo na raiz do projeto. Salve novamente aqui e remova o da raiz antes do modo REAL.</p>` : ""}
        ${keyLabels
          .map(([k, lbl]) => {
            const info = chaves[k] || { configurada: false, mascara: "" };
            return `<div class="form-row" style="margin-top:6px;">
              <label>${esc(lbl)} ${info.configurada ? `<span style="color:#4ade80">(${isCensored() ? "configurada" : esc(info.mascara)})</span>` : `<span style="color:#64748b">(vazia)</span>`}</label>
              <input id="env-${k}" type="password" placeholder="${info.configurada ? "Digite nova chave para trocar..." : "Cole a chave aqui..."}">
            </div>`;
          })
          .join("")}
        <button class="hud-pill green" onclick="salvarChavesEnv()">🔐 Salvar chaves no .env</button>
      </div>`;
    return openDrawer("⚡ Shanks - Operador · Energia & Config.", "Rodízio 95%, Pipeline Híbrido e .env", html, { type: "civic", key });
  }

  if (key === "servidor") {
    const html = `
      <div class="card">
        <p><strong>${estado.servidor?.total_registros || 0} registros</strong> armazenados entre memórias das casas, lições do Zoro - Auditor e conversas do Vegapunk - Grande Cérebro.</p>
        <a class="hud-pill blue" href="/api/memoria/exportar" download style="text-decoration:none;">⬇ Exportar Memória (TXT)</a>
      </div>
      <div class="card">
        <button class="hud-pill dark" onclick="dispararGlobal('bibliotecario','Organizar lições e gerar relatório do dia.')">📚 Rayleigh - Bibliotecário (Organizar Memória)</button>
      </div>`;
    return openDrawer("🖥️ Rayleigh - Bibliotecário · Servidor", "Histórico permanente da Fazenda", html, { type: "civic", key });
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
    return openDrawer("🏥 Chopper - Médico · Consultório (SUS)", "Fila sequencial inteligente", html, { type: "civic", key });
  }

  if (key === "organizador") {
    const html = `
      <div class="card">
        <strong>Sabo - Organizador de Canal & Agendamento</strong>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="org-casa">${optsCasas}</select></div>
        <div class="form-row"><label>Pedido livre (subir vídeos do Correio, agendar privados, playlists, comunidade, comentário fixado)</label>
          <textarea id="org-instr" rows="4" placeholder="Ex.: Pegar vídeos prontos do Correio, otimizar tags/descrições, organizar playlists e preparar post da comunidade."></textarea>
        </div>
        <button class="hud-pill blue" onclick="enviarOrganizador()">📅 Enviar para Sabo - Organizador</button>
      </div>`;
    return openDrawer("📅 Sabo - Organizador", "Publicação, playlists e comunidade", html, { type: "civic", key });
  }

  if (key === "shorteiro") {
    const html = `
      <div class="card">
        <strong>Ace - Shorteiro (1 a 30 Shorts)</strong>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="sh-casa">${optsCasas}</select></div>
        <div class="form-row"><label>Quantidade de Shorts (1–30)</label><input id="sh-qtd" type="number" min="1" max="30" value="5"></div>
        <div class="form-row"><label>Link de Short referência (opcional)</label><input id="sh-ref" placeholder="https://youtube.com/shorts/..."></div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill blue" onclick="enviarShorteiro(false)">✂️ Criar Agora</button>
          <button class="hud-pill dark" onclick="enviarShorteiro(true)">🏥 Agendar no Consultório</button>
        </div>
      </div>`;
    return openDrawer("✂️ Ace - Shorteiro", "Adapta Shorts virais para qualquer nicho", html, { type: "civic", key });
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
                ${p.pronto
                  ? `<a class="hud-pill blue" href="/arquivo?c=${encodeURIComponent(p.caminho + '/final.mp4')}" target="_blank" rel="noopener">Ver vídeo</a>` +
                    (p.postado
                      ? `<span style="color:#4ade80;">Postado</span><button class="hud-pill dark" onclick="prepararLimpeza('${esc(p.casa)}','${esc(p.video)}')">🗑️ Limpar 04-Material</button>`
                      : `<button class="hud-pill green" onclick="marcarPostado('${esc(p.caminho)}')">✓ Postei</button>`)
                  : `<span>${p.simulado ? "Simulação sem MP4" : "Pacote incompleto ou sem validação"}</span>`}
              </div>
              <div id="clean-confirm-${esc(p.casa)}-${esc(p.video)}"></div>
            </div>`
          )
          .join("")
      : `<div class="card">Nenhum pacote no Correio ainda.</div>`;
    return openDrawer("📮 Sanji - Carteiro · Correio", "Entregas e simulações", html, { type: "civic", key });
  }

  if (key === "cacador" || key === "viabilidade" || key === "laboratorio") {
    const html = `
      <div class="card">
        <div class="form-row"><label>Foco de pesquisa</label><input id="lab-q" value="Buscar 5 nichos dark em alta no Brasil e exterior com baixo risco."></div>
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          <button class="hud-pill blue" onclick="dispararGlobal('cacador', document.getElementById('lab-q').value)">🔭 Nami - Caçadora</button>
          <button class="hud-pill green" onclick="dispararGlobal('viabilidade', document.getElementById('lab-q').value)">📐 Law - Viabilidade</button>
          <button class="hud-pill purple" onclick="openBrainOverlay()">🧠 Vegapunk - Grande Cérebro</button>
        </div>
      </div>`;
    return openDrawer("🔬 Laboratório · Nami, Law & Vegapunk", "Pesquisa, viabilidade e estratégia", html, { type: "civic", key });
  }

  if (key === "pedreiro" || key === "praca") {
    openNewChannelModal();
    return;
  }

  if (key === "analista") {
    const html = `<div class="card"><p><strong>Mihawk - Analista</strong> avalia as entregas semanais e atribui notas <strong>S, A, B, C, D ou E</strong> em cada casa.</p>
      <button class="hud-pill blue" onclick="rodarAnalista()">📊 Rodar Análise Semanal</button></div>`;
    return openDrawer("📊 Mihawk - Analista de Desempenho", "Notas semanais da Fazenda", html, { type: "civic", key });
  }

  if (key === "demolidor") {
    const html = `
      <div class="card">
        <strong>Garp - Demolidor (Enviar Casa para Lixeira)</strong>
        <div class="form-row" style="margin-top:6px;"><label>Casa</label><select id="dem-slug">${optsCasas}</select></div>
        <div class="form-row"><label>Confirme digitando o nome exato do canal</label><input id="dem-conf" placeholder="Nome exato"></div>
        <button class="hud-pill red" onclick="demolirCasaDrawer()">🏚️ Demolir Casa (Lixeira)</button>
      </div>`;
    return openDrawer("🏚️ Garp - Demolidor", "Arquiva e envia pastas para a Lixeira", html, { type: "civic", key });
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
            const chLabel = getCharMeta(t.papel).nome;
            return `<div class="card">
              <strong>CASA ${casa?.numero || "?"} · ${esc(chLabel)}${t.estado === "parcial" ? " · PARCIAL" : ""}</strong>
              <p>${esc(maskText(t.resumo || t.pergunta))}</p>
              <div class="form-row"><input id="apv-cmt-${esc(t.id)}" placeholder="Comentário..."></div>
              <div style="display:flex;gap:6px;flex-wrap:wrap;">
                ${t.papel === "pauteiro" && t.estado !== "parcial"
                  ? `<button class="hud-pill green" onclick="openRoleDrawer('${esc(t.casa)}','pauteiro')">Escolher temas</button>`
                  : `${t.estado === "parcial" && ["auditor", "pauteiro"].includes(t.papel) ? "" : `<button class="hud-pill green" onclick="aprovarUnica('${esc(t.id)}','aprovar')">Aprovar</button>`}
                     <button class="hud-pill red" onclick="aprovarUnica('${esc(t.id)}','ajuste')">Ajuste</button>`}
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
  }).catch((err) => showToast(err.message, "err"));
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

function renderBrainNotice(casaSlug) {
  const casaObj = (estado?.casas || []).find((c) => c.slug === casaSlug);
  const label = casaObj ? maskCasa(casaObj) : maskText(casaSlug);
  return `<div class="brain-notice">Cada conversa usa só a memória do canal escolhido (<code>${esc(label)}</code>) e é guardada só nele. Nada se mistura entre canais.</div>`;
}

async function loadBrainHistory(keepNew = false) {
  if (!activeBrainCasa) return;
  try {
    const res = await apiGet(`/api/cerebro/historico?casa=${encodeURIComponent(activeBrainCasa)}`);
    const convs = res.conversas || [];
    const histSel = $("#brain-hist-select");
    histSel.innerHTML = `<option value="">Nova conversa (${convs.length} salvas)</option>` + convs.map((c) => `<option value="${esc(c.id)}">${esc(maskText(c.titulo))}</option>`).join("");
    if (keepNew) {
      activeBrainConvId = "";
      histSel.value = "";
    } else if (activeBrainConvId && convs.some((c) => c.id === activeBrainConvId)) {
      histSel.value = activeBrainConvId;
    } else {
      activeBrainConvId = convs.length ? convs[convs.length - 1].id : "";
      histSel.value = activeBrainConvId;
    }

    const activeConv = convs.find((c) => c.id === activeBrainConvId);
    const box = $("#brain-messages");
    box.innerHTML = renderBrainNotice(activeBrainCasa);
    if (activeConv) {
      activeConv.mensagens.forEach((m) => {
        const div = document.createElement("div");
        div.className = `brain-bubble ${m.autor === "voce" ? "voce" : "cerebro"}`;
        div.textContent = maskText(m.texto);
        box.appendChild(div);
      });
      box.scrollTop = box.scrollHeight;
    }
  } catch (err) {
    showToast(err.message, "err");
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
    <button class="hud-pill blue" onclick="criarCasa()">🧱 Jinbe - Pedreiro: Construir Casa</button>`;
  openCenterModal("+ Nova Casa (Canal Dark)", "Jinbe - Pedreiro cria as pastas, memória e abre a linha de produção", html);
}

/* ==================== Global Action Handlers ==================== */
window.aprovarTemas = async (slug, reprocurar) => {
  try {
    const checks = Array.from(document.querySelectorAll(".tema-chk:checked")).map((el) => el.value);
    if (!reprocurar && !checks.length) return showToast("Marque ao menos uma pauta.", "err");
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
    if (res.erros?.length) showToast(res.erros.join(" "), "err");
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

window.enviarCorrecaoAuditor = async (slug, tarefa) => {
  try {
    await apiPost("/api/auditor/correcao", { casa: slug, tarefa, papel_destino: $("#aud-destino").value, texto: $("#aud-corr-txt").value, salvar_regra: true });
    await refreshEstado();
    openRoleDrawer(slug, "auditor");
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
  if (approvalsInFlight.has(tid)) return;
  approvalsInFlight.add(tid);
  try {
    const cmt = document.getElementById(`apv-cmt-${tid}`);
    await apiPost("/api/aprovar", { tarefa: tid, decisao, comentario: cmt ? cmt.value : "" });
    await refreshEstado();
    showToast(decisao === "aprovar" ? "Etapa aprovada!" : "Ajuste enviado para revisão.", "ok");
    if (currentDrawer?.type === "approvals") openApprovalDrawer();
    else if (currentDrawer?.type === "role") openRoleDrawer(currentDrawer.slug, currentDrawer.papel);
  } catch (e) {
    showToast(e.message, "err");
  } finally {
    approvalsInFlight.delete(tid);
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
  ["PEXELS_API_KEY", "PIXABAY_API_KEY", "ELEVENLABS_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY", "DARKPLANNER_API_KEY", "YOUTUBE_API_KEY"].forEach((k) => {
    const el = document.getElementById(`env-${k}`);
    if (el && el.value.trim()) payload[k] = el.value.trim();
  });
  if (!Object.keys(payload).length) return showToast("Digite ao menos uma chave para salvar.", "warn");
  try {
    await apiPost("/api/chaves", { chaves: payload });
    await refreshEstado();
    showToast("Chaves gravadas com segurança no .env externo (fora do repositório)!", "ok");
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
  if (refreshing) return;
  refreshing = true;
  try {
    estado = await apiGet("/api/estado");
    renderHUD();
    renderSidebar();
    renderCivicRow();
    renderHouses();
  } catch (err) {
    console.error(err);
  } finally {
    refreshing = false;
  }
}

function bindEvents() {
  const vp = $("#village-viewport");
  const pointers = new Map();
  let pinchPrev = null;

  function zoomAt(nextScale, mx, my) {
    const next = Math.max(ZOOM_STEPS[0], Math.min(ZOOM_STEPS[ZOOM_STEPS.length - 1], nextScale));
    cam.x = mx - ((mx - cam.x) / cam.scale) * next;
    cam.y = my - ((my - cam.y) / cam.scale) * next;
    cam.scale = next;
    applyCamera();
  }

  vp.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" && e.button !== 0) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 1) {
      isDragging = true;
      didDrag = false;
      dragStart = { x: e.clientX - cam.x, y: e.clientY - cam.y };
    } else if (pointers.size === 2) {
      isDragging = false;
      for (const id of pointers.keys()) {
        try {
          vp.setPointerCapture(id);
        } catch (_) {}
      }
      const [a, b] = Array.from(pointers.values());
      pinchPrev = {
        dist: Math.hypot(a.x - b.x, a.y - b.y) || 1,
        mx: (a.x + b.x) / 2,
        my: (a.y + b.y) / 2,
      };
    }
  });

  vp.addEventListener("pointermove", (e) => {
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 2 && pinchPrev) {
      const [a, b] = Array.from(pointers.values());
      const dist = Math.hypot(a.x - b.x, a.y - b.y) || 1;
      const mx = (a.x + b.x) / 2;
      const my = (a.y + b.y) / 2;
      const rect = vp.getBoundingClientRect();
      const factor = dist / (pinchPrev.dist || dist);
      const nextScale = Math.max(ZOOM_STEPS[0], Math.min(2.5, cam.scale * factor));
      cam.x = mx - rect.left - ((mx - rect.left - cam.x) / cam.scale) * nextScale;
      cam.y = my - rect.top - ((my - rect.top - cam.y) / cam.scale) * nextScale;
      cam.x += mx - pinchPrev.mx;
      cam.y += my - pinchPrev.my;
      cam.scale = nextScale;
      pinchPrev = { dist, mx, my };
      applyCamera();
      return;
    }
    if (!isDragging) return;
    const nx = e.clientX - dragStart.x;
    const ny = e.clientY - dragStart.y;
    if (Math.hypot(nx - cam.x, ny - cam.y) > 4) {
      didDrag = true;
      try {
        vp.setPointerCapture(e.pointerId);
      } catch (_) {}
    }
    cam.x = nx;
    cam.y = ny;
    applyCamera();
  });

  const endPointer = (e) => {
    pointers.delete(e.pointerId);
    if (pointers.size < 2) pinchPrev = null;
    if (pointers.size === 0) isDragging = false;
  };
  vp.addEventListener("pointerup", endPointer);
  vp.addEventListener("pointercancel", endPointer);

  vp.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const rect = vp.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const next = e.deltaY < 0
        ? ZOOM_STEPS.find((s) => s > cam.scale + 0.01) || ZOOM_STEPS[ZOOM_STEPS.length - 1]
        : [...ZOOM_STEPS].reverse().find((s) => s < cam.scale - 0.01) || ZOOM_STEPS[0];
      zoomAt(next, mx, my);
    },
    { passive: false }
  );

  const ro = new ResizeObserver(() => {
    const rect = vp.getBoundingClientRect();
    if (vp._lastW && vp._lastH) {
      cam.x += (rect.width - vp._lastW) / 2;
      cam.y += (rect.height - vp._lastH) / 2;
    }
    vp._lastW = rect.width;
    vp._lastH = rect.height;
    applyCamera();
  });
  ro.observe(vp);
  requestAnimationFrame(() => {
    const r = vp.getBoundingClientRect();
    vp._lastW = r.width;
    vp._lastH = r.height;
  });

  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    closeDrawer();
    closeCenterModal();
    $("#brain-overlay").classList.add("hidden");
  });

  $("#village-svg").addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    const el = e.target.closest("[data-role],[data-widget],[data-civic],[data-toggle-casa],[data-new-house]");
    if (!el) return;
    e.preventDefault();
    el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  });

  $("#village-svg").addEventListener("click", async (e) => {
    if (didDrag) return;
    const houseGroup = e.target.closest("[data-house]");
    if (houseGroup && document.body.classList.contains("zoom-far")) {
      focusHouse(houseGroup.getAttribute("data-house"));
      return;
    }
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
    nightManual = true;
    applyNight(!lightsOff);
  });
  $("#btn-censura").addEventListener("click", (e) => {
    withBusy(e.currentTarget, async () => {
      try {
        await apiPost("/api/config/tema", { modo_gravacao: !isCensored() });
        await refreshEstado();
        showToast(isCensored() ? "Censura ligada." : "Censura desligada.", "info");
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });
  $("#btn-operario").addEventListener("click", (e) => {
    withBusy(e.currentTarget, async () => {
      try {
        const next = estado?.operario_ligado ? "desligar" : "ligar";
        await apiPost("/api/operario", { acao: next });
        await refreshEstado();
        const ligado = Boolean(estado?.operario_ligado);
        showToast(ligado ? "Shanks - Operador LIGADO!" : "Shanks - Operador desligado.", ligado ? "ok" : "info");
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });
  $("#btn-ciclo-unico").addEventListener("click", (e) => {
    withBusy(
      e.currentTarget,
      async () => {
        try {
          const res = await apiPost("/api/operario", { acao: "rodar_uma" });
          await refreshEstado();
          showToast(`1 ciclo executado (${(res.resultados || []).length} tarefa(s) processada(s)).`, "ok");
        } catch (err) {
          showToast(err.message, "err");
        }
      },
      "Rodando..."
    );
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
    await loadBrainHistory(!activeBrainConvId);
  });
  $("#brain-new-conv")?.addEventListener("click", async () => {
    activeBrainConvId = "";
    await loadBrainHistory(true);
    $("#brain-input")?.focus();
  });
  $("#brain-send").addEventListener("click", () => {
    withBusy(
      "#brain-send",
      async () => {
        const inp = $("#brain-input");
        const msg = inp.value.trim();
        if (!msg || !activeBrainCasa) {
          showToast("Escolha o canal e escreva uma mensagem.", "warn");
          return;
        }
        const box = $("#brain-messages");
        const temp = document.createElement("div");
        temp.className = "brain-bubble cerebro brain-thinking";
        temp.textContent = "Pensando...";
        box.appendChild(temp);
        box.scrollTop = box.scrollHeight;
        try {
          const res = await apiPost("/api/cerebro/mensagem", { casa: activeBrainCasa, conversa_id: activeBrainConvId, mensagem: msg });
          activeBrainConvId = res.conversa.id;
          inp.value = "";
          await loadBrainHistory();
          await refreshEstado();
        } catch (err) {
          temp.remove();
          showToast(err.message, "err");
        }
      },
      "Pensando..."
    );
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
    $(sel).addEventListener("click", async (e) => {
      try {
        await withBusy(e.currentTarget, () =>
          apiPost("/api/cerebro/acao", { casa: activeBrainCasa, conversa_id: activeBrainConvId, acao })
        );
        await refreshEstado();
        showToast(msg, "ok");
        if (acao === "encerrar_guardar") $("#brain-overlay").classList.add("hidden");
      } catch (err) {
        showToast(err.message, "err");
      }
    });
  });
  $("#brain-minimize").addEventListener("click", () => $("#brain-overlay").classList.add("hidden"));
  $("#brain-close").addEventListener("click", () => $("#brain-overlay").classList.add("hidden"));
}

applyNight(isNightHour());
bindEvents();
refreshEstado().then(() => requestAnimationFrame(fitToScreen));
setInterval(() => {
  if (!document.hidden) refreshEstado();
}, 3000);
setInterval(() => {
  if (!nightManual) applyNight(isNightHour());
}, 60000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) refreshEstado();
});
requestAnimationFrame(animateCars);

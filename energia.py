"""Controle de energia (cotas diária/semanal por motor de IA) e livro-caixa."""
from __future__ import annotations

from datetime import datetime, time as dt_time, timedelta
from typing import Any

from storage import BASE_DIR, DADOS_DIR, now_iso, read_json, today_str, update_json, write_json

CONFIG_PATH = BASE_DIR / "config.json"
ENERGIA_PATH = DADOS_DIR / "energia.json"

DEFAULT_ENERGIA = {
    "ultimo_reset": "",
    "motores": {
        "opencode": {"label": "OpenCode Go", "pct_semana": 0.0, "pct_hoje": 0.0, "dia_atual": ""},
        "codex": {"label": "Codex", "pct_semana": 0.0, "pct_hoje": 0.0, "dia_atual": ""},
        "claude": {"label": "Claude Code", "pct_semana": 0.0, "pct_hoje": 0.0, "dia_atual": ""},
    },
    "livro_caixa": [],
}


def _parse_hhmm(hhmm: str, fallback: dt_time) -> dt_time:
    try:
        parts = [int(p) for p in hhmm.strip().split(":")]
        return dt_time(parts[0], parts[1])
    except Exception:
        return fallback


def dentro_horario(config: dict[str, Any]) -> bool:
    """Verifica se o horário local atual está dentro da janela configurada."""
    cfg_e = config.get("energia", {})
    ini = _parse_hhmm(cfg_e.get("horario_inicio", "07:00"), dt_time(7, 0))
    fim = _parse_hhmm(cfg_e.get("horario_fim", "23:30"), dt_time(23, 30))
    agora = datetime.now().time()
    if ini <= fim:
        return ini <= agora <= fim
    return agora >= ini or agora <= fim


_DIAS_SEMANA = {
    "segunda": 0,
    "terca": 1,
    "terça": 1,
    "quarta": 2,
    "quinta": 3,
    "sexta": 4,
    "sabado": 5,
    "sábado": 5,
    "domingo": 6,
}


def _reset_referencia(config: dict[str, Any], agora: datetime | None = None) -> datetime:
    """Retorna o último reset semanal previsto (dia/hora configurados) até agora."""
    agora = agora or datetime.now().astimezone()
    cfg_e = config.get("energia", {})
    dia_nome = str(cfg_e.get("reset_dia", "domingo")).strip().lower()
    dia_alvo = _DIAS_SEMANA.get(dia_nome, 6)
    hora = _parse_hhmm(str(cfg_e.get("reset_hora", "21:00")), dt_time(21, 0))
    delta = (agora.weekday() - dia_alvo) % 7
    candidato = (agora - timedelta(days=delta)).replace(
        hour=hora.hour, minute=hora.minute, second=0, microsecond=0
    )
    if candidato > agora:
        candidato -= timedelta(days=7)
    return candidato


def _normalize_week_counters(data: dict[str, Any], config: dict[str, Any]) -> bool:
    """Zera a cota semanal quando o reset configurado (padrão: domingo 21:00) já passou."""
    referencia = _reset_referencia(config)
    ultimo_raw = str(data.get("ultimo_reset") or "").strip()
    ultimo: datetime | None = None
    if ultimo_raw:
        try:
            ultimo = datetime.fromisoformat(ultimo_raw)
            if ultimo.tzinfo is None:
                ultimo = ultimo.astimezone()
        except ValueError:
            ultimo = None

    mudou = False
    if ultimo is None:
        data["ultimo_reset"] = referencia.isoformat(timespec="seconds")
        return True
    if ultimo < referencia:
        for m in data.get("motores", {}).values():
            if float(m.get("pct_semana", 0.0)) != 0.0:
                m["pct_semana"] = 0.0
                mudou = True
        data["ultimo_reset"] = referencia.isoformat(timespec="seconds")
        return True
    return mudou


def _normalize_counters(data: dict[str, Any], config: dict[str, Any]) -> bool:
    """Aplica reset diário e semanal em memória; retorna True se algo mudou."""
    mudou = False
    hoje = today_str()
    motores = data.setdefault("motores", {})
    for key, label in [("opencode", "OpenCode Go"), ("codex", "Codex"), ("claude", "Claude Code")]:
        m = motores.setdefault(key, {"label": label, "pct_semana": 0.0, "pct_hoje": 0.0, "dia_atual": hoje})
        m.setdefault("label", label)
        if m.get("dia_atual") != hoje:
            m["dia_atual"] = hoje
            m["pct_hoje"] = 0.0
            mudou = True
    if _normalize_week_counters(data, config):
        mudou = True
    return mudou


def status_energia(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Retorna o estado atualizado da energia por motor e regras vigentes."""
    if config is None:
        config = read_json(CONFIG_PATH, {})
    cfg_e = config.get("energia", {})
    teto_dia = float(cfg_e.get("teto_dia_pct", 14.3))
    reserva = float(cfg_e.get("reserva_pct", 2.0))
    limite_efetivo_dia = max(0.0, teto_dia - reserva)
    em_horario = dentro_horario(config)

    # Lê sem gravar; só persiste quando o dia ou a semana realmente viraram.
    data = read_json(ENERGIA_PATH, DEFAULT_ENERGIA)
    if _normalize_counters(data, config):
        write_json(ENERGIA_PATH, data)
    motores_out = {}
    for k, m in data.get("motores", {}).items():
        pct_sem = round(float(m.get("pct_semana", 0.0)), 2)
        pct_hoje = round(float(m.get("pct_hoje", 0.0)), 2)
        disponivel = em_horario and pct_hoje < limite_efetivo_dia and pct_sem < (100.0 - reserva)
        motores_out[k] = {
            "label": m.get("label", k),
            "pct_semana": pct_sem,
            "pct_hoje": pct_hoje,
            "dia_atual": m.get("dia_atual", today_str()),
            "ultima_calibracao": m.get("ultima_calibracao", ""),
            "disponivel": disponivel,
        }

    return {
        "em_horario": em_horario,
        "horario_inicio": cfg_e.get("horario_inicio", "07:00"),
        "horario_fim": cfg_e.get("horario_fim", "23:30"),
        "teto_dia_pct": teto_dia,
        "reserva_pct": reserva,
        "limite_efetivo_dia_pct": round(limite_efetivo_dia, 2),
        "reset_dia": cfg_e.get("reset_dia", "domingo"),
        "reset_hora": cfg_e.get("reset_hora", "21:00"),
        "ultimo_reset": data.get("ultimo_reset", ""),
        "motores": motores_out,
        "livro_caixa": data.get("livro_caixa", [])[-40:],
    }


def pode_executar(motor: str, custo_estimado_usd: float, config: dict[str, Any] | None = None) -> tuple[bool, str]:
    """Decide se o motor informado pode iniciar nova tarefa agora."""
    if config is None:
        config = read_json(CONFIG_PATH, {})
    modo = config.get("motores", {}).get("modo_execucao", "simulacao")
    if modo == "simulacao":
        return True, "modo_simulacao"

    st = status_energia(config)
    if not st["em_horario"]:
        return False, f"Fora do horário de trabalho ({st['horario_inicio']}–{st['horario_fim']})."

    m = st["motores"].get(motor)
    if not m:
        return True, "ok"

    est_sem = float(config.get("energia", {}).get("estimativa_semana_usd", {}).get(motor, 50.0))
    est_pct = (max(0.0, custo_estimado_usd) / max(1.0, est_sem)) * 100.0 if custo_estimado_usd else 0.0
    if m["pct_semana"] >= (100.0 - st["reserva_pct"]):
        return False, f"{m['label']} atingiu o limite semanal com reserva."
    if m["pct_hoje"] >= st["limite_efetivo_dia_pct"]:
        return False, f"{m['label']} atingiu o teto diário ({m['pct_hoje']}% / {st['limite_efetivo_dia_pct']}%)."
    if (m["pct_hoje"] + est_pct * 0.25) > st["teto_dia_pct"]:
        return False, f"{m['label']} próximo do teto diário."
    return True, "ok"


def escolher_motor_disponivel(preferido: str, config: dict[str, Any] | None = None) -> str:
    """Retorna o motor preferido ou rotaciona para o próximo ativo abaixo de limite_rotacao_pct (95%)."""
    if config is None:
        config = read_json(CONFIG_PATH, {})
    m_cfg = config.get("motores", {})
    disponiveis = m_cfg.get("disponiveis", {})
    limite_rot = float(m_cfg.get("limite_rotacao_pct", 95.0))
    ordem = list(m_cfg.get("rotacao") or ["opencode", "codex", "claude"])
    candidatos = [preferido] + [m for m in ordem if m != preferido]

    st = status_energia(config)
    for cand in candidatos:
        info_cfg = disponiveis.get(cand, {})
        if not info_cfg.get("ativo", False):
            continue
        pct_sem = float(st["motores"].get(cand, {}).get("pct_semana", 0.0))
        if pct_sem < limite_rot:
            return cand
    return preferido


def calibrar(motor: str, pct_semana: float, config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Atualiza manualmente a % semanal vista pelo usuário no painel da IA."""
    if config is None:
        config = read_json(CONFIG_PATH, {})
    pct = max(0.0, min(100.0, float(pct_semana)))

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        _normalize_counters(data, config)
        m = data["motores"].setdefault(motor, {"label": motor, "pct_semana": 0.0, "pct_hoje": 0.0, "dia_atual": today_str()})
        m["pct_semana"] = round(pct, 2)
        if pct == 0.0:
            m["pct_hoje"] = 0.0
        m["ultima_calibracao"] = now_iso()
        return data

    return update_json(ENERGIA_PATH, DEFAULT_ENERGIA, _mutate)


def registrar_uso(
    motor: str,
    casa: str,
    papel: str,
    tarefa_id: str,
    custo_usd: float,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Soma o gasto estimado da rodada no motor e grava no livro-caixa."""
    if config is None:
        config = read_json(CONFIG_PATH, {})
    est_sem = float(config.get("energia", {}).get("estimativa_semana_usd", {}).get(motor, 50.0))
    pct_delta = round((max(0.0, float(custo_usd)) / max(1.0, est_sem)) * 100.0, 3)

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        _normalize_counters(data, config)
        m = data["motores"].setdefault(motor, {"label": motor, "pct_semana": 0.0, "pct_hoje": 0.0, "dia_atual": today_str()})
        m["pct_semana"] = round(min(100.0, float(m.get("pct_semana", 0.0)) + pct_delta), 2)
        m["pct_hoje"] = round(min(100.0, float(m.get("pct_hoje", 0.0)) + pct_delta), 2)
        livro = data.setdefault("livro_caixa", [])
        livro.append(
            {
                "ts": now_iso(),
                "tarefa": tarefa_id,
                "motor": motor,
                "casa": casa,
                "papel": papel,
                "custo_usd": round(float(custo_usd), 4),
                "pct_estimada": pct_delta,
            }
        )
        if len(livro) > 300:
            data["livro_caixa"] = livro[-300:]
        return data

    return update_json(ENERGIA_PATH, DEFAULT_ENERGIA, _mutate)

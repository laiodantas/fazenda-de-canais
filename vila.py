"""Servidor local da Vila dos Canais · MarineFord (127.0.0.1) e API REST completa."""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import secrets
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

import energia
import entrega
import lixeira
import operario
import pesquisador
import pipeline_hibrido
from storage import (
    ALLOWED_ENV_KEYS,
    APP_DIR,
    BASE_DIR,
    CANAIS_DIR,
    CORREIO_DIR,
    DADOS_DIR,
    FUNCIONARIOS_DIR,
    KIT_ENV_KEYS,
    MEMORIA_DIR,
    RELATORIOS_DIR,
    _parse_env_file,
    append_mensagem,
    carregar_env_seguro,
    env_no_repositorio,
    external_env_path,
    is_within,
    now_iso,
    read_json,
    safe_slug,
    today_str,
    update_json,
)

CONFIG_PATH = BASE_DIR / "config.json"
VILA_PATH = DADOS_DIR / "vila.json"
FILA_PATH = DADOS_DIR / "fila.json"
MENSAGENS_PATH = DADOS_DIR / "mensagens.json"
CONSULTORIO_PATH = DADOS_DIR / "consultorio.json"
CEREBRO_DIR = DADOS_DIR / "cerebro"
CATALOGO_PATH = FUNCIONARIOS_DIR / "catalogo.json"

HOUSE_COLORS = ["#ef4444", "#f59e0b", "#22c55e", "#0ea5e9", "#6366f1", "#a855f7"]
MANAGER = operario.OperarioManager(auto_recover=False)
CSRF_TOKEN = secrets.token_hex(24)

_JOBS_LOCK = threading.Lock()
_JOBS: dict[str, dict[str, Any]] = {}

_CACHE_LOCK = threading.Lock()
_SCAN_CACHE: dict[str, tuple[float, Any]] = {}


def _cached(key: str, ttl: float, loader: Callable[[], Any]) -> Any:
    now = time.monotonic()
    with _CACHE_LOCK:
        hit = _SCAN_CACHE.get(key)
        if hit and (now - hit[0]) < ttl:
            return hit[1]
    val = loader()
    with _CACHE_LOCK:
        _SCAN_CACHE[key] = (now, val)
    return val


def _invalidate_state_cache() -> None:
    with _CACHE_LOCK:
        _SCAN_CACHE.clear()


def _start_bg_job(tipo: str, fn: Callable[[], Any]) -> dict[str, Any]:
    jid = f"J-{int(time.time() * 1000)}-{secrets.token_hex(3)}"
    entry: dict[str, Any] = {
        "id": jid,
        "tipo": tipo,
        "estado": "rodando",
        "criado": now_iso(),
        "fim": None,
        "resultado": None,
        "erro": "",
    }
    with _JOBS_LOCK:
        _JOBS[jid] = entry
        if len(_JOBS) > 60:
            for old_k in list(_JOBS.keys())[:-60]:
                _JOBS.pop(old_k, None)

    def _run() -> None:
        try:
            res = fn()
            with _JOBS_LOCK:
                entry["estado"] = "concluido"
                entry["resultado"] = res
                entry["fim"] = now_iso()
        except Exception as exc:
            with _JOBS_LOCK:
                entry["estado"] = "erro"
                entry["erro"] = str(exc)
                entry["fim"] = now_iso()
        finally:
            _invalidate_state_cache()

    threading.Thread(target=_run, name=f"job-{tipo}-{jid}", daemon=True).start()
    return {"ok": True, "assincrono": True, "job_id": jid, "estado": "rodando"}


def _get_job(jid: str) -> dict[str, Any] | None:
    with _JOBS_LOCK:
        item = _JOBS.get(jid)
        return dict(item) if item else None


def _mask_secret(val: str) -> str:
    s = (val or "").strip()
    if not s:
        return ""
    return ("••••" + s[-4:]) if len(s) > 4 else "••••"


def _load_env_masked() -> dict[str, dict[str, Any]]:
    """Retorna apenas status e máscara (últimos 4 caracteres) das chaves do .env externo (e legado)."""
    legacy = _parse_env_file(BASE_DIR / ".env")
    ext = _parse_env_file(external_env_path())
    merged = {**legacy, **{k: v for k, v in ext.items() if v}}
    out = {k: {"configurada": False, "mascara": ""} for k in ALLOWED_ENV_KEYS}
    for k in ALLOWED_ENV_KEYS:
        v = merged.get(k, "").strip()
        if v:
            out[k] = {"configurada": True, "mascara": _mask_secret(v)}
    return out


def _load_env_status() -> dict[str, bool]:
    masked = _load_env_masked()
    return {k: v["configurada"] for k, v in masked.items()}


def _write_env_file(path: Path, updates: dict[str, str]) -> None:
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines() if path.exists() else []
    seen = set()
    out_lines = []
    for line in lines:
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k = s.split("=", 1)[0].strip()
            if k in updates:
                out_lines.append(f"{k}={updates[k]}")
                seen.add(k)
                continue
        out_lines.append(line)
    for k, v in updates.items():
        if k not in seen:
            out_lines.append(f"{k}={v}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")


def _save_env_keys(raw_updates: dict[str, Any]) -> dict[str, dict[str, Any]]:
    clean: dict[str, str] = {}
    for k, v in (raw_updates or {}).items():
        if k not in ALLOWED_ENV_KEYS:
            continue
        val = str(v or "").replace("\r", "").replace("\n", "").strip()
        if val == "__LIMPAR__":
            clean[k] = ""
        elif val:
            clean[k] = val
    if clean:
        # Grava fora do repositório para evitar exposição a agentes CLI e commits acidentais
        _write_env_file(external_env_path(), clean)
        # Se o usuário limpou uma chave que existia no .env legado da raiz, limpa lá também
        legacy_env = BASE_DIR / ".env"
        if legacy_env.exists():
            limpar_legado = {k: "" for k, v in clean.items() if v == ""}
            if limpar_legado:
                _write_env_file(legacy_env, limpar_legado)
        kit_updates = {k: v for k, v in clean.items() if k in KIT_ENV_KEYS}
        kit_dir = BASE_DIR / "skills" / "Video-Cinematografico" / "config"
        if kit_updates and kit_dir.exists():
            _write_env_file(kit_dir / ".env", kit_updates)
        carregar_env_seguro()
    return _load_env_masked()


def _thumbs_recentes(slug: str) -> list[str]:
    achados: list[tuple[float, str]] = []
    for raiz in (CANAIS_DIR / slug, CORREIO_DIR / slug):
        if not raiz.exists():
            continue
        for f in raiz.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                try:
                    achados.append((f.stat().st_mtime, str(f.relative_to(BASE_DIR)).replace("\\", "/")))
                except OSError:
                    pass
    achados.sort(key=lambda x: x[0], reverse=True)
    return [rel for _, rel in achados[:4]]


def _listar_correio() -> list[dict[str, Any]]:
    pacotes: list[dict[str, Any]] = []
    if not CORREIO_DIR.exists():
        return pacotes
    for casa_dir in sorted(CORREIO_DIR.iterdir()):
        if not casa_dir.is_dir():
            continue
        for vid_dir in sorted(casa_dir.iterdir()):
            if not vid_dir.is_dir() or vid_dir.name.startswith(".") or not is_within(vid_dir, [CORREIO_DIR]):
                continue
            pkg_md = vid_dir / "PACOTE.md"
            arquivos = [f.name for f in sorted(vid_dir.iterdir()) if f.is_file() and not f.name.startswith(".")]
            pacotes.append(
                {
                    "casa": casa_dir.name,
                    "video": vid_dir.name,
                    "caminho": str(vid_dir.relative_to(BASE_DIR)).replace("\\", "/"),
                    "arquivos": arquivos,
                    "pacote_md": pkg_md.read_text(encoding="utf-8", errors="replace") if pkg_md.is_file() and not pkg_md.is_symlink() else "",
                    "simulado": vid_dir.name.startswith("sim-"),
                    "pronto": entrega.pronto(vid_dir),
                    "postado": (vid_dir / ".postado").exists(),
                }
            )
    return pacotes


def _listar_relatorios() -> list[dict[str, str]]:
    if not RELATORIOS_DIR.exists():
        return []
    return [
        {"nome": p.name, "caminho": str(p.relative_to(BASE_DIR)).replace("\\", "/")}
        for p in sorted(RELATORIOS_DIR.glob("*.md"), reverse=True)[:40]
    ]


def _contar_registros_servidor() -> int:
    total = 0
    if MEMORIA_DIR.exists():
        for f in MEMORIA_DIR.rglob("*"):
            if f.is_file() and f.suffix.lower() in (".txt", ".md"):
                total += sum(1 for ln in f.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip())
    if (DADOS_DIR / "tarefas").exists():
        total += len(list((DADOS_DIR / "tarefas").glob("T-*.md")))
    if CEREBRO_DIR.exists():
        for cf in CEREBRO_DIR.glob("*.json"):
            data = read_json(cf, {"conversas": []})
            for conv in data.get("conversas", []):
                total += len(conv.get("mensagens", []))
    return total


def _cerebro_resumo() -> dict[str, int]:
    res: dict[str, int] = {}
    if not CEREBRO_DIR.exists():
        return res
    for cf in CEREBRO_DIR.glob("*.json"):
        data = read_json(cf, {"conversas": []})
        res[cf.stem] = len(data.get("conversas", []))
    return res


def montar_estado() -> dict[str, Any]:
    """Constrói o snapshot completo consumido pelo painel Vila dos Canais."""
    cfg = read_json(CONFIG_PATH, {})
    vila = read_json(VILA_PATH, {"casas": []})
    fila = read_json(FILA_PATH, {"tarefas": []})
    msgs = read_json(MENSAGENS_PATH, {"mensagens": []})
    consultorio = read_json(CONSULTORIO_PATH, {"agendamentos": []})
    catalogo = read_json(CATALOGO_PATH, {"funcionarios": {}, "ordem": []})
    en = energia.status_energia(cfg)

    tarefas = fila.get("tarefas", [])
    aprovacoes = [t for t in tarefas if t.get("estado") in ("aguardando_aprovacao", "parcial")]
    casas_ativas = [c for c in vila.get("casas", []) if not c.get("arquivado")]
    pacotes_correio = _cached("correio", 4.0, _listar_correio)

    trabalhando_total = sum(1 for t in tarefas if t.get("estado") == "fazendo")

    for idx, casa in enumerate(casas_ativas):
        slug = casa["slug"]
        casa.setdefault("numero", idx + 1)
        casa.setdefault("cor", HOUSE_COLORS[idx % len(HOUSE_COLORS)])
        casa.setdefault("entregas", 0)
        casa.setdefault("temas_pendentes", [])
        casa.setdefault("referencias", [])
        casa.setdefault("prompt_pauteiro", "")
        casa.setdefault("tts_motor", cfg.get("audio", {}).get("motor", "edge-tts"))
        casa.setdefault("tts_voz", cfg.get("audio", {}).get("vozes", {}).get(slug, "pt-BR-AntonioNeural"))
        casa.setdefault(
            "auditor_regras",
            {"duracao_min": 8, "duracao_max": 15, "checar_gancho": True, "checar_referencias": True, "checar_narracao": True, "checar_repeticao": True, "notas_extras": ""},
        )

        t_casa = [t for t in tarefas if t.get("casa") == slug]
        ativa = next((t for t in reversed(t_casa) if t.get("estado") == "fazendo"), None)
        pend = next((t for t in reversed(t_casa) if t.get("estado") == "aguardando_aprovacao"), None)
        na_fila = [t for t in t_casa if t.get("estado") in ("fila", "esperando_energia")]
        ultima = t_casa[-1] if t_casa else None
        if casa.get("pausado"):
            estado_visual = "pausado"
        elif ativa:
            estado_visual = "fazendo"
        elif pend:
            estado_visual = "aguardando_aprovacao"
        elif ultima and ultima.get("estado") == "falhou" and not na_fila:
            estado_visual = "falhou"
        elif ultima and ultima.get("estado") == "parcial" and not na_fila:
            estado_visual = "parcial"
        elif na_fila:
            estado_visual = na_fila[0]["estado"]
        else:
            estado_visual = "ocioso"
        casa["estado_visual"] = estado_visual
        casa["tarefa_atual"] = ativa or pend or (na_fila[0] if na_fila else None)
        casa["total_fila"] = len(na_fila)

        # Contadores da esteira de vídeos (5 colunas) e pendências por papel
        ativos_e_pend = [t for t in t_casa if t.get("estado") in ("fila", "fazendo", "aguardando_aprovacao", "esperando_energia")]
        casa["esteira"] = {
            "roteiro": sum(1 for t in ativos_e_pend if t["papel"] in ("pauteiro", "roteirista")),
            "voz_thumb": sum(1 for t in ativos_e_pend if t["papel"] in ("narrador", "designer")),
            "edicao": sum(1 for t in ativos_e_pend if t["papel"] == "editor"),
            "auditoria": sum(1 for t in ativos_e_pend if t["papel"] == "auditor"),
            "prontos": sum(1 for p in pacotes_correio if p["casa"] == slug and p["pronto"] and not p["postado"]),
        }
        pendentes_papel: dict[str, int] = {}
        estado_papel: dict[str, str] = {}
        for p in ("designer", "pauteiro", "roteirista", "narrador", "editor", "auditor"):
            tp = [t for t in t_casa if t["papel"] == p]
            pendentes_papel[p] = sum(1 for t in tp if t["estado"] == "aguardando_aprovacao")
            if any(t["estado"] == "fazendo" for t in tp):
                estado_papel[p] = "fazendo"
            elif pendentes_papel[p] > 0:
                estado_papel[p] = "aguardando_aprovacao"
            elif any(t["estado"] in ("fila", "esperando_energia") for t in tp):
                estado_papel[p] = "fila"
            elif tp and tp[-1].get("estado") == "falhou":
                estado_papel[p] = "falhou"
            elif tp and tp[-1].get("estado") == "parcial":
                estado_papel[p] = "parcial"
            else:
                estado_papel[p] = "dormindo" if casa.get("pausado") else "ocioso"
        casa["pendentes_por_papel"] = pendentes_papel
        casa["estado_por_papel"] = estado_papel
        casa["thumbs_recentes"] = _cached(f"thumbs:{slug}", 6.0, lambda s=slug: _thumbs_recentes(s))
        out_path = DADOS_DIR / "analise" / slug / "outliers_referencias.json"
        if out_path.exists():
            od = read_json(out_path, {})
            casa["outliers_resumo"] = {
                "atualizado": od.get("atualizado", ""),
                "total_videos": od.get("total_videos", 0),
                "top": od.get("top_outliers", [])[:8],
            }
        else:
            casa["outliers_resumo"] = {"atualizado": "", "total_videos": 0, "top": []}

    padrao_motor = cfg.get("motores", {}).get("padrao", "opencode")
    pct_semana_padrao = float(en["motores"].get(padrao_motor, {}).get("pct_semana", 0.0))
    energia_restante = max(0, round(100.0 - pct_semana_padrao))

    agendamentos = consultorio.get("agendamentos", [])
    ag_pendentes = [a for a in agendamentos if a.get("estado") == "pendente"]

    return {
        "agora": now_iso(),
        "csrf_token": CSRF_TOKEN,
        "config": cfg,
        "operario_ligado": MANAGER.ativo,
        "ambiente": _cached("ambiente", 30.0, operario.detectar_ferramentas),
        "chaves": _cached("chaves_status", 10.0, _load_env_status),
        "env_no_repo": env_no_repositorio(),
        "catalogo": catalogo,
        "kpis": {
            "total_casas": len(casas_ativas),
            "total_funcionarios": 10 + len(casas_ativas) * 6,
            "trabalhando": trabalhando_total,
            "esperando_ok": len(aprovacoes),
            "energia_pct": energia_restante,
        },
        "casas": casas_ativas,
        "fila": tarefas[-140:],
        "aprovacoes": aprovacoes,
        "energia": en,
        "servidor": {"total_registros": _cached("registros_srv", 6.0, _contar_registros_servidor)},
        "consultorio": {"agendamentos": agendamentos[-30:], "ocupados": len(ag_pendentes), "capacidade": 10},
        "cerebro_resumo": _cached("cerebro_resumo", 5.0, _cerebro_resumo),
        "mensagens": msgs.get("mensagens", [])[-60:],
        "correio": pacotes_correio,
        "relatorios": _cached("relatorios", 6.0, _listar_relatorios),
    }


def _criar_casa(body: dict[str, Any]) -> dict[str, Any]:
    nome = (body.get("nome") or "").strip()
    if not nome:
        raise ValueError("Informe o nome do canal.")
    slug = safe_slug(body.get("slug") or nome)
    vila = read_json(VILA_PATH, {"casas": []})
    ativas = [c for c in vila.get("casas", []) if not c.get("arquivado")]
    if any(c.get("slug") == slug for c in ativas):
        slug = f"{slug}-{int(time.time()) % 1000}"

    numero = max([int(c.get("numero", 0)) for c in ativas] + [0]) + 1
    pasta_rel = f"canais/{slug}"
    canal_dir = BASE_DIR / pasta_rel
    for sub in ("01-Roteiro", "02-Audio", "03-Postar", "04-Material"):
        (canal_dir / sub).mkdir(parents=True, exist_ok=True)

    mem_dir = MEMORIA_DIR / slug
    mem_dir.mkdir(parents=True, exist_ok=True)
    nicho = (body.get("nicho") or "Curiosidades").strip()
    idioma = (body.get("idioma") or "pt-BR").strip()
    pais = (body.get("pais") or "BR").strip()
    formato = (body.get("formato") or "Vídeo longo (8–12 min)").strip()
    freq = int(body.get("videos_semana") or 3)
    publico = (body.get("publico") or "Público geral interessado no nicho.").strip()
    estilo = (body.get("estilo_visual") or "Documentário cinematográfico").strip()
    tts_motor = (body.get("tts_motor") or "edge-tts").strip()
    tts_voz = (body.get("tts_voz") or "pt-BR-AntonioNeural").strip()
    cor = (body.get("cor") or HOUSE_COLORS[(numero - 1) % len(HOUSE_COLORS)]).strip()
    refs = [r.strip() for r in str(body.get("referencias") or "").splitlines() if r.strip()]
    prompt_pauteiro = (body.get("prompt_pauteiro") or f"Pesquisar os melhores temas virais dos canais de referência em {nicho}.").strip()

    (mem_dir / "CANAL.txt").write_text(
        f"nome: {nome}\nslug: {slug}\nlink: {body.get('link','')}\nnicho: {nicho}\nidioma: {idioma}\npais: {pais}\nformato: {formato}\nfrequencia: {freq} videos/semana\npasta: {pasta_rel}\n",
        encoding="utf-8",
    )
    (mem_dir / "PUBLICO.txt").write_text(publico + "\n", encoding="utf-8")
    (mem_dir / "ESTILO.txt").write_text(f"visual: {estilo}\ntts_motor: {tts_motor}\nvoz: {tts_voz}\n", encoding="utf-8")
    (mem_dir / "HISTORICO.txt").write_text(f"{today_str()} | Pedreiro | Casa {numero} ({nome}) construída.\n", encoding="utf-8")
    (mem_dir / "LICOES.txt").write_text("- Manter abertura distinta em cada vídeo.\n", encoding="utf-8")
    (mem_dir / "PERFIL_CANAL.md").write_text(f"# {nome}\n\nNicho: {nicho} · Idioma: {idioma}\n", encoding="utf-8")
    (mem_dir / "PLANO_30_DIAS.md").write_text(f"# Plano 30 dias — {nome}\n\nMeta: {freq} vídeos/semana.\n", encoding="utf-8")

    nova = {
        "numero": numero,
        "slug": slug,
        "nome": nome,
        "link": body.get("link", ""),
        "nicho": nicho,
        "idioma": idioma,
        "pais": pais,
        "publico": publico,
        "formato": formato,
        "estilo_visual": estilo,
        "cor": cor,
        "nota": "B",
        "entregas": 0,
        "pausado": False,
        "automatico": bool(body.get("automatico", False)),
        "arquivado": False,
        "pasta": pasta_rel,
        "videos_semana": freq,
        "etapa_atual": "pedreiro",
        "ultimo_video": "000",
        "prompt_pauteiro": prompt_pauteiro,
        "referencias": refs,
        "tts_motor": tts_motor,
        "tts_voz": tts_voz,
        "auditor_regras": {
            "duracao_min": 8,
            "duracao_max": 15,
            "checar_gancho": True,
            "checar_referencias": True,
            "checar_narracao": True,
            "checar_repeticao": True,
            "notas_extras": "",
        },
        "temas_pendentes": [],
    }

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        data.setdefault("casas", []).append(nova)
        return data

    update_json(VILA_PATH, {"casas": []}, _mutate)
    append_mensagem(f"Pedreiro construiu CASA {numero} ({nome} · {nicho}).", tipo="sistema", casa=slug, papel="pedreiro")
    if body.get("iniciar_pauta", True):
        operario.enfileirar_tarefa(slug, "pauteiro", f"Pesquisar 5 temas iniciais para {nome} ({nicho}).")
    return nova


class ConflitoVila(Exception):
    """Violação de estado (ex.: aprovar duas vezes a mesma tarefa) → HTTP 409."""


def _aprovar_tarefa(body: dict[str, Any]) -> dict[str, Any]:
    tid = (body.get("tarefa") or "").strip()
    decisao = (body.get("decisao") or "aprovar").strip().lower()
    comentario = (body.get("comentario") or "").strip()
    if not tid:
        raise ValueError("ID da tarefa é obrigatório.")
    if decisao not in ("aprovar", "ajuste"):
        raise ValueError("Decisão inválida: use 'aprovar' ou 'ajuste'.")

    alvo: dict[str, Any] = {}

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        for t in data.get("tarefas", []):
            if t.get("id") == tid:
                if t.get("estado") not in ("aguardando_aprovacao", "parcial"):
                    raise ConflitoVila(f"Tarefa {tid} já foi processada (estado atual: {t.get('estado')}).")
                if t.get("papel") == "pauteiro" and (decisao == "aprovar" or t["estado"] != "parcial"):
                    raise ConflitoVila("Escolha os temas no Pauteiro ou peça uma nova pesquisa.")
                if decisao == "aprovar" and t.get("papel") == "auditor" and t["estado"] == "parcial":
                    raise ConflitoVila("Solicite um ajuste para concluir a auditoria antes da entrega.")
                alvo.update(t)
                t["estado"] = "feito"
                t["fim"] = now_iso()
                if decisao == "aprovar":
                    if t.get("papel") == "designer" and not t.get("finalizar_capa"):
                        t["aguarda_arte"] = True
                    if comentario:
                        t["comentario_dono"] = comentario
                else:
                    t["ajuste_solicitado"] = comentario or "Ajustar conforme revisão do dono."
                return data
        raise ValueError("Tarefa não encontrada.")

    update_json(FILA_PATH, {"tarefas": []}, _mutate)

    casa = alvo.get("casa", "")
    papel = alvo.get("papel", "")
    prox = (alvo.get("proximo") or "nenhum").strip().lower()
    vp = alvo.get("video_pasta")
    tent = int(alvo.get("tentativa_auditoria", 0))
    # Tarefas antigas de roteirista podem não ter pasta; reserva uma única para narrador+designer.
    if papel == "roteirista" and casa and not vp:
        casa_obj = operario._buscar_casa(casa)
        if casa_obj:
            vp = str(operario._proximo_video_pasta(casa_obj).relative_to(BASE_DIR))

    if casa and comentario and decisao == "ajuste":
        lic_path = MEMORIA_DIR / casa / "LICOES.txt"
        lic_path.parent.mkdir(parents=True, exist_ok=True)
        with lic_path.open("a", encoding="utf-8") as fh:
            fh.write(f"- [{today_str()} · {papel}] {comentario}\n")

    if decisao == "aprovar":
        append_mensagem(f"Aprovado ({tid} · {papel}).", tipo="aprovado", casa=casa, papel=papel)
        if papel == "designer" and casa and not alvo.get("finalizar_capa"):
            nova = operario.enfileirar_tarefa(
                casa, papel, f"Texto aprovado. Finalize as capas agora, sem repetir a proposta. {comentario or alvo.get('resumo', '')}",
                pai=tid, video_pasta=vp, tentativa_auditoria=tent, finalizar_capa=True,
                retomar_auditoria=alvo.get("retomar_auditoria", False),
            )
            return {"ok": True, "decisao": "aprovar", "proxima_tarefa": nova["id"]}
        if papel == "roteirista" and casa:
            t1 = operario.enfileirar_tarefa(casa, "narrador", f"Narrar roteiro aprovado ({tid}).", pai=tid, video_pasta=vp, tentativa_auditoria=tent)
            t2 = operario.enfileirar_tarefa(casa, "designer", f"Criar thumbnail do roteiro ({tid}).", pai=tid, video_pasta=vp, tentativa_auditoria=tent)
            return {"ok": True, "decisao": "aprovar", "proxima_tarefa": t1["id"], "paralela": t2["id"]}
        catalogo = read_json(CATALOGO_PATH, {"funcionarios": {}})
        if prox in catalogo.get("funcionarios", {}) and prox != papel:
            extra = f" Comentário: {comentario}" if comentario else ""
            nova = operario.enfileirar_tarefa(
                casa=casa,
                papel=prox,
                instrucao=f"Seguir após aprovação de {papel} ({tid}).{extra}",
                pai=tid,
                video_pasta=vp,
                tentativa_auditoria=tent,
            )
            return {"ok": True, "decisao": "aprovar", "proxima_tarefa": nova["id"]}
        return {"ok": True, "decisao": "aprovar", "proxima_tarefa": None}

    nova = operario.enfileirar_tarefa(
        casa=casa,
        papel=papel,
        instrucao=f"Refazer {papel} ({tid}) com ajuste: {comentario or 'melhorar qualidade e gancho.'}",
        retomar_auditoria=alvo.get("retomar_auditoria", False),
        pai=tid,
        video_pasta=vp,
        tentativa_auditoria=tent,
    )
    append_mensagem(f"Ajuste pedido para {papel} ({tid}).", tipo="ajuste", casa=casa, papel=papel)
    return {"ok": True, "decisao": "ajuste", "proxima_tarefa": nova["id"]}


def _aprovar_temas_pauteiro(body: dict[str, Any]) -> dict[str, Any]:
    slug = safe_slug(body.get("casa") or "")
    selecionados = body.get("selecionados") or []
    reprocurar = bool(body.get("reprocurar", False))
    if not reprocurar and (not isinstance(selecionados, list) or not selecionados or not all(isinstance(i, str) for i in selecionados)):
        raise ValueError("Marque ao menos uma pauta para aprovar.")

    casa_temas: list[dict[str, Any]] = []

    def _mut_vila(data: dict[str, Any]) -> dict[str, Any]:
        for c in data.get("casas", []):
            if c.get("slug") == slug:
                casa_temas.extend(c.get("temas_pendentes") or [])
                if not casa_temas or (not reprocurar and not set(selecionados).issubset({tm["id"] for tm in casa_temas})):
                    raise ConflitoVila("Pautas já processadas ou desatualizadas. Atualize o painel.")
                c["temas_pendentes"] = []
                return data
        raise ValueError("Casa não encontrada.")

    update_json(VILA_PATH, {"casas": []}, _mut_vila)

    # Fecha tarefas aguardando_aprovacao do pauteiro nesta casa
    pauta_vp = ""
    pauta = {}

    def _close_pauteiro(data: dict[str, Any]) -> dict[str, Any]:
        nonlocal pauta_vp
        for t in data.get("tarefas", []):
            if t.get("casa") == slug and t.get("papel") == "pauteiro" and t.get("estado") in ("aguardando_aprovacao", "parcial"):
                if t.get("video_pasta"):
                    pauta_vp = t["video_pasta"]
                pauta.update(t)
                t["estado"] = "feito"
                t["fim"] = now_iso()
                break
        return data

    update_json(FILA_PATH, {"tarefas": []}, _close_pauteiro)

    if reprocurar:
        t = operario.enfileirar_tarefa(slug, "pauteiro", "Nenhuma pauta anterior serviu; pesquisar novos temas nas referências.")
        append_mensagem(f"Pauteiro vai reprocurar temas para {slug}.", tipo="ajuste", casa=slug, papel="pauteiro")
        return {"ok": True, "reprocurar": True, "tarefa": t["id"]}

    escolhidos = [tm for tm in casa_temas if tm.get("id") in selecionados]
    criadas = []
    for i, tm in enumerate(escolhidos):
        # O primeiro tema continua na pasta reservada pelo pauteiro; os demais ganham pastas novas.
        vp = pauta_vp if i == 0 and pauta_vp else None
        t = operario.enfileirar_tarefa(
            casa=slug,
            papel="roteirista",
            instrucao=f"Escrever roteiro completo para o tema aprovado: '{tm['titulo']}' (Gancho: {tm.get('gancho','')}).",
            video_pasta=vp,
            pai=pauta.get("id"),
            tentativa_auditoria=pauta.get("tentativa_auditoria", 0),
        )
        criadas.append(t["id"])
    append_mensagem(f"{len(criadas)} tema(s) aprovado(s) no Pauteiro de {slug} → Roteirista.", tipo="aprovado", casa=slug, papel="pauteiro")
    return {"ok": True, "criadas": criadas}


def _cerebro_responder(slug: str, cid: str | None, msg: str) -> dict[str, Any]:
    CEREBRO_DIR.mkdir(parents=True, exist_ok=True)
    path = CEREBRO_DIR / f"{slug}.json"
    cfg = read_json(CONFIG_PATH, {})
    modo = cfg.get("motores", {}).get("modo_execucao", "simulacao")
    mem_dir = MEMORIA_DIR / slug
    canal_txt = (mem_dir / "CANAL.txt").read_text(encoding="utf-8", errors="ignore") if (mem_dir / "CANAL.txt").exists() else ""
    lic_txt = (mem_dir / "LICOES.txt").read_text(encoding="utf-8", errors="ignore") if (mem_dir / "LICOES.txt").exists() else ""

    # Carrega o histórico anterior da conversa selecionada para dar continuidade real ao chat
    conv_id = (cid or "").strip() or f"C-{int(time.time())}"
    hist_data = read_json(path, {"conversas": []})
    conv_existente = next((c for c in hist_data.get("conversas", []) if c.get("id") == conv_id), None)
    historico_linhas: list[str] = []
    if conv_existente:
        for m in (conv_existente.get("mensagens") or [])[-10:]:
            autor = "Usuário" if m.get("autor") == "voce" else "Grande Cérebro"
            historico_linhas.append(f"{autor}: {str(m.get('texto') or '')[:600]}")
    historico_txt = "\n".join(historico_linhas) if historico_linhas else "(início da conversa)"

    if modo == "real":
        motor_pref = cfg.get("motores", {}).get("padrao", "opencode")
        motor = energia.escolher_motor_disponivel(motor_pref, cfg)
        pode, motivo = energia.pode_executar(motor, 0.25, cfg)
        if not pode:
            raise ConflitoVila(f"Grande Cérebro pausado por energia: {motivo}")

        casa_obj = operario._buscar_casa(slug) or {"slug": slug}
        policy = operario._policy_for_role("estrategista", casa_obj, cfg=cfg)
        prompt = (
            f"Você é o Grande Cérebro estratégico do canal `{slug}`.\n"
            f"Você está em modo somente-leitura focado apenas na memória deste canal.\n"
            f"Memória isolada deste canal:\n{canal_txt}\n{lic_txt}\n\n"
            f"Histórico recente desta conversa:\n{historico_txt}\n\n"
            f"Novo pedido do usuário: {msg}\n"
            "Responda de forma prática com ideias de títulos, ganchos, análise de retenção/CTR e próximos passos."
        )
        pfile = DADOS_DIR / "tarefas" / f"cerebro_{slug}_{int(time.time())}.md"
        pfile.parent.mkdir(parents=True, exist_ok=True)
        pfile.write_text(prompt, encoding="utf-8")
        custo = 0.0
        if motor == "codex":
            _, reply, custo = operario.executar_codex(
                prompt,
                policy["cwd"],
                pfile.with_suffix(".out.txt"),
                sandbox="read-only",
                papel="estrategista",
                extra_dirs=[],
            )
        elif motor == "claude":
            _, reply, custo = operario.executar_claude(
                pfile,
                policy["cwd"],
                papel="estrategista",
                allowed_tools=policy["claude_allowed_tools"],
                disallowed_tools=policy["claude_disallowed_tools"],
            )
        else:
            _, reply, custo = operario.executar_opencode(
                pfile,
                policy["cwd"],
                papel="estrategista",
                opencode_config=policy["opencode_config_json"],
            )
        energia.registrar_uso(motor, slug, "estrategista", f"cerebro-{conv_id}", custo or 0.15, cfg)
        reply = reply.strip() or "Análise concluída pelo Grande Cérebro."
    else:
        ctx_note = f" (continuando conversa com {len(historico_linhas)} msg(s) anteriores)" if historico_linhas else ""
        reply = (
            f"**Análise do Grande Cérebro (memória isolada de `{slug}`{ctx_note}):**\n"
            f"Com base no perfil do canal e nas lições registradas:\n"
            f"1. **Diagnóstico:** Reforce os primeiros 20s com pergunta aberta + promessa clara sem entregar o final.\n"
            f"2. **3 Sugestões de Pauta:**\n"
            f"   - *O Arquivo Secreto que Mudou a Versão Oficial*\n"
            f"   - *Por que Ninguém Conseguiu Explicar Esse Caso em 50 Anos*\n"
            f"   - *3 Erros Escondidos que Custaram uma Fortuna*\n"
            f"3. **Próxima ação:** Clique em **Enviar tudo ao Pauteiro** ou **Pedir shorts ao Shorteiro** no topo para transformar esta conversa em produção."
        )

    out_conv: dict[str, Any] = {}

    def _mut(data: dict[str, Any]) -> dict[str, Any]:
        convs = data.setdefault("conversas", [])
        conv = next((c for c in convs if c["id"] == conv_id), None)
        if not conv:
            conv = {"id": conv_id, "titulo": msg[:48], "criada": now_iso(), "mensagens": []}
            convs.append(conv)
        conv["mensagens"].append({"ts": now_iso(), "autor": "voce", "texto": msg})
        conv["mensagens"].append({"ts": now_iso(), "autor": "cerebro", "texto": reply})
        out_conv.update(conv)
        return data

    update_json(path, {"conversas": []}, _mut)
    return out_conv


class VilaHandler(BaseHTTPRequestHandler):
    """Handler HTTP local da Vila dos Canais."""

    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _send_json(self, payload: Any, status: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_bytes(self, data: bytes, ctype: str, status: int = 200, extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(min(length, 2_000_000))
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON inválido: {exc.msg}") from exc
        if not isinstance(parsed, dict):
            raise ValueError("Corpo JSON deve ser um objeto ({...}).")
        return parsed

    def _origem_local_permitida(self, require_csrf: bool = False) -> bool:
        """Bloqueia DNS rebinding e CSRF: aceita apenas Host/Origin loopback + token CSRF em POST."""
        host = (self.headers.get("Host") or "").strip().lower()
        if host:
            hostname = host.split(":")[0].strip("[]")
            if hostname not in ("127.0.0.1", "localhost", "::1"):
                return False
        sfs = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if sfs and sfs not in ("same-origin", "same-site", "none"):
            return False
        origem = (self.headers.get("Origin") or "").strip()
        if origem:
            if origem.lower() == "null":
                return False
            try:
                parsed = urllib.parse.urlparse(origem)
            except ValueError:
                return False
            if parsed.scheme not in ("http", "https") or parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
                return False
        if require_csrf:
            tok = (self.headers.get("X-Vila-CSRF") or "").strip()
            if not tok or not secrets.compare_digest(tok, CSRF_TOKEN):
                return False
        return True

    def _negar_origem(self, msg: str = "Origem ou token CSRF não permitido. Use 127.0.0.1 ou localhost.") -> None:
        """Responde 403, descarta o corpo pendente e fecha a conexão (evita poluir o keep-alive)."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > 0:
                self.rfile.read(min(length, 2_000_000))
        except (ValueError, OSError):
            pass
        self.close_connection = True
        return self._send_json({"erro": msg}, 403)

    def do_HEAD(self) -> None:  # noqa: N802
        if not self._origem_local_permitida():
            return self._negar_origem()
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        if parsed.path == "/arquivo":
            return self._serve_channel_file(qs.get("c", [""])[0], head_only=True)
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if not self._origem_local_permitida():
            return self._negar_origem()
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        try:
            if path in ("/", "/index.html"):
                return self._serve_app_file("index.html", "text/html; charset=utf-8")
            if path == "/app.css":
                return self._serve_app_file("app.css", "text/css; charset=utf-8")
            if path == "/app.js":
                return self._serve_app_file("app.js", "application/javascript; charset=utf-8")
            if path == "/api/estado":
                return self._send_json(montar_estado())
            if path == "/api/job":
                jid = re.sub(r"[^a-zA-Z0-9_-]", "", qs.get("id", [""])[0])
                job = _get_job(jid)
                if not job:
                    return self._send_json({"erro": "Job não encontrado"}, 404)
                return self._send_json(job)
            if path == "/api/chaves":
                return self._send_json(
                    {
                        "chaves": _load_env_masked(),
                        "caminho_env": str(external_env_path()),
                        "env_no_repo": env_no_repositorio(),
                    }
                )
            if path == "/api/tarefa/progresso":
                tid = re.sub(r"[^a-zA-Z0-9_-]", "", qs.get("id", [""])[0])
                fila = read_json(FILA_PATH, {"tarefas": []})
                t_obj = next((t for t in fila.get("tarefas", []) if t.get("id") == tid), None)
                live_p = (DADOS_DIR / "tarefas" / f"{tid}.live.log").resolve()
                md_p = (DADOS_DIR / "tarefas" / f"{tid}.md").resolve()
                log_txt = ""
                if is_within(live_p, [DADOS_DIR / "tarefas"]) and live_p.exists():
                    log_txt = live_p.read_text(encoding="utf-8", errors="replace")[-5000:]
                elif is_within(md_p, [DADOS_DIR / "tarefas"]) and md_p.exists():
                    log_txt = md_p.read_text(encoding="utf-8", errors="replace")[-5000:]
                return self._send_json(
                    {
                        "id": tid,
                        "estado": (t_obj or {}).get("estado", "desconhecido"),
                        "motor_usado": (t_obj or {}).get("motor_usado", (t_obj or {}).get("motor", "")),
                        "resumo": (t_obj or {}).get("resumo", ""),
                        "log": log_txt,
                    }
                )
            if path == "/api/casa/memoria":
                slug = safe_slug(qs.get("casa", [""])[0])
                mem_dir = MEMORIA_DIR / slug
                arquivos = {}
                if mem_dir.exists():
                    for f in sorted(mem_dir.iterdir()):
                        if f.is_file() and f.suffix.lower() in (".txt", ".md"):
                            arquivos[f.name] = f.read_text(encoding="utf-8", errors="replace")
                return self._send_json({"casa": slug, "arquivos": arquivos})
            if path == "/api/casa/midia":
                slug = safe_slug(qs.get("casa", [""])[0])
                canal_dir = CANAIS_DIR / slug
                videos, capas, docs = [], [], []
                if canal_dir.exists():
                    for f in sorted(canal_dir.rglob("*")):
                        if not f.is_file():
                            continue
                        rel = str(f.relative_to(BASE_DIR)).replace("\\", "/")
                        ext = f.suffix.lower()
                        if ext in (".mp4", ".webm", ".mov"):
                            videos.append({"nome": f.name, "caminho": rel})
                        elif ext in (".png", ".jpg", ".jpeg", ".webp"):
                            capas.append({"nome": f.name, "caminho": rel})
                        elif ext in (".md", ".txt", ".srt", ".json"):
                            docs.append({"nome": f.name, "caminho": rel})
                return self._send_json({"casa": slug, "videos": videos, "capas": capas, "docs": docs})
            if path == "/api/cerebro/historico":
                slug = safe_slug(qs.get("casa", [""])[0])
                data = read_json(CEREBRO_DIR / f"{slug}.json", {"conversas": []})
                return self._send_json({"casa": slug, "conversas": data.get("conversas", [])})
            if path == "/api/memoria/exportar":
                chunks = [f"# Exportação de Memória da Vila ({now_iso()})\n"]
                if MEMORIA_DIR.exists():
                    for casa_dir in sorted(MEMORIA_DIR.iterdir()):
                        if not casa_dir.is_dir():
                            continue
                        chunks.append(f"\n## Casa: {casa_dir.name}\n")
                        for f in sorted(casa_dir.iterdir()):
                            if f.is_file():
                                chunks.append(f"### {f.name}\n{f.read_text(encoding='utf-8', errors='replace')}\n")
                payload = "\n".join(chunks).encode("utf-8")
                return self._send_bytes(
                    payload,
                    "text/plain; charset=utf-8",
                    extra={"Content-Disposition": f'attachment; filename="vila_memoria_{today_str()}.txt"'},
                )
            if path == "/api/relatorio":
                nome = qs.get("nome", [""])[0]
                alvo = (RELATORIOS_DIR / Path(nome).name).resolve()
                if not is_within(alvo, [RELATORIOS_DIR]) or not alvo.exists():
                    return self._send_json({"erro": "Relatório não encontrado"}, 404)
                return self._send_json({"nome": alvo.name, "conteudo": alvo.read_text(encoding="utf-8", errors="replace")})
            if path == "/api/tarefa/log":
                tid = re.sub(r"[^a-zA-Z0-9_-]", "", qs.get("id", [""])[0])
                alvo = (DADOS_DIR / "tarefas" / f"{tid}.md").resolve()
                if not is_within(alvo, [DADOS_DIR / "tarefas"]) or not alvo.exists():
                    return self._send_json({"erro": "Log não encontrado"}, 404)
                return self._send_json({"id": tid, "conteudo": alvo.read_text(encoding="utf-8", errors="replace")})
            if path == "/arquivo":
                return self._serve_channel_file(qs.get("c", [""])[0])
            return self._send_json({"erro": "Rota não encontrada"}, 404)
        except Exception as exc:
            return self._send_json({"erro": str(exc)}, 500)

    def _validar_papel(self, papel: str) -> str:
        p = (papel or "").strip()
        cat = read_json(CATALOGO_PATH, {"funcionarios": {}})
        if not p or p not in cat.get("funcionarios", {}):
            raise ValueError(f"Papel inválido: '{p}'.")
        return p

    def _validar_casa_se_informada(self, slug_raw: str) -> str:
        s = (slug_raw or "").strip()
        if not s:
            return ""
        slug = safe_slug(s)
        vila = read_json(VILA_PATH, {"casas": []})
        if not any(c.get("slug") == slug and not c.get("arquivado") for c in vila.get("casas", [])):
            raise ValueError(f"Casa '{slug}' não encontrada.")
        return slug

    def do_POST(self) -> None:  # noqa: N802
        if not self._origem_local_permitida(require_csrf=True):
            return self._negar_origem()
        path = urllib.parse.urlparse(self.path).path
        try:
            body = self._read_json_body()
            _invalidate_state_cache()
            if path == "/api/tarefa/cancelar":
                tid = re.sub(r"[^a-zA-Z0-9_-]", "", str(body.get("id") or ""))
                if not tid:
                    return self._send_json({"erro": "ID da tarefa obrigatório"}, 400)
                return self._send_json(operario.cancelar_tarefa(tid))

            if path == "/api/chaves":
                chaves_payload = body.get("chaves") if isinstance(body.get("chaves"), dict) else body
                masked = _save_env_keys(chaves_payload)
                append_mensagem("Chaves de API (.env externo) atualizadas com segurança.", tipo="sistema")
                return self._send_json({"ok": True, "chaves": masked, "caminho_env": str(external_env_path())})

            if path == "/api/motores/testar":
                def _run_test() -> dict[str, Any]:
                    return {"ok": True, "resultados": {m: pipeline_hibrido.testar_conexao_cli(m) for m in ("opencode", "codex", "claude", "ffmpeg", "yt-dlp")}}

                if body.get("sync"):
                    return self._send_json(_run_test())
                return self._send_json(_start_bg_job("motores_testar", _run_test), 202)

            if path == "/api/pauteiro/coletar_outliers":
                slug = safe_slug(body.get("casa") or "")
                urls = body.get("referencias")
                if isinstance(urls, str):
                    urls = [r.strip() for r in urls.splitlines() if r.strip()]
                if not urls:
                    vila = read_json(VILA_PATH, {"casas": []})
                    casa_obj = next((c for c in vila.get("casas", []) if c.get("slug") == slug), None)
                    urls = (casa_obj or {}).get("referencias") or []
                if not urls:
                    return self._send_json({"erro": "Cadastre ao menos 1 link de canal de referência no Pauteiro."}, 400)
                limite = int(body.get("limite") or 12)

                def _run_outliers() -> dict[str, Any]:
                    res = pesquisador.coletar_outliers_canais(urls, slug, limite_por_canal=limite)
                    if res.get("ok"):
                        append_mensagem(
                            f"yt-dlp coletou {res['total_videos']} vídeo(s) de {res['canais_lidos']} referência(s) para {slug}.",
                            tipo="feito",
                            casa=slug,
                            papel="pauteiro",
                        )
                    return res

                if body.get("sync"):
                    res = _run_outliers()
                    return self._send_json(res, 200 if res.get("ok") else 400)
                return self._send_json(_start_bg_job("coletar_outliers", _run_outliers), 202)

            if path == "/api/narrador/amostra":
                slug = safe_slug(body.get("casa") or "navio-teste")
                provedor = str(body.get("tts_motor") or "edge-tts")
                voz = str(body.get("tts_voz") or "pt-BR-AntonioNeural")
                texto = str(body.get("texto") or "")
                res = pipeline_hibrido.gerar_amostra_voz(slug, provedor=provedor, voz=voz, texto=texto)
                return self._send_json(res, 200 if res.get("ok") else 400)

            if path == "/api/tarefa":
                casa = self._validar_casa_se_informada(str(body.get("casa") or ""))
                papel = self._validar_papel(str(body.get("papel") or ""))
                instrucao = (body.get("instrucao") or "").strip()
                t = operario.enfileirar_tarefa(casa, papel, instrucao, motor=body.get("motor"))
                return self._send_json({"ok": True, "tarefa": t})

            if path == "/api/lote":
                casa = self._validar_casa_se_informada(str(body.get("casa") or ""))
                papel = self._validar_papel(str(body.get("papel") or "pauteiro"))
                qtd = max(1, min(30, int(body.get("quantidade") or 1)))
                tema_base = (body.get("instrucao") or "Produzir próximo vídeo da pauta").strip()
                criadas = [operario.enfileirar_tarefa(casa, papel, f"[Lote {i}/{qtd}] {tema_base}")["id"] for i in range(1, qtd + 1)]
                return self._send_json({"ok": True, "criadas": criadas})

            if path == "/api/aprovar":
                return self._send_json(_aprovar_tarefa(body))

            if path == "/api/pauteiro/config":
                slug = safe_slug(body.get("casa") or "")
                refs = body.get("referencias")
                if isinstance(refs, str):
                    refs = [r.strip() for r in refs.splitlines() if r.strip()]
                prompt_p = str(body.get("prompt_pauteiro") or "")

                def _upd_p(data: dict[str, Any]) -> dict[str, Any]:
                    for c in data.get("casas", []):
                        if c.get("slug") == slug:
                            c["prompt_pauteiro"] = prompt_p
                            if refs is not None:
                                c["referencias"] = refs
                    return data

                update_json(VILA_PATH, {"casas": []}, _upd_p)
                tarefa_criada = None
                if body.get("pesquisar"):
                    tarefa_criada = operario.enfileirar_tarefa(slug, "pauteiro", f"Pesquisar 5 temas com base nas referências. {prompt_p}")
                return self._send_json({"ok": True, "tarefa": tarefa_criada})

            if path == "/api/pauteiro/aprovar_temas":
                return self._send_json(_aprovar_temas_pauteiro(body))

            if path == "/api/auditor/config":
                slug = safe_slug(body.get("casa") or "")
                regras = body.get("regras") or {}

                def _upd_a(data: dict[str, Any]) -> dict[str, Any]:
                    for c in data.get("casas", []):
                        if c.get("slug") == slug:
                            c["auditor_regras"] = regras
                    return data

                update_json(VILA_PATH, {"casas": []}, _upd_a)
                return self._send_json({"ok": True})

            if path == "/api/auditor/correcao":
                slug = self._validar_casa_se_informada(str(body.get("casa") or ""))
                destino = self._validar_papel(str(body.get("papel_destino") or "editor"))
                texto = (body.get("texto") or "").strip()
                if not texto:
                    return self._send_json({"erro": "Descreva a correção desejada."}, 400)
                if not slug or destino not in ("editor", "designer", "narrador", "roteirista", "pauteiro"):
                    raise ValueError("Indique uma casa e uma etapa de produção.")
                origem = {}
                tid = body.get("tarefa")
                if tid:
                    def _devolver(data):
                        for tarefa in data.get("tarefas", []):
                            if (tarefa["id"] == tid and tarefa.get("casa") == slug and tarefa["papel"] == "auditor"
                                    and tarefa["estado"] in ("aguardando_aprovacao", "parcial")):
                                origem.update(tarefa)
                                tarefa.update(estado="feito", fim=now_iso(), ajuste_solicitado=texto, proximo="nenhum")
                                return data
                        raise ConflitoVila("Auditoria encerrada ou pertencente a outro canal.")
                    update_json(FILA_PATH, {"tarefas": []}, _devolver)
                if body.get("salvar_regra", True) and slug:
                    lic = MEMORIA_DIR / slug / "LICOES.txt"
                    lic.parent.mkdir(parents=True, exist_ok=True)
                    with lic.open("a", encoding="utf-8") as fh:
                        fh.write(f"- [{today_str()} · Auditor -> {destino}] {texto}\n")
                t = operario.enfileirar_tarefa(
                    slug, destino, f"[Correção direta do Auditor] {texto}", pai=tid,
                    video_pasta=origem.get("video_pasta"), tentativa_auditoria=origem.get("tentativa_auditoria", 0),
                    retomar_auditoria=bool(origem) and destino == "designer",
                )
                append_mensagem(f"Auditor encaminhou correção direta para {destino} em {slug}.", tipo="ajuste", casa=slug, papel=destino)
                return self._send_json({"ok": True, "tarefa": t})

            if path == "/api/narrador/config":
                slug = safe_slug(body.get("casa") or "")
                tts_motor = (body.get("tts_motor") or "edge-tts").strip()
                tts_voz = (body.get("tts_voz") or "pt-BR-AntonioNeural").strip()

                def _upd_n(data: dict[str, Any]) -> dict[str, Any]:
                    for c in data.get("casas", []):
                        if c.get("slug") == slug:
                            c["tts_motor"] = tts_motor
                            c["tts_voz"] = tts_voz
                    return data

                update_json(VILA_PATH, {"casas": []}, _upd_n)
                return self._send_json({"ok": True})

            if path == "/api/shorteiro":
                slug = safe_slug(body.get("casa") or "")
                qtd = max(1, min(30, int(body.get("quantidade") or 1)))
                ref = (body.get("referencia") or "").strip()
                instr = f"Criar {qtd} Shorts 9:16" + (f" modelando referência: {ref}" if ref else " a partir dos vídeos do canal.")
                if body.get("agendar_consultorio"):
                    return self._handle_consultorio({"acao": "adicionar", "casa": slug, "papel": "shorteiro", "instrucao": instr})
                t = operario.enfileirar_tarefa(slug, "shorteiro", instr)
                return self._send_json({"ok": True, "tarefa": t})

            if path == "/api/organizador":
                slug = safe_slug(body.get("casa") or "")
                acoes = ", ".join(body.get("acoes") or ["agendar_privados", "otimizar_seo", "playlists"])
                extra = (body.get("instrucao") or "").strip()
                t = operario.enfileirar_tarefa(slug, "organizador", f"Ações solicitadas: {acoes}. {extra}".strip())
                return self._send_json({"ok": True, "tarefa": t})

            if path == "/api/consultorio":
                return self._handle_consultorio(body)

            if path == "/api/cerebro/mensagem":
                slug = safe_slug(body.get("casa") or "")
                msg = (body.get("mensagem") or "").strip()
                if not slug or not msg:
                    return self._send_json({"erro": "Escolha um canal e escreva sua mensagem."}, 400)
                cid = body.get("conversa_id")
                if body.get("sync"):
                    conv = _cerebro_responder(slug, cid, msg)
                    return self._send_json({"ok": True, "conversa": conv})
                return self._send_json(
                    _start_bg_job("cerebro_mensagem", lambda: {"ok": True, "conversa": _cerebro_responder(slug, cid, msg)}),
                    202,
                )

            if path == "/api/cerebro/acao":
                slug = safe_slug(body.get("casa") or "")
                acao = (body.get("acao") or "").strip()
                cid = (body.get("conversa_id") or "").strip()
                data = read_json(CEREBRO_DIR / f"{slug}.json", {"conversas": []})
                conv = next((c for c in data.get("conversas", []) if c["id"] == cid), None)
                resumo = "\n".join(m["texto"][:200] for m in (conv or {}).get("mensagens", [])[-4:]) or "Diretrizes do Grande Cérebro."
                if acao == "enviar_pauteiro":
                    t = operario.enfileirar_tarefa(slug, "pauteiro", f"Aplicar ideias do Grande Cérebro:\n{resumo}")
                    return self._send_json({"ok": True, "tarefa": t})
                if acao == "pedir_shorts":
                    t = operario.enfileirar_tarefa(slug, "shorteiro", f"Criar Shorts baseados no Grande Cérebro:\n{resumo}")
                    return self._send_json({"ok": True, "tarefa": t})
                if acao == "mandar_medico":
                    return self._handle_consultorio({"acao": "adicionar", "casa": slug, "papel": "pauteiro", "instrucao": f"Fila do Grande Cérebro: {resumo[:180]}"})
                if acao == "encerrar_guardar":
                    lic = MEMORIA_DIR / slug / "LICOES.txt"
                    lic.parent.mkdir(parents=True, exist_ok=True)
                    with lic.open("a", encoding="utf-8") as fh:
                        fh.write(f"- [{today_str()} · Grande Cérebro] Insights arquivados da conversa {cid}.\n")
                    return self._send_json({"ok": True})
                return self._send_json({"erro": "Ação desconhecida"}, 400)

            if path == "/api/analista/rodar":
                t = operario.enfileirar_tarefa("", "analista", "Avaliar entregas recentes e atualizar nota semanal S–E das casas.")
                return self._send_json({"ok": True, "tarefa": t})

            if path == "/api/recado":
                casa = (body.get("casa") or "").strip()
                texto = (body.get("texto") or "").strip()
                if not texto:
                    return self._send_json({"erro": "Escreva o recado."}, 400)
                t = operario.enfileirar_tarefa(casa, "auditor", f"Recado para distribuir: {texto}")
                return self._send_json({"ok": True, "tarefa": t})

            if path == "/api/operario":
                acao = (body.get("acao") or "ligar").lower()
                if acao == "ligar":
                    MANAGER.ligar()
                elif acao == "desligar":
                    MANAGER.desligar()
                elif acao == "rodar_uma":
                    def _run_ciclo() -> dict[str, Any]:
                        if MANAGER.ativo or not operario._acquire_queue_lock():
                            raise ConflitoVila("O operário já está no comando da fila.")
                        try:
                            res = MANAGER.rodar_ciclo()
                        finally:
                            operario._release_queue_lock()
                        return {"ok": True, "ligado": MANAGER.ativo, "resultados": res}

                    if body.get("sync"):
                        return self._send_json(_run_ciclo())
                    if not MANAGER.ativo and operario._queue_lock_held_by_other():
                        return self._send_json({"erro": "Outro operário já está no comando da fila."}, 409)
                    return self._send_json(_start_bg_job("operario_ciclo", _run_ciclo), 202)
                return self._send_json({"ok": True, "ligado": MANAGER.ativo})

            if path == "/api/energia/calibrar":
                motor = (body.get("motor") or "opencode").strip()
                pct = float(body.get("pct") or 0.0)
                en = energia.calibrar(motor, pct)
                append_mensagem(f"Energia de {motor} calibrada para {pct:.1f}%.", tipo="energia")
                return self._send_json({"ok": True, "energia": en})

            if path == "/api/energia/regras":
                def _upd_cfg(cfg: dict[str, Any]) -> dict[str, Any]:
                    e = cfg.setdefault("energia", {})
                    for k in ("teto_dia_pct", "reserva_pct"):
                        if k in body:
                            e[k] = float(body[k])
                    for k in ("horario_inicio", "horario_fim"):
                        if k in body:
                            e[k] = str(body[k])
                    m = cfg.setdefault("motores", {})
                    if "modo_execucao" in body and body["modo_execucao"] in ("simulacao", "real"):
                        m["modo_execucao"] = body["modo_execucao"]
                    if "padrao" in body:
                        m["padrao"] = str(body["padrao"])
                    if "reserva" in body:
                        m["reserva"] = str(body["reserva"])
                    if "limite_rotacao_pct" in body:
                        m["limite_rotacao_pct"] = float(body["limite_rotacao_pct"])
                    if "pipeline_hibrido" in body:
                        cfg["pipeline_hibrido"] = bool(body["pipeline_hibrido"])
                    return cfg

                cfg = update_json(CONFIG_PATH, {}, _upd_cfg)
                append_mensagem(f"Motores/energia atualizados ({cfg['motores']['modo_execucao']}).", tipo="energia")
                return self._send_json({"ok": True, "config": cfg})

            if path == "/api/config/tema":
                def _upd_tema(cfg: dict[str, Any]) -> dict[str, Any]:
                    for k in ("ciclo", "modo_gravacao", "aviso_sonoro"):
                        if k in body:
                            cfg[k] = body[k]
                    return cfg

                cfg = update_json(CONFIG_PATH, {}, _upd_tema)
                return self._send_json({"ok": True, "config": cfg})

            if path == "/api/casa":
                return self._handle_casa(body)

            if path == "/api/correio/postei":
                caminho = (body.get("caminho") or "").strip()
                alvo = (BASE_DIR / caminho).resolve()
                if alvo.parent.parent != CORREIO_DIR.resolve() or not entrega.pronto(alvo):
                    return self._send_json({"erro": "Pacote incompleto ou sem validação."}, 400)
                try:
                    with (alvo / ".postado").open("x", encoding="utf-8") as registro:
                        registro.write(now_iso())
                except FileExistsError:
                    return self._send_json({"erro": "Vídeo já marcado como postado."}, 409)
                _invalidate_state_cache()
                casa_slug = alvo.parent.name
                hist = MEMORIA_DIR / casa_slug / "HISTORICO.txt"
                if hist.parent.exists():
                    with hist.open("a", encoding="utf-8") as fh:
                        fh.write(f"{today_str()} | Carteiro | Vídeo {alvo.name} postado.\n")
                append_mensagem(f"Vídeo {alvo.name} de {casa_slug} marcado como POSTADO!", tipo="feito", casa=casa_slug)
                return self._send_json({"ok": True})

            if path == "/api/correio/limpar":
                casa_slug = str(body.get("casa") or "")
                video = str(body.get("video") or "")
                codigo = entrega.ID_VIDEO.fullmatch(video)
                if not codigo or casa_slug != safe_slug(casa_slug):
                    raise ValueError("Informe a casa e o identificador completo do vídeo com mês.")
                pacote = CORREIO_DIR / casa_slug / video
                if not (pacote / ".postado").is_file() or pacote.resolve() != pacote:
                    raise ValueError("A limpeza exige confirmação de postagem do pacote.")
                pasta = CANAIS_DIR / casa_slug / codigo[1] / codigo[2] / "04-Material"
                if pasta.resolve() != pasta:
                    raise ValueError("A pasta de material não pode redirecionar a limpeza.")
                alvos = list(pasta.iterdir()) if pasta.is_dir() else []
                if any(a.resolve() != a for a in alvos):
                    raise ValueError("Revise os links existentes no material antes de limpar.")
                simular = body.get("simular") is not False
                if simular:
                    return self._send_json(
                        {"ok": True, "simular": True, "arquivos": [str(a.relative_to(BASE_DIR)).replace("\\", "/") for a in alvos]}
                    )
                movidos = [lixeira.enviar_para_lixeira(a) for a in alvos]
                falhas = sum(not item.get("ok") for item in movidos)
                if falhas:
                    return self._send_json({"erro": f"{falhas} item(ns) não foram para a Lixeira.", "movidos": movidos}, 500)
                append_mensagem(f"Limpeza segura em {casa_slug}: {len(movidos)} item(ns) para a Lixeira.", tipo="sistema", casa=casa_slug)
                return self._send_json({"ok": True, "simular": False, "movidos": movidos})

            return self._send_json({"erro": "Rota POST não encontrada"}, 404)
        except ConflitoVila as exc:
            return self._send_json({"erro": str(exc)}, 409)
        except ValueError as exc:
            return self._send_json({"erro": str(exc)}, 400)
        except Exception as exc:
            return self._send_json({"erro": str(exc)}, 500)

    def _handle_consultorio(self, body: dict[str, Any]) -> None:
        acao = (body.get("acao") or "adicionar").lower()
        if acao == "adicionar":
            papel = self._validar_papel(str(body.get("papel") or "pauteiro"))
            casa = self._validar_casa_se_informada(str(body.get("casa") or ""))
            item = {
                "id": f"AG-{int(time.time() * 1000)}",
                "casa": casa,
                "papel": papel,
                "instrucao": (body.get("instrucao") or "Produzir próximo vídeo da fila.").strip(),
                "estado": "pendente",
                "criada": now_iso(),
            }
            qtd = max(1, min(10, int(body.get("quantidade") or 1)))
            criados: list[str] = []

            def _add(data: dict[str, Any]) -> dict[str, Any]:
                ags = data.setdefault("agendamentos", [])
                pendentes = sum(1 for a in ags if a.get("estado") == "pendente")
                if pendentes + qtd > 10:
                    livres = max(0, 10 - pendentes)
                    raise ValueError(f"Consultório cheio: {pendentes}/10 ocupados (restam {livres} vaga(s)).")
                for i in range(qtd):
                    cp = dict(item)
                    cp["id"] = f"{item['id']}-{i+1}"
                    ags.append(cp)
                    criados.append(cp["id"])
                return data

            cons = update_json(CONSULTORIO_PATH, {"agendamentos": []}, _add)
            append_mensagem(f"Consultório (SUS): {qtd} pedido(s) agendado(s) para {item['casa'] or 'próxima casa livre'}.", tipo="fila")
            return self._send_json({"ok": True, "criados": criados, "consultorio": cons})

        if acao == "remover":
            aid = (body.get("id") or "").strip()

            def _rem(data: dict[str, Any]) -> dict[str, Any]:
                data["agendamentos"] = [a for a in data.get("agendamentos", []) if a.get("id") != aid]
                return data

            cons = update_json(CONSULTORIO_PATH, {"agendamentos": []}, _rem)
            return self._send_json({"ok": True, "consultorio": cons})

        if acao == "despachar":
            operario._despachar_consultorio_se_livre()
            return self._send_json({"ok": True})

        return self._send_json({"erro": "Ação inválida no Consultório"}, 400)

    def _handle_casa(self, body: dict[str, Any]) -> None:
        acao = (body.get("acao") or "").lower()
        if acao == "criar":
            nova = _criar_casa(body)
            return self._send_json({"ok": True, "casa": nova})

        slug = safe_slug(body.get("slug") or "")
        if not slug:
            return self._send_json({"erro": "Slug do canal obrigatório"}, 400)

        if acao in ("pausar", "retomar", "automatico"):
            def _mut(data: dict[str, Any]) -> dict[str, Any]:
                for c in data.get("casas", []):
                    if c.get("slug") == slug:
                        if acao == "pausar":
                            c["pausado"] = True
                        elif acao == "retomar":
                            c["pausado"] = False
                        elif acao == "automatico":
                            c["automatico"] = bool(body.get("valor", not c.get("automatico")))
                return data

            update_json(VILA_PATH, {"casas": []}, _mut)
            append_mensagem(f"Casa {slug}: ação '{acao}' aplicada.", tipo="sistema", casa=slug)
            return self._send_json({"ok": True})

        if acao == "atualizar_memoria":
            arquivo = Path(body.get("arquivo") or "").name
            if arquivo not in ("CANAL.txt", "PUBLICO.txt", "ESTILO.txt", "LICOES.txt", "PERFIL_CANAL.md", "PLANO_30_DIAS.md"):
                return self._send_json({"erro": "Arquivo de memória não permitido"}, 400)
            mem_path = MEMORIA_DIR / slug / arquivo
            mem_path.parent.mkdir(parents=True, exist_ok=True)
            mem_path.write_text(str(body.get("conteudo") or ""), encoding="utf-8")
            return self._send_json({"ok": True})

        if acao == "apagar":
            confirm = (body.get("confirmacao") or "").strip()
            vila = read_json(VILA_PATH, {"casas": []})
            alvo_casa = next((c for c in vila.get("casas", []) if c.get("slug") == slug and not c.get("arquivado")), None)
            if not alvo_casa:
                return self._send_json({"erro": "Canal não encontrado"}, 404)
            if confirm != alvo_casa["nome"] and confirm != slug:
                return self._send_json({"erro": f"Digite exatamente '{alvo_casa['nome']}' para confirmar."}, 400)

            canceladas = operario.cancelar_tarefas_da_casa(slug)
            res_trash = []
            for p in (
                CANAIS_DIR / slug,
                MEMORIA_DIR / slug,
                CORREIO_DIR / slug,
                DADOS_DIR / "analise" / slug,
                CEREBRO_DIR / f"{slug}.json",
            ):
                if p.exists():
                    res_trash.append(lixeira.enviar_para_lixeira(p))

            def _arch(data: dict[str, Any]) -> dict[str, Any]:
                for c in data.get("casas", []):
                    if c.get("slug") == slug:
                        c["arquivado"] = True
                        c["pausado"] = True
                return data

            update_json(VILA_PATH, {"casas": []}, _arch)
            append_mensagem(
                f"Demolidor enviou {alvo_casa['nome']} para a Lixeira ({len(res_trash)} item(ns), {len(canceladas)} tarefa(s) cancelada(s)).",
                tipo="sistema",
                casa=slug,
            )
            return self._send_json({"ok": True, "lixeira": res_trash, "tarefas_canceladas": canceladas})

        return self._send_json({"erro": f"Ação desconhecida: {acao}"}, 400)

    def _serve_app_file(self, rel_name: str, ctype: str) -> None:
        alvo = (APP_DIR / rel_name).resolve()
        if not is_within(alvo, [APP_DIR]) or not alvo.exists():
            return self._send_json({"erro": "Asset ausente"}, 404)
        if rel_name == "index.html":
            html_txt = alvo.read_text(encoding="utf-8")
            meta_tag = f'<meta name="vila-csrf" content="{CSRF_TOKEN}">'
            if "</head>" in html_txt:
                html_txt = html_txt.replace("</head>", f"  {meta_tag}\n</head>", 1)
            else:
                html_txt = meta_tag + html_txt
            return self._send_bytes(html_txt.encode("utf-8"), ctype)
        return self._send_bytes(alvo.read_bytes(), ctype)

    def _stream_file_range(
        self,
        alvo: Path,
        ctype: str,
        start: int,
        length: int,
        status: int = 200,
        extra: dict[str, str] | None = None,
        head_only: bool = False,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(length))
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        if head_only or length <= 0:
            return
        remaining = length
        with alvo.open("rb") as fh:
            fh.seek(start)
            while remaining > 0:
                chunk = fh.read(min(65536, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    break
                remaining -= len(chunk)

    def _serve_channel_file(self, rel_param: str, head_only: bool = False) -> None:
        clean = urllib.parse.unquote(rel_param).lstrip("/\\")
        alvo = (BASE_DIR / clean).resolve()
        if not is_within(alvo, [CANAIS_DIR, CORREIO_DIR, RELATORIOS_DIR]):
            return self._send_json({"erro": "Acesso proibido fora das pastas permitidas"}, 403)
        if not alvo.is_file():
            return self._send_json({"erro": "Arquivo não encontrado"}, 404)

        ctype, _ = mimetypes.guess_type(str(alvo))
        ctype = ctype or "application/octet-stream"
        size = alvo.stat().st_size
        range_hdr = self.headers.get("Range")
        if range_hdr and range_hdr.startswith("bytes="):
            spec = range_hdr[6:].split(",")[0].strip()
            parts = spec.split("-", 1)
            if len(parts) != 2:
                return self._send_bytes(b"", "text/plain", 416, extra={"Content-Range": f"bytes */{size}"})
            start_s, end_s = parts[0].strip(), parts[1].strip()
            try:
                if not start_s and end_s:
                    suffix = int(end_s)
                    if suffix <= 0:
                        raise ValueError("suffix")
                    start = max(0, size - suffix)
                    end = size - 1
                else:
                    start = int(start_s) if start_s else 0
                    end = int(end_s) if end_s else size - 1
            except ValueError:
                return self._send_bytes(b"", "text/plain", 416, extra={"Content-Range": f"bytes */{size}"})
            if size == 0 or start < 0 or end < start or start >= size:
                return self._send_bytes(b"", "text/plain", 416, extra={"Content-Range": f"bytes */{size}"})
            end = min(end, size - 1)
            length = end - start + 1
            return self._stream_file_range(
                alvo,
                ctype,
                start,
                length,
                status=int(HTTPStatus.PARTIAL_CONTENT),
                extra={"Accept-Ranges": "bytes", "Content-Range": f"bytes {start}-{end}/{size}"},
                head_only=head_only,
            )
        return self._stream_file_range(alvo, ctype, 0, size, status=200, extra={"Accept-Ranges": "bytes"}, head_only=head_only)


# Mantém alias para compatibilidade com scripts de teste
MarineFordHandler = VilaHandler


def main() -> None:
    carregar_env_seguro()
    cfg = read_json(CONFIG_PATH, {})
    parser = argparse.ArgumentParser(description="Servidor da Vila dos Canais")
    parser.add_argument("--port", type=int, default=int(cfg.get("porta", 4790)), help="Porta local em 127.0.0.1")
    parser.add_argument("--no-browser", action="store_true", help="Não abrir navegador automaticamente")
    parser.add_argument("--check", action="store_true", help="Apenas valida estado e sai")
    args = parser.parse_args()

    if args.check:
        print(json.dumps(montar_estado(), ensure_ascii=False, indent=2)[:1200])
        return

    if not operario._queue_lock_held_by_other():
        MANAGER.recuperar_travadas()

    server = ThreadingHTTPServer(("127.0.0.1", args.port), VilaHandler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"Vila dos Canais ativa em {url} (Ctrl+C para encerrar)")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        MANAGER.desligar()
        server.server_close()


if __name__ == "__main__":
    main()

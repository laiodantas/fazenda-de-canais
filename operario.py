"""Operário da Vila dos Canais: lê a fila, dispara OpenCode Go / Codex / Simulação e processa relatórios."""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import energia
from storage import (
    BASE_DIR,
    CANAIS_DIR,
    CORREIO_DIR,
    DADOS_DIR,
    FUNCIONARIOS_DIR,
    MEMORIA_DIR,
    RELATORIOS_DIR,
    append_mensagem,
    now_iso,
    read_json,
    today_str,
    update_json,
)

CONFIG_PATH = BASE_DIR / "config.json"
VILA_PATH = DADOS_DIR / "vila.json"
FILA_PATH = DADOS_DIR / "fila.json"
CONSULTORIO_PATH = DADOS_DIR / "consultorio.json"
CATALOGO_PATH = FUNCIONARIOS_DIR / "catalogo.json"
TAREFAS_DIR = DADOS_DIR / "tarefas"

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
LIMIT_PATTERNS = re.compile(
    r"(usage\s*limit|rate\s*limit|quota\s*exceeded|too\s*many\s*requests|429|capacity|limit\s*reached)",
    re.IGNORECASE,
)


def resolve_cli(name: str) -> list[str] | None:
    """Resolve um executável CLI no Windows/POSIX retornando o prefixo de argv."""
    found = shutil.which(name)
    if not found:
        return None
    ext = Path(found).suffix.lower()
    if sys.platform == "win32":
        if ext == ".ps1":
            return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", found]
        if ext in (".cmd", ".bat"):
            return ["cmd", "/c", found]
    return [found]


def detectar_ferramentas() -> dict[str, Any]:
    """Detecta CLIs e componentes locais sem acessar credenciais."""
    return {
        "python": sys.version.split()[0],
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "ffprobe": bool(shutil.which("ffprobe")),
        "yt_dlp": bool(shutil.which("yt-dlp")),
        "node": bool(shutil.which("node")),
        "opencode": bool(resolve_cli("opencode")),
        "codex": bool(resolve_cli("codex")),
        "claude": bool(resolve_cli("claude")),
        "video_kit": (BASE_DIR / "skills" / "Video-Cinematografico" / "ferramentas" / "montar.py").exists(),
    }


def _carregar_catalogo() -> dict[str, Any]:
    return read_json(CATALOGO_PATH, {"funcionarios": {}, "modelos": {}, "fluxo_video": []})


def _buscar_casa(slug: str) -> dict[str, Any] | None:
    vila = read_json(VILA_PATH, {"casas": []})
    for c in vila.get("casas", []):
        if c.get("slug") == slug:
            return c
    return None


def _proximo_video_pasta(casa: dict[str, Any]) -> Path:
    base_canal = BASE_DIR / casa.get("pasta", f"canais/{casa['slug']}")
    mes = time.strftime("%Y-%m")
    num = casa.get("ultimo_video") or "001"
    pasta = base_canal / mes / num
    for sub in ("01-Roteiro", "02-Audio", "03-Postar", "04-Material"):
        (pasta / sub).mkdir(parents=True, exist_ok=True)
    return pasta


def montar_prompt(tarefa: dict[str, Any], casa: dict[str, Any] | None) -> tuple[Path, str]:
    """Monta o arquivo de prompt completo combinando papel, regras comuns, memória e tarefa."""
    TAREFAS_DIR.mkdir(parents=True, exist_ok=True)
    papel = tarefa["papel"]
    papel_md = FUNCIONARIOS_DIR / f"{papel}.md"
    comum_md = FUNCIONARIOS_DIR / "_regras_comuns.md"

    papel_txt = papel_md.read_text(encoding="utf-8") if papel_md.exists() else f"# {papel}\n"
    comum_txt = comum_md.read_text(encoding="utf-8") if comum_md.exists() else ""

    casa_slug = tarefa.get("casa") or "geral"
    mem_dir = MEMORIA_DIR / casa_slug
    canal_dir = BASE_DIR / (casa.get("pasta", f"canais/{casa_slug}") if casa else f"canais/{casa_slug}")
    video_pasta = tarefa.get("video_pasta") or (str(_proximo_video_pasta(casa).relative_to(BASE_DIR)) if casa else "")

    extras = []
    if casa:
        if papel == "pauteiro":
            refs = "\n".join(f"  - {r}" for r in (casa.get("referencias") or []))
            extras.append(f"- Prompt do Pauteiro: {casa.get('prompt_pauteiro', '')}")
            extras.append(f"- Canais de referência:\n{refs or '  (nenhum cadastrado)'}")
        elif papel == "narrador":
            extras.append(f"- Motor de voz: {casa.get('tts_motor', 'edge-tts')} | Voz: {casa.get('tts_voz', 'pt-BR-AntonioNeural')}")
        elif papel == "auditor":
            extras.append(f"- Regras do Auditor: {json.dumps(casa.get('auditor_regras', {}), ensure_ascii=False)}")

    prompt_body = "\n".join(
        [
            papel_txt.strip(),
            "",
            comum_txt.strip(),
            "",
            "---",
            "## Contexto desta Missão (Vila dos Canais)",
            f"- Tarefa ID: {tarefa['id']}",
            f"- Casa/Canal: {casa['nome'] if casa else casa_slug} (`{casa_slug}`)",
            f"- Pasta da Memória: `{mem_dir}`",
            f"- Pasta do Canal: `{canal_dir}`",
            f"- Pasta do Vídeo Atual: `{BASE_DIR / video_pasta}`" if video_pasta else "- Pasta do Vídeo Atual: (nível de vila)",
            f"- Raiz da Vila: `{BASE_DIR}`",
            f"- Motor Video-Cinematografico: `{BASE_DIR / 'skills' / 'Video-Cinematografico' / 'ferramentas'}`",
            *extras,
            "",
            "## Instrução da Tarefa",
            tarefa.get("instrucao", "").strip(),
            "",
            "Lembre-se de finalizar EXATAMENTE com o bloco:",
            "=== RELATORIO VILA ===",
            "status: feito | aguardando_aprovacao | falhou | parcial",
            "resumo: <1 a 3 frases para a pessoa>",
            "arquivos: <caminhos separados por ; ou vazio>",
            "proximo: <papel do próximo funcionário ou 'dono' ou 'nenhum'>",
            "pergunta: <uma decisão que trava o seu trabalho, ou vazio>",
            "=== FIM ===",
        ]
    )
    prompt_path = TAREFAS_DIR / f"{tarefa['id']}_prompt.md"
    prompt_path.write_text(prompt_body, encoding="utf-8")
    return prompt_path, prompt_body


def parse_relatorio(texto: str) -> dict[str, Any]:
    """Extrai o bloco estruturado === RELATORIO VILA === ... === FIM === da saída da IA."""
    m = re.search(r"===\s*RELATORIO VILA\s*===(.*?)===\s*FIM\s*===", texto, re.DOTALL | re.IGNORECASE)
    if not m:
        resumo = texto.strip().splitlines()[-1][:280] if texto.strip() else "Saída sem bloco RELATORIO VILA."
        return {
            "encontrado": False,
            "status": "parcial",
            "resumo": resumo,
            "arquivos": [],
            "proximo": "nenhum",
            "pergunta": "",
        }
    block = m.group(1)
    fields: dict[str, str] = {}
    for line in block.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fields[k.strip().lower()] = v.strip()

    status = fields.get("status", "parcial").lower()
    if status not in ("feito", "aguardando_aprovacao", "falhou", "parcial"):
        status = "parcial"
    arquivos_raw = fields.get("arquivos", "")
    arquivos = [a.strip() for a in arquivos_raw.split(";") if a.strip()]
    return {
        "encontrado": True,
        "status": status,
        "resumo": fields.get("resumo", "Tarefa concluída."),
        "arquivos": arquivos,
        "proximo": fields.get("proximo", "nenhum").lower(),
        "pergunta": fields.get("pergunta", ""),
    }


def _extract_opencode_text(stdout: str) -> str:
    texts: list[str] = []
    for line in stdout.splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            ev = json.loads(s)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict):
            part = ev.get("part") or {}
            if isinstance(part, dict) and part.get("type") == "text" and part.get("text"):
                texts.append(str(part["text"]))
            elif ev.get("type") == "text" and ev.get("text"):
                texts.append(str(ev["text"]))
            elif ev.get("content") and isinstance(ev.get("content"), str):
                texts.append(ev["content"])
    return "\n".join(texts).strip() if texts else stdout


def executar_opencode(prompt_file: Path, cwd: Path, modelo: str = "") -> tuple[int, str, float]:
    """Executa uma tarefa via OpenCode Go CLI (`opencode run`)."""
    prefix = resolve_cli("opencode")
    if not prefix:
        return 127, "CLI `opencode` não encontrado no PATH.", 0.0
    cmd = prefix + ["run", "--format", "json", "--auto", "--archived", "-f", str(prompt_file)]
    if modelo:
        cmd.extend(["-m", modelo])
    cmd.append("Leia o arquivo anexado com todas as regras e execute a tarefa. Finalize com o bloco === RELATORIO VILA === ... === FIM ===.")
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
        timeout=900,
    )
    raw = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    text = _extract_opencode_text(proc.stdout or "") or raw
    return proc.returncode, text, 0.0


def executar_codex(
    prompt_body: str,
    cwd: Path,
    out_file: Path,
    modelo: str = "",
    sandbox: str = "workspace-write",
) -> tuple[int, str, float]:
    """Executa uma tarefa via Codex CLI (`codex exec`)."""
    prefix = resolve_cli("codex")
    if not prefix:
        return 127, "CLI `codex` não encontrado no PATH.", 0.0
    cmd = prefix + [
        "exec",
        "--skip-git-repo-check",
        "--ephemeral",
        "-C",
        str(cwd),
        "--add-dir",
        str(BASE_DIR),
        "-s",
        sandbox,
        "-o",
        str(out_file),
    ]
    if modelo:
        cmd.extend(["-m", modelo])
    cmd.append("-")
    proc = subprocess.run(
        cmd,
        input=prompt_body,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
        timeout=900,
    )
    final_msg = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    raw = final_msg or ((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else ""))
    return proc.returncode, raw, 0.0


def executar_claude(prompt_file: Path, cwd: Path, modelo: str = "", max_usd: float = 3.0) -> tuple[int, str, float]:
    """Adaptador opcional para Claude Code CLI (`claude -p`)."""
    prefix = resolve_cli("claude")
    if not prefix:
        return 127, "CLI `claude` não encontrado no PATH.", 0.0
    cmd = prefix + [
        "-p",
        f"Execute a tarefa descrita em {prompt_file}.",
        "--append-system-prompt-file",
        str(prompt_file),
        "--output-format",
        "stream-json",
        "--verbose",
        "--max-budget-usd",
        str(max_usd),
    ]
    if modelo:
        cmd.extend(["--model", modelo])
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
        timeout=900,
    )
    custo = 0.0
    texts: list[str] = []
    for line in (proc.stdout or "").splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            ev = json.loads(s)
        except json.JSONDecodeError:
            continue
        if isinstance(ev, dict) and ev.get("type") == "result":
            custo = float(ev.get("total_cost_usd") or 0.0)
            if ev.get("result"):
                texts.append(str(ev["result"]))
    out = "\n".join(texts).strip() or ((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else ""))
    return proc.returncode, out, custo


def _salvar_temas_pendentes(casa_slug: str, temas: list[dict[str, Any]]) -> None:
    def _mut(data: dict[str, Any]) -> dict[str, Any]:
        for c in data.get("casas", []):
            if c.get("slug") == casa_slug:
                c["temas_pendentes"] = temas
        return data

    update_json(VILA_PATH, {"casas": []}, _mut)


def _incrementar_entregas(casa_slug: str) -> None:
    def _mut(data: dict[str, Any]) -> dict[str, Any]:
        for c in data.get("casas", []):
            if c.get("slug") == casa_slug:
                c["entregas"] = int(c.get("entregas", 0)) + 1
        return data

    update_json(VILA_PATH, {"casas": []}, _mut)


def executar_simulacao(tarefa: dict[str, Any], casa: dict[str, Any] | None) -> tuple[int, str, float]:
    """Executa simulação realista da esteira sem gastar tokens externos."""
    time.sleep(0.8)
    papel = tarefa["papel"]
    casa_slug = tarefa.get("casa") or "geral"
    canal_dir = BASE_DIR / (casa.get("pasta", f"canais/{casa_slug}") if casa else f"canais/{casa_slug}")
    video_pasta = BASE_DIR / (tarefa.get("video_pasta") or f"canais/{casa_slug}/{time.strftime('%Y-%m')}/001")
    for sub in ("01-Roteiro", "02-Audio", "03-Postar", "04-Material"):
        (video_pasta / sub).mkdir(parents=True, exist_ok=True)

    aprov_cfg = read_json(CONFIG_PATH, {}).get("aprovacoes", {})
    auto_casa = bool(casa and casa.get("automatico"))
    arquivos: list[str] = []
    status = "feito"
    proximo = "nenhum"
    resumo = f"[Simulação] {papel} concluiu sua etapa."
    pergunta = ""

    if papel == "pauteiro":
        nicho = (casa or {}).get("nicho", "Curiosidades")
        temas = [
            {"id": f"t-{int(time.time())}-1", "titulo": f"O Segredo Oculto de {nicho} que Quase Ninguém Nota", "gancho": "Nos primeiros 15 segundos revelamos o erro que mudou a história.", "duracao": "10 min", "forca": 5},
            {"id": f"t-{int(time.time())}-2", "titulo": f"Por que Todos Acreditavam Nessa Versão de {nicho}?", "gancho": "Documentos descobertos décadas depois provam o oposto.", "duracao": "9 min", "forca": 4},
            {"id": f"t-{int(time.time())}-3", "titulo": f"O Caso Esquecido que Mudou Tudo em {nicho}", "gancho": "Uma decisão tomada em silêncio alterou o rumo de toda uma era.", "duracao": "11 min", "forca": 5},
            {"id": f"t-{int(time.time())}-4", "titulo": f"3 Pistas Reais que Ninguém Ligou Até Hoje ({nicho})", "gancho": "Quando colocadas lado a lado, as datas não batem.", "duracao": "8 min", "forca": 4},
            {"id": f"t-{int(time.time())}-5", "titulo": f"O Experimento Proibido Ligado a {nicho}", "gancho": "Por que os registros sumiram logo após o primeiro teste?", "duracao": "12 min", "forca": 4},
        ]
        if casa:
            _salvar_temas_pendentes(casa_slug, temas)
        out = video_pasta / "01-Roteiro" / "pautas_sugeridas.md"
        out.write_text(
            "# Pautas Geradas (Simulação)\n" + "\n".join(f"{i+1}. {t['titulo']}" for i, t in enumerate(temas)),
            encoding="utf-8",
        )
        arquivos = [str(out.relative_to(BASE_DIR))]
        status = "feito" if auto_casa or not aprov_cfg.get("tema", True) else "aguardando_aprovacao"
        proximo = "roteirista"
        resumo = f"{len(temas)} pautas criadas com base nas referências."
        pergunta = "" if status == "feito" else "Marque as pautas aprovadas no Pauteiro."
    elif papel == "roteirista":
        out = video_pasta / "01-Roteiro" / "roteiro.md"
        out.write_text(
            f"## NARRAÇÃO\n### Gancho\n{tarefa.get('instrucao', 'Mistério histórico')}\n[VISUAL: mapa antigo e documentos]\n[SOM: tensão sutil]\n## FONTES\n- Registro histórico simulado (modo estrutura)\n",
            encoding="utf-8",
        )
        arquivos = [str(out.relative_to(BASE_DIR))]
        status = "aguardando_aprovacao" if aprov_cfg.get("roteiro", True) else "feito"
        proximo = "narrador"
        resumo = "Roteiro estruturado salvo em 01-Roteiro/roteiro.md."
        pergunta = "" if status == "feito" else "Confira o roteiro antes de disparar Narrador e Designer."
    elif papel == "narrador":
        srt = video_pasta / "02-Audio" / "narracao.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:04,500\nNarração sincronizada pronta para montagem.\n", encoding="utf-8")
        arquivos = [str(srt.relative_to(BASE_DIR))]
        proximo = "editor"
        resumo = f"Narração ({(casa or {}).get('tts_motor', 'edge-tts')}) e legenda SRT geradas."
    elif papel == "editor":
        dec = video_pasta / "04-Material" / "decupagem.json"
        dec.write_text('{"modo":"simulacao","tomadas":[{"id":1,"busca":"historical archive aerial","duracao":3.0}]}', encoding="utf-8")
        arquivos = [str(dec.relative_to(BASE_DIR))]
        proximo = "auditor"
        resumo = "Decupagem e montagem Video-Cinematografico concluídas."
    elif papel == "designer":
        capa = video_pasta / "03-Postar" / "capa_proposta.txt"
        capa.write_text("Opções de texto para capa (Codex + Pillow):\n1. A VERDADE OCULTA\n2. NINGUÉM VIU ISSO\n3. O ARQUIVO PROIBIDO\n", encoding="utf-8")
        arquivos = [str(capa.relative_to(BASE_DIR))]
        status = "aguardando_aprovacao" if aprov_cfg.get("texto_capa", True) else "feito"
        proximo = "nenhum"
        resumo = "3 opções de texto e layout de thumbnail preparadas pelo Designer (Codex)."
        pergunta = "" if status == "feito" else "Escolha o texto da thumbnail."
    elif papel == "auditor":
        aud = video_pasta / "03-Postar" / "auditoria.md"
        aud.write_text("# Auditoria — Nota 9.2/10\n- Gancho forte nos 20s iniciais\n- Ritmo alinhado às referências\n- Narração e legendas conferidas.\n", encoding="utf-8")
        arquivos = [str(aud.relative_to(BASE_DIR))]
        status = "aguardando_aprovacao" if aprov_cfg.get("entrega", True) else "feito"
        proximo = "carteiro"
        resumo = "Auditor aprovou roteiro, voz e edição (9.2/10). Aguardando liberação final."
        pergunta = "" if status == "feito" else "Liberar entrega para o Carteiro?"
    elif papel == "carteiro":
        pkg_dir = CORREIO_DIR / casa_slug / video_pasta.name
        pkg_dir.mkdir(parents=True, exist_ok=True)
        pkg = pkg_dir / "PACOTE.md"
        pkg.write_text(
            f"# Pacote Pronto — {casa_slug} ({video_pasta.name})\n\n"
            "- **Título:** O Segredo Oculto que Quase Ninguém Nota\n"
            "- **Descrição:** Documentário produzido na Vila dos Canais.\n"
            "- **Tags:** historia, curiosidades, documentario\n"
            "- **Pasta origem:** `" + str(video_pasta.relative_to(BASE_DIR)) + "`\n",
            encoding="utf-8",
        )
        if casa:
            _incrementar_entregas(casa_slug)
        arquivos = [str(pkg.relative_to(BASE_DIR))]
        proximo = "nenhum"
        resumo = f"Pacote entregue no Correio ({pkg_dir.name})."
    elif papel == "organizador":
        org = video_pasta / "03-Postar" / "plano_publicacao.md"
        org.write_text("# Plano de Publicação (Organizador)\n- Agendamento: Terça 18:00\n- Playlist: Documentários Principais\n- Comentário fixado e Post na Comunidade prontos.\n", encoding="utf-8")
        arquivos = [str(org.relative_to(BASE_DIR))]
        resumo = "Agendamento, playlists, tags e post da comunidade preparados."
    elif papel in ("cacador", "viabilidade", "estrategista", "analista", "bibliotecario"):
        RELATORIOS_DIR.mkdir(parents=True, exist_ok=True)
        rel = RELATORIOS_DIR / f"{papel}_{today_str()}.md"
        rel.write_text(f"# Relatório {papel} ({today_str()})\n\nGerado em modo simulação para validar a Vila dos Canais.\n", encoding="utf-8")
        arquivos = [str(rel.relative_to(BASE_DIR))]
        proximo = "viabilidade" if papel == "cacador" else "nenhum"
        resumo = f"Relatório de {papel} salvo em {rel.name}."
    elif papel == "shorteiro":
        sh = video_pasta / "03-Postar" / "shorts_plano.md"
        sh.write_text("# Cortes Shorts 9:16\n- Roteiro curto + gancho no 1º segundo prontos.\n", encoding="utf-8")
        arquivos = [str(sh.relative_to(BASE_DIR))]
        resumo = "Shorts 9:16 gerados para o canal."

    if casa:
        mem_dir = MEMORIA_DIR / casa_slug
        mem_dir.mkdir(parents=True, exist_ok=True)
        hist = mem_dir / "HISTORICO.txt"
        with hist.open("a", encoding="utf-8") as fh:
            fh.write(f"{today_str()} | {papel} | {resumo}\n")

    txt = "\n".join(
        [
            f"Simulação concluída para {papel} em {canal_dir.name}.",
            "",
            "=== RELATORIO VILA ===",
            f"status: {status}",
            f"resumo: {resumo}",
            f"arquivos: {';'.join(arquivos)}",
            f"proximo: {proximo}",
            f"pergunta: {pergunta}",
            "=== FIM ===",
        ]
    )
    return 0, txt, 0.0


def atualizar_casa_apos_tarefa(casa_slug: str, papel: str, estado: str) -> None:
    """Atualiza etapa_atual na casa em dados/vila.json."""
    if not casa_slug:
        return

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        for c in data.get("casas", []):
            if c.get("slug") == casa_slug:
                c["etapa_atual"] = papel
                c["ultimo_estado"] = estado
        return data

    update_json(VILA_PATH, {"casas": []}, _mutate)


def enfileirar_tarefa(
    casa: str,
    papel: str,
    instrucao: str,
    motor: str | None = None,
    pai: str | None = None,
    video_pasta: str | None = None,
) -> dict[str, Any]:
    """Cria nova tarefa na fila garantindo ID sequencial único."""
    catalogo = _carregar_catalogo()
    cfg = read_json(CONFIG_PATH, {})
    papel_info = catalogo.get("funcionarios", {}).get(papel, {})
    preferido = motor or papel_info.get("motor") or cfg.get("motores", {}).get("padrao", "opencode")
    chosen_motor = energia.escolher_motor_disponivel(preferido, cfg)

    created: dict[str, Any] = {}

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        tarefas = data.setdefault("tarefas", [])
        prefix = f"T-{time.strftime('%Y%m%d')}-"
        seq = sum(1 for t in tarefas if str(t.get("id", "")).startswith(prefix)) + 1
        tid = f"{prefix}{seq:04d}"
        while any(t.get("id") == tid for t in tarefas):
            seq += 1
            tid = f"{prefix}{seq:04d}"

        casa_obj = _buscar_casa(casa) if casa else None
        vp = video_pasta
        if not vp and casa_obj:
            vp = str(_proximo_video_pasta(casa_obj).relative_to(BASE_DIR))

        item = {
            "id": tid,
            "casa": casa,
            "papel": papel,
            "motor": chosen_motor,
            "instrucao": instrucao.strip() or f"Executar rotina padrão do papel {papel}.",
            "estado": "fila",
            "criada": now_iso(),
            "inicio": None,
            "fim": None,
            "custo_usd": 0.0,
            "relatorio": None,
            "resumo": "",
            "arquivos": [],
            "proximo": "nenhum",
            "pergunta": "",
            "pai": pai,
            "video_pasta": vp,
        }
        tarefas.append(item)
        created.update(item)
        return data

    update_json(FILA_PATH, {"tarefas": []}, _mutate)
    append_mensagem(
        f"Nova missão: {papel} em {casa or 'Vila'} ({created['id']}).",
        tipo="fila",
        casa=casa,
        papel=papel,
        de="vila",
        para=casa or papel_info.get("predio", "laboratorio"),
    )
    return created


def disparar_proximos_apos_conclusao(tarefa: dict[str, Any], prox: str) -> None:
    """Encadeia próximos papéis (incluindo Narrador + Designer em paralelo após Roteirista)."""
    catalogo = _carregar_catalogo()
    casa_slug = tarefa.get("casa", "")
    papel = tarefa["papel"]
    vp = tarefa.get("video_pasta")

    if papel == "roteirista" and casa_slug:
        enfileirar_tarefa(casa_slug, "narrador", f"Narrar roteiro aprovado ({tarefa['id']}).", pai=tarefa["id"], video_pasta=vp)
        enfileirar_tarefa(casa_slug, "designer", f"Criar thumbnail para o roteiro ({tarefa['id']}).", pai=tarefa["id"], video_pasta=vp)
        return

    if prox in catalogo.get("funcionarios", {}):
        enfileirar_tarefa(
            casa=casa_slug,
            papel=prox,
            instrucao=f"Continuar produção após {papel} ({tarefa['id']}).",
            pai=tarefa["id"],
            video_pasta=vp,
        )


def processar_tarefa(tarefa: dict[str, Any]) -> dict[str, Any]:
    """Executa uma tarefa individual, registra relatório e cria próxima etapa se aplicável."""
    cfg = read_json(CONFIG_PATH, {})
    catalogo = _carregar_catalogo()
    papel = tarefa["papel"]
    papel_info = catalogo.get("funcionarios", {}).get(papel, {})
    casa_slug = tarefa.get("casa", "")
    casa = _buscar_casa(casa_slug) if casa_slug else None
    modo = cfg.get("motores", {}).get("modo_execucao", "simulacao")
    preferido = tarefa.get("motor") or papel_info.get("motor") or cfg.get("motores", {}).get("padrao", "opencode")
    motor = energia.escolher_motor_disponivel(preferido, cfg)

    cwd = (BASE_DIR / casa.get("pasta", f"canais/{casa_slug}")) if casa else BASE_DIR
    cwd.mkdir(parents=True, exist_ok=True)
    prompt_file, prompt_body = montar_prompt(tarefa, casa)
    out_file = TAREFAS_DIR / f"{tarefa['id']}_out.txt"

    if modo == "simulacao":
        code, raw_text, custo = executar_simulacao(tarefa, casa)
        motor_usado = f"{motor} (simulação)"
    else:
        motores_cfg = cfg.get("motores", {}).get("disponiveis", {})
        m_cfg = motores_cfg.get(motor, {})
        modelo = m_cfg.get("modelo") or catalogo.get("modelos", {}).get(motor, {}).get(papel_info.get("modelo", "producao"), "")
        if motor == "opencode":
            code, raw_text, custo = executar_opencode(prompt_file, cwd, modelo=modelo)
        elif motor == "codex":
            code, raw_text, custo = executar_codex(
                prompt_body, cwd, out_file, modelo=modelo, sandbox=m_cfg.get("sandbox", "workspace-write")
            )
        elif motor == "claude":
            code, raw_text, custo = executar_claude(
                prompt_file, cwd, modelo=modelo, max_usd=float(papel_info.get("max_usd", 3.0))
            )
        else:
            code, raw_text, custo = 1, f"Motor desconhecido: {motor}", 0.0
        motor_usado = motor

        if code != 0 and LIMIT_PATTERNS.search(raw_text or "") and papel_info.get("reserva"):
            reserva = papel_info.get("reserva_motor") or cfg.get("motores", {}).get("reserva")
            if reserva and reserva != motor and motores_cfg.get(reserva, {}).get("ativo"):
                append_mensagem(
                    f"Limite em {motor}; alternando para reserva {reserva} ({tarefa['id']}).",
                    tipo="aviso",
                    casa=casa_slug,
                    papel=papel,
                )
                r_cfg = motores_cfg.get(reserva, {})
                r_mod = r_cfg.get("modelo") or ""
                if reserva == "codex":
                    code, raw_text, custo = executar_codex(prompt_body, cwd, out_file, modelo=r_mod, sandbox=r_cfg.get("sandbox", "workspace-write"))
                elif reserva == "opencode":
                    code, raw_text, custo = executar_opencode(prompt_file, cwd, modelo=r_mod)
                motor_usado = reserva

    parsed = parse_relatorio(raw_text)
    if code != 0 and LIMIT_PATTERNS.search(raw_text or ""):
        novo_estado = "esperando_energia"
        parsed["resumo"] = "Limite temporário do motor atingido; aguardando energia para tentar novamente."
    elif code != 0 and not parsed["encontrado"]:
        novo_estado = "falhou"
        parsed["resumo"] = (raw_text or "Falha ao executar CLI.").strip()[:300]
    else:
        novo_estado = parsed["status"]

    if custo == 0.0 and modo != "simulacao" and novo_estado in ("feito", "aguardando_aprovacao", "parcial"):
        custo = 0.25

    if modo != "simulacao" and custo > 0:
        energia.registrar_uso(motor_usado, casa_slug or "vila", papel, tarefa["id"], custo, cfg)

    rel_path = TAREFAS_DIR / f"{tarefa['id']}.md"
    rel_md = (
        f"# Tarefa {tarefa['id']} — {papel_info.get('nome', papel)}\n\n"
        f"- **Casa:** {casa_slug or 'Vila'}\n"
        f"- **Motor usado:** {motor_usado}\n"
        f"- **Estado final:** {novo_estado}\n"
        f"- **Custo estimado (US$):** {custo:.2f}\n\n"
        f"## Resumo\n{parsed['resumo']}\n\n"
        f"## Saída\n```text\n{(raw_text or '').strip()[-6000:]}\n```\n"
    )
    rel_path.write_text(rel_md, encoding="utf-8")

    def _finish(data: dict[str, Any]) -> dict[str, Any]:
        for t in data.get("tarefas", []):
            if t.get("id") == tarefa["id"]:
                t["estado"] = novo_estado
                t["fim"] = now_iso()
                t["custo_usd"] = round(custo, 4)
                t["relatorio"] = str(rel_path.relative_to(BASE_DIR))
                t["resumo"] = parsed["resumo"]
                t["arquivos"] = parsed["arquivos"]
                t["proximo"] = parsed["proximo"]
                t["pergunta"] = parsed["pergunta"]
                t["motor_usado"] = motor_usado
        return data

    update_json(FILA_PATH, {"tarefas": []}, _finish)
    atualizar_casa_apos_tarefa(casa_slug, papel, novo_estado)

    if novo_estado == "aguardando_aprovacao":
        append_mensagem(
            f"{papel_info.get('nome', papel)} aguarda seu OK em {casa_slug or 'Vila'}: {parsed['resumo']}",
            tipo="aprovacao",
            casa=casa_slug,
            papel=papel,
        )
    elif novo_estado == "falhou":
        append_mensagem(
            f"Falha em {papel_info.get('nome', papel)} ({casa_slug}): {parsed['resumo']}",
            tipo="erro",
            casa=casa_slug,
            papel=papel,
        )
    elif novo_estado == "esperando_energia":
        append_mensagem(f"{tarefa['id']} aguardando energia.", tipo="energia", casa=casa_slug, papel=papel)
    else:
        append_mensagem(
            f"{papel_info.get('nome', papel)} concluiu ({casa_slug or 'Vila'}): {parsed['resumo']}",
            tipo="feito",
            casa=casa_slug,
            papel=papel,
        )
        disparar_proximos_apos_conclusao(tarefa, parsed["proximo"])

    return {"id": tarefa["id"], "estado": novo_estado, "resumo": parsed["resumo"]}


def _despachar_consultorio_se_livre() -> None:
    """Promove itens pendentes do Consultório (SUS) quando a casa fica ociosa."""
    vila = read_json(VILA_PATH, {"casas": []})
    fila = read_json(FILA_PATH, {"tarefas": []})
    ativas_por_casa = {
        t.get("casa")
        for t in fila.get("tarefas", [])
        if t.get("estado") in ("fila", "fazendo", "aguardando_aprovacao", "esperando_energia")
    }
    casas_livres = {
        c["slug"]
        for c in vila.get("casas", [])
        if not c.get("pausado") and not c.get("arquivado") and c["slug"] not in ativas_por_casa
    }
    if not casas_livres:
        return

    promover: list[dict[str, Any]] = []

    def _mut(data: dict[str, Any]) -> dict[str, Any]:
        for ag in data.get("agendamentos", []):
            if ag.get("estado") != "pendente":
                continue
            casa_alvo = ag.get("casa") or next(iter(casas_livres), "")
            if casa_alvo in casas_livres:
                ag["estado"] = "despachado"
                ag["despachado_em"] = now_iso()
                casas_livres.discard(casa_alvo)
                promover.append({**ag, "casa": casa_alvo})
        return data

    update_json(CONSULTORIO_PATH, {"agendamentos": []}, _mut)
    for item in promover:
        enfileirar_tarefa(
            casa=item["casa"],
            papel=item.get("papel", "pauteiro"),
            instrucao=item.get("instrucao", "Item agendado pelo Consultório (SUS)."),
        )
        append_mensagem(f"Consultório despachou '{item.get('papel')}' para {item['casa']}.", tipo="sistema", casa=item["casa"])


class OperarioManager:
    """Gerenciador de fila em segundo plano com paralelismo e Consultório automático."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running = False
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.recuperar_travadas()

    def recuperar_travadas(self) -> int:
        count = 0

        def _mutate(data: dict[str, Any]) -> dict[str, Any]:
            nonlocal count
            for t in data.get("tarefas", []):
                if t.get("estado") == "fazendo":
                    t["estado"] = "fila"
                    count += 1
            return data

        update_json(FILA_PATH, {"tarefas": []}, _mutate)
        if count:
            append_mensagem(f"{count} tarefa(s) retomadas para a fila.", tipo="sistema")
        return count

    @property
    def ativo(self) -> bool:
        return self._running

    def ligar(self) -> bool:
        with self._lock:
            if self._running:
                return True
            self._running = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._loop, name="OperarioVila", daemon=True)
            self._thread.start()
            append_mensagem("Operário da Vila LIGADO.", tipo="sistema")
            return True

    def desligar(self) -> bool:
        with self._lock:
            if not self._running:
                return False
            self._running = False
            self._stop_event.set()
            append_mensagem("Operário da Vila DESLIGADO.", tipo="sistema")
            return False

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.rodar_ciclo()
            except Exception as exc:
                append_mensagem(f"Erro no ciclo do operário: {exc}", tipo="erro")
            self._stop_event.wait(2.5)

    def rodar_ciclo(self) -> list[dict[str, Any]]:
        """Seleciona até `vagas_operario` tarefas respeitando dependências internas."""
        _despachar_consultorio_se_livre()
        cfg = read_json(CONFIG_PATH, {})
        vagas = max(1, int(cfg.get("vagas_operario", 3)))
        vila = read_json(VILA_PATH, {"casas": []})
        pausadas = {c["slug"] for c in vila.get("casas", []) if c.get("pausado") or c.get("arquivado")}
        catalogo = _carregar_catalogo()

        selecionadas: list[dict[str, Any]] = []

        def _pick(data: dict[str, Any]) -> dict[str, Any]:
            tarefas = data.get("tarefas", [])
            ocupadas_papel = {(t.get("casa"), t.get("papel")) for t in tarefas if t.get("estado") == "fazendo"}
            bloqueando_editor = {
                (t.get("casa"), t.get("video_pasta"))
                for t in tarefas
                if t.get("papel") in ("roteirista", "narrador")
                and t.get("estado") in ("fila", "fazendo", "aguardando_aprovacao", "esperando_energia")
            }

            for t in tarefas:
                if len(selecionadas) >= vagas:
                    break
                if t.get("estado") not in ("fila", "esperando_energia"):
                    continue
                casa = t.get("casa") or ""
                papel = t["papel"]
                if casa in pausadas:
                    continue
                if (casa, papel) in ocupadas_papel:
                    continue
                if papel == "editor" and (casa, t.get("video_pasta")) in bloqueando_editor:
                    continue

                papel_info = catalogo.get("funcionarios", {}).get(papel, {})
                pref = t.get("motor") or papel_info.get("motor") or cfg.get("motores", {}).get("padrao", "opencode")
                motor = energia.escolher_motor_disponivel(pref, cfg)
                ok, motivo = energia.pode_executar(motor, float(papel_info.get("max_usd", 2.0)), cfg)
                if not ok:
                    if t.get("estado") != "esperando_energia":
                        t["estado"] = "esperando_energia"
                        t["resumo"] = motivo
                    continue
                t["estado"] = "fazendo"
                t["inicio"] = now_iso()
                ocupadas_papel.add((casa, papel))
                selecionadas.append(dict(t))
            return data

        update_json(FILA_PATH, {"tarefas": []}, _pick)
        if not selecionadas:
            return []

        for t in selecionadas:
            atualizar_casa_apos_tarefa(t.get("casa", ""), t["papel"], "fazendo")

        resultados: list[dict[str, Any]] = []
        with ThreadPoolExecutor(max_workers=len(selecionadas)) as pool:
            for res in pool.map(processar_tarefa, selecionadas):
                resultados.append(res)
        return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description="Operário de tarefas da Vila dos Canais")
    parser.add_argument("--once", action="store_true", help="Executa um ciclo e encerra")
    parser.add_argument("--loop", action="store_true", help="Mantém o operário rodando continuamente")
    args = parser.parse_args()

    mgr = OperarioManager()
    if args.once:
        res = mgr.rodar_ciclo()
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return
    if args.loop:
        mgr.ligar()
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            mgr.desligar()
        return
    parser.print_help()


if __name__ == "__main__":
    main()

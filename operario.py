"""Operário da Vila dos Canais: fila paralela, progresso ao vivo, cancelamento, pipeline híbrido e loop do Auditor."""
from __future__ import annotations

import argparse
import json
import os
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
import entrega
import pipeline_hibrido
import pesquisador
from storage import (
    BASE_DIR,
    CANAIS_DIR,
    CORREIO_DIR,
    DADOS_DIR,
    FUNCIONARIOS_DIR,
    MEMORIA_DIR,
    RELATORIOS_DIR,
    ambiente_seguro_agente,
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

_PROC_LOCK = threading.Lock()
_ACTIVE_PROCS: dict[str, subprocess.Popen[str]] = {}
_CANCELLED_IDS: set[str] = set()
_QUEUE_LOCK_PATH = DADOS_DIR / "operario.lock"


def resolve_cli(name: str) -> list[str] | None:
    """Resolve um executável CLI no Windows/POSIX retornando o prefixo de argv."""
    return pipeline_hibrido.resolve_cli_prefix(name)


def detectar_ferramentas() -> dict[str, Any]:
    """Detecta CLIs e componentes locais sem acessar credenciais."""
    return {
        "python": sys.version.split()[0],
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "ffprobe": bool(shutil.which("ffprobe")),
        "yt_dlp": bool(resolve_cli("yt-dlp")),
        "node": bool(shutil.which("node")),
        "opencode": bool(resolve_cli("opencode")),
        "codex": bool(resolve_cli("codex")),
        "claude": bool(resolve_cli("claude")),
        "video_kit": (BASE_DIR / "skills" / "Video-Cinematografico" / "ferramentas" / "montar.py").exists(),
    }


def _append_live_log(tid: str, line: str) -> None:
    TAREFAS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = TAREFAS_DIR / f"{tid}.live.log"
    ts = time.strftime("%H:%M:%S")
    with log_path.open("a", encoding="utf-8", errors="replace") as fh:
        fh.write(f"[{ts}] {line.rstrip()}\n")


def _is_cancelled(tid: str) -> bool:
    with _PROC_LOCK:
        return tid in _CANCELLED_IDS


def _kill_process_tree(proc: subprocess.Popen[str]) -> None:
    """Encerra o processo e todos os filhos (ffmpeg/yt-dlp) sem deixar órfãos."""
    if proc.poll() is not None:
        return
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                creationflags=CREATE_NO_WINDOW,
                timeout=15,
            )
        else:
            proc.terminate()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def _pid_vivo(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        if sys.platform == "win32":
            out = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                capture_output=True,
                text=True,
                creationflags=CREATE_NO_WINDOW,
                timeout=10,
            ).stdout
            return str(pid) in out
        os.kill(pid, 0)
        return True
    except Exception:
        return False


def _acquire_queue_lock() -> bool:
    """Garante um único dono da fila entre processos. Retorna False se outro está ativo."""
    _QUEUE_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(str(_QUEUE_LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()}:{time.time()}".encode("ascii", errors="ignore"))
            os.close(fd)
            return True
        except FileExistsError:
            try:
                dono = int(_QUEUE_LOCK_PATH.read_text(encoding="utf-8").split(":")[0])
            except Exception:
                dono = 0
            if dono == os.getpid():
                return False
            if not dono and _QUEUE_LOCK_PATH.exists() and time.time() - _QUEUE_LOCK_PATH.stat().st_mtime < 5:
                return False  # Outro processo ainda pode estar escrevendo o PID.
            if dono and _pid_vivo(dono):
                return False
            try:
                _QUEUE_LOCK_PATH.unlink(missing_ok=True)
            except OSError:
                return False
    return False


def _release_queue_lock() -> None:
    try:
        dono = int(_QUEUE_LOCK_PATH.read_text(encoding="utf-8").split(":")[0])
        if dono == os.getpid():
            _QUEUE_LOCK_PATH.unlink(missing_ok=True)
    except Exception:
        pass


def _queue_lock_held_by_other() -> bool:
    """True quando outro processo vivo é o dono da fila."""
    try:
        dono = int(_QUEUE_LOCK_PATH.read_text(encoding="utf-8").split(":")[0])
    except Exception:
        return False
    return dono != os.getpid() and _pid_vivo(dono)


def cancelar_tarefa(tid: str) -> dict[str, Any]:
    """Cancela uma tarefa na fila ou interrompe o subprocesso ativo imediatamente."""
    encontrou = False

    def _mut(data: dict[str, Any]) -> dict[str, Any]:
        nonlocal encontrou
        for t in data.get("tarefas", []):
            if t.get("id") == tid and t.get("estado") in ("fila", "fazendo", "esperando_energia", "aguardando_aprovacao", "parcial"):
                encontrou = True
                t["estado"] = "cancelada"
                t["fim"] = now_iso()
                t["resumo"] = "Tarefa cancelada pelo usuário."
        return data

    update_json(FILA_PATH, {"tarefas": []}, _mut)
    if encontrou:
        with _PROC_LOCK:
            proc = _ACTIVE_PROCS.get(tid)
            if proc and proc.poll() is None:
                _CANCELLED_IDS.add(tid)
                _kill_process_tree(proc)
        _append_live_log(tid, "Tarefa cancelada pelo usuário.")
        append_mensagem(f"Tarefa {tid} cancelada.", tipo="aviso")
    return {"ok": encontrou, "id": tid, "estado": "cancelada" if encontrou else "nao_encontrada"}


def cancelar_tarefas_da_casa(slug: str) -> list[str]:
    """Cancela todas as tarefas ativas ou pendentes de uma casa (usado pelo Demolidor)."""
    canceladas: list[str] = []

    def _mut(data: dict[str, Any]) -> dict[str, Any]:
        for t in data.get("tarefas", []):
            if t.get("casa") == slug and t.get("estado") in ("fila", "fazendo", "esperando_energia", "aguardando_aprovacao", "parcial"):
                t["estado"] = "cancelada"
                t["fim"] = now_iso()
                t["resumo"] = "Casa arquivada pelo Demolidor."
                canceladas.append(t["id"])
        return data

    update_json(FILA_PATH, {"tarefas": []}, _mut)
    for tid in canceladas:
        with _PROC_LOCK:
            proc = _ACTIVE_PROCS.get(tid)
            if proc and proc.poll() is None:
                _CANCELLED_IDS.add(tid)
                _kill_process_tree(proc)
    return canceladas


PAPEIS_QUE_RESERVAM_VIDEO = {"pauteiro", "roteirista"}
PAPEIS_QUE_REUSAM_VIDEO = {"narrador", "designer", "editor", "auditor", "carteiro", "shorteiro", "organizador"}


def _ultima_video_pasta_existente(casa: dict[str, Any]) -> Path | None:
    """Retorna a última pasta de vídeo já criada no mês atual (sem criar uma nova)."""
    base_canal = BASE_DIR / casa.get("pasta", f"canais/{casa['slug']}")
    mes_dir = base_canal / time.strftime("%Y-%m")
    if not mes_dir.exists():
        return None
    pastas = sorted((p for p in mes_dir.iterdir() if p.is_dir() and p.name.isdigit()), key=lambda p: int(p.name))
    return pastas[-1] if pastas else None


def _carregar_catalogo() -> dict[str, Any]:
    return read_json(CATALOGO_PATH, {"funcionarios": {}, "modelos": {}, "fluxo_video": []})


def _buscar_casa(slug: str) -> dict[str, Any] | None:
    vila = read_json(VILA_PATH, {"casas": []})
    for c in vila.get("casas", []):
        if c.get("slug") == slug:
            return c
    return None


def _proximo_video_pasta(casa: dict[str, Any]) -> Path:
    """Reserva a próxima pasta de vídeo do mês (001, 002, ...) sem sobrescrever a anterior."""
    base_canal = BASE_DIR / casa.get("pasta", f"canais/{casa['slug']}")
    mes = time.strftime("%Y-%m")
    mes_dir = base_canal / mes
    mes_dir.mkdir(parents=True, exist_ok=True)

    numeros = [int(p.name) for p in mes_dir.iterdir() if p.is_dir() and p.name.isdigit()]
    ultimo_mes = str(casa.get("ultimo_video_mes") or "").strip()
    try:
        # Só herda ultimo_video se pertencer ao mês atual (ou se legado sem ultimo_video_mes).
        ultimo = int(str(casa.get("ultimo_video") or "0")) if (not ultimo_mes or ultimo_mes == mes) else 0
    except ValueError:
        ultimo = 0
    proximo = max([ultimo, *numeros]) + 1
    pasta = mes_dir / f"{proximo:03d}"
    for sub in ("01-Roteiro", "02-Audio", "03-Postar", "04-Material"):
        (pasta / sub).mkdir(parents=True, exist_ok=True)

    casa["ultimo_video"] = f"{proximo:03d}"
    casa["ultimo_video_mes"] = mes
    slug = casa.get("slug")
    if slug:
        def _registrar(data: dict[str, Any]) -> dict[str, Any]:
            for c in data.get("casas", []):
                if c.get("slug") == slug:
                    c["ultimo_video"] = f"{proximo:03d}"
                    c["ultimo_video_mes"] = mes
            return data

        update_json(VILA_PATH, {"casas": []}, _registrar)
    return pasta


def _policy_for_role(
    papel: str,
    casa: dict[str, Any] | None,
    catalogo: dict[str, Any] | None = None,
    cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Define sandbox, diretórios permitidos e allowlist de ferramentas por papel (P0-7)."""
    cat = catalogo if catalogo is not None else _carregar_catalogo()
    papel_info = cat.get("funcionarios", {}).get(papel, {})
    ferramentas = list(papel_info.get("ferramentas") or ["Read", "Grep", "Glob"])
    ferramentas_set = {f.strip().lower() for f in ferramentas}

    casa_slug = (casa or {}).get("slug", "")
    if papel == "estrategista" and casa_slug:
        cwd = MEMORIA_DIR / casa_slug
        add_dirs: list[Path] = []
        codex_sandbox = "read-only"
    elif casa_slug:
        cwd = BASE_DIR / casa.get("pasta", f"canais/{casa_slug}")
        add_dirs = [MEMORIA_DIR / casa_slug]
        if papel == "carteiro":
            add_dirs.append(CORREIO_DIR / casa_slug)
        codex_sandbox = "workspace-write"
    else:
        cwd = RELATORIOS_DIR
        add_dirs = [MEMORIA_DIR] if papel in ("bibliotecario", "pedreiro") else []
        codex_sandbox = "workspace-write"

    # Override de sandbox vindo do config (nunca permite danger-full-access)
    if cfg and codex_sandbox != "read-only":
        req_sb = str(cfg.get("motores", {}).get("disponiveis", {}).get("codex", {}).get("sandbox", "workspace-write"))
        if req_sb in ("read-only", "workspace-write"):
            codex_sandbox = req_sb

    cwd.mkdir(parents=True, exist_ok=True)
    for d in add_dirs:
        d.mkdir(parents=True, exist_ok=True)

    # Regras de permissão OpenCode (mesmo com --auto, o que está em "deny" nunca é aprovado)
    pode_edit = ("write" in ferramentas_set or "edit" in ferramentas_set) and codex_sandbox != "read-only"
    pode_bash = "bash" in ferramentas_set and codex_sandbox != "read-only"
    pode_web = ("webfetch" in ferramentas_set or "websearch" in ferramentas_set)

    opencode_perm: dict[str, Any] = {
        "external_directory": "deny",
        "read": {
            "*": "allow",
            "*.env": "deny",
            "*.env.*": "deny",
            "**/.env": "deny",
            "**/.env.*": "deny",
            "*.env.example": "allow",
            "**/.env.example": "allow",
            "*.env.exemplo": "allow",
            "**/.env.exemplo": "allow",
        },
        "edit": (
            {
                "*": "allow",
                "*.env": "deny",
                "*.env.*": "deny",
                "**/.env": "deny",
                "**/.env.*": "deny",
                "vila.py": "deny",
                "operario.py": "deny",
                "energia.py": "deny",
                "entrega.py": "deny",
                "storage.py": "deny",
                "pesquisador.py": "deny",
                "pipeline_hibrido.py": "deny",
                "lixeira.py": "deny",
                "doctor.py": "deny",
                "opencode.json": "deny",
                "config.json": "deny",
                "app/**": "deny",
                "dados/**": "deny",
            }
            if pode_edit
            else "deny"
        ),
        "bash": (
            {
                "*": "allow",
                "* .env*": "deny",
                "*.env*": "deny",
                "*rm -rf*": "deny",
                "*Remove-Item*-Recurse*": "deny",
                "*del /s*": "deny",
                "*rmdir /s*": "deny",
            }
            if pode_bash
            else "deny"
        ),
        "webfetch": "allow" if pode_web else "deny",
        "websearch": "allow" if pode_web else "deny",
    }

    disallowed_claude: list[str] = []
    if not pode_bash:
        disallowed_claude.append("Bash")
    if not pode_edit:
        disallowed_claude.extend(["Write", "Edit"])
    if not pode_web:
        disallowed_claude.extend(["WebFetch", "WebSearch"])

    return {
        "papel": papel,
        "cwd": cwd,
        "add_dirs": add_dirs,
        "codex_sandbox": codex_sandbox,
        "ferramentas": ferramentas,
        "opencode_config_json": json.dumps({"permission": opencode_perm}, ensure_ascii=False),
        "claude_allowed_tools": [f for f in ferramentas if f not in disallowed_claude],
        "claude_disallowed_tools": disallowed_claude,
    }


def montar_prompt(tarefa: dict[str, Any], casa: dict[str, Any] | None) -> tuple[Path, str]:
    """Monta prompt completo com papel, regras comuns, memória, outliers yt-dlp e contexto."""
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
        extras.append(f"- Nicho: {casa.get('nicho')} | Idioma: {casa.get('idioma')} | Público: {casa.get('publico')} | Formato: {casa.get('formato')}")
        if papel == "pauteiro":
            refs = "\n".join(f"  - {r}" for r in (casa.get("referencias") or []))
            extras.append(f"- Prompt do Pauteiro: {casa.get('prompt_pauteiro', '')}")
            extras.append(f"- Canais de referência:\n{refs or '  (nenhum cadastrado)'}")
            out_json = DADOS_DIR / "analise" / casa_slug / "outliers_referencias.json"
            if out_json.exists():
                od = read_json(out_json, {})
                top = od.get("top_outliers", [])[:10]
                atuais = {pesquisador.normalizar_url_canal(r) for r in casa.get("referencias", [])}
                if top and set(od.get("referencias", [])) == atuais:
                    extras.append("- Top Outliers coletados via yt-dlp (dados reais):")
                    for item in top:
                        extras.append(f"  * [{item.get('outlier_score')}x | {item.get('views')} views] {item.get('titulo')} ({item.get('canal')}) {item.get('url')}")
        elif papel == "narrador":
            extras.append(f"- Motor de voz: {casa.get('tts_motor', 'edge-tts')} | Voz: {casa.get('tts_voz', 'pt-BR-AntonioNeural')}")
        elif papel == "auditor":
            extras.append(f"- Regras do Auditor: {json.dumps(casa.get('auditor_regras', {}), ensure_ascii=False)}")
            extras.append("- Inclua `nota: <0.0 a 10.0>` e `devolver_para: <editor|narrador|roteirista|designer>` no bloco RELATORIO VILA se a nota for menor que a nota mínima.")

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
            *(['temas: [{"titulo":"Título","gancho":"Gancho","duracao":"9 min","forca":4}]'] if papel == "pauteiro" else []),
            "nota: <opcional 0 a 10, para o Auditor>",
            "devolver_para: <opcional: editor|narrador|roteirista|designer>",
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
    """Extrai o ÚLTIMO bloco estruturado === RELATORIO VILA === ... === FIM === (incluindo nota e devolver_para)."""
    matches = list(re.finditer(r"===\s*RELATORIO VILA\s*===(.*?)===\s*FIM\s*===", texto, re.DOTALL | re.IGNORECASE))
    if not matches:
        resumo = texto.strip().splitlines()[-1][:280] if texto.strip() else "Saída sem bloco RELATORIO VILA."
        return {
            "encontrado": False,
            "status": "parcial",
            "resumo": resumo,
            "arquivos": [],
            "proximo": "nenhum",
            "pergunta": "",
            "nota": None,
            "devolver_para": "",
        }
    block = matches[-1].group(1)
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

    nota_val: float | None = None
    nota_str = fields.get("nota", "")
    if nota_str:
        nm = re.fullmatch(r"(\d+(?:[.,]\d+)?)(?:\s*/\s*10)?", nota_str)
        if nm:
            nota_val = float(nm.group(1).replace(",", "."))

    temas = []
    if "temas" in fields:
        try:
            candidatos = json.loads(fields["temas"])
            if isinstance(candidatos, list):
                for tm in candidatos[:30]:
                    if not isinstance(tm, dict) or not isinstance(tm.get("titulo"), str) or not tm["titulo"].strip():
                        continue
                    temas.append({
                        "titulo": tm["titulo"].strip(), "gancho": str(tm.get("gancho", "")),
                        "duracao": str(tm.get("duracao", "")),
                        "forca": tm.get("forca") if tm.get("forca") in range(1, 6) else 3,
                    })
        except json.JSONDecodeError:
            pass
    return {
        "encontrado": True,
        "temas": temas,
        "status": status,
        "resumo": fields.get("resumo", "Tarefa concluída."),
        "arquivos": arquivos,
        "proximo": fields.get("proximo", "nenhum").lower(),
        "pergunta": fields.get("pergunta", ""),
        "nota": nota_val,
        "devolver_para": fields.get("devolver_para", "").lower().strip(),
    }


def _run_streaming_proc(
    tid: str,
    cmd: list[str],
    cwd: Path,
    stdin_text: str | None = None,
    timeout: int = 900,
    env: dict[str, str] | None = None,
) -> tuple[int, str]:
    """Executa subprocesso com log incremental, watchdog de tempo, env isolado e kill da árvore."""
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        env=env,
        stdin=subprocess.PIPE if stdin_text is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=CREATE_NO_WINDOW,
    )
    with _PROC_LOCK:
        _ACTIVE_PROCS[tid] = proc

    expirou = threading.Event()

    def _watchdog() -> None:
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            expirou.set()
            _append_live_log(tid, f"Tempo limite de {timeout}s atingido; encerrando processos filhos.")
            _kill_process_tree(proc)

    watchdog = threading.Thread(target=_watchdog, name=f"watchdog-{tid}", daemon=True)
    watchdog.start()

    lines: list[str] = []
    try:
        if stdin_text is not None and proc.stdin:
            proc.stdin.write(stdin_text)
            proc.stdin.close()
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.append(line)
            if line.strip():
                _append_live_log(tid, line.strip()[:300])
            if _is_cancelled(tid):
                _kill_process_tree(proc)
                break
            if expirou.is_set():
                break
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            _kill_process_tree(proc)
    finally:
        with _PROC_LOCK:
            _ACTIVE_PROCS.pop(tid, None)
    watchdog.join(timeout=0.2)
    return int(proc.returncode or 0), "".join(lines)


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


def executar_opencode(
    prompt_file: Path,
    cwd: Path,
    modelo: str = "",
    tid: str = "op",
    papel: str = "",
    opencode_config: str = "",
) -> tuple[int, str, float]:
    prefix = resolve_cli("opencode")
    if not prefix:
        return 127, "CLI `opencode` não encontrado no PATH.", 0.0
    cfg_json = opencode_config or _policy_for_role(papel or "pauteiro", None)["opencode_config_json"]
    cmd = prefix + ["run", "--format", "json", "--auto", "--archived", "-f", str(prompt_file)]
    if modelo:
        cmd.extend(["-m", modelo])
    cmd.append("Leia o arquivo anexado com todas as regras e execute a tarefa. Finalize com o bloco === RELATORIO VILA === ... === FIM ===.")
    env = ambiente_seguro_agente(papel, {"OPENCODE_CONFIG_CONTENT": cfg_json})
    code, raw = _run_streaming_proc(tid, cmd, cwd, env=env)
    return code, (_extract_opencode_text(raw) or raw), 0.0


def executar_codex(
    prompt_body: str,
    cwd: Path,
    out_file: Path,
    modelo: str = "",
    sandbox: str = "workspace-write",
    tid: str = "cx",
    papel: str = "",
    extra_dirs: list[Path] | None = None,
) -> tuple[int, str, float]:
    prefix = resolve_cli("codex")
    if not prefix:
        return 127, "CLI `codex` não encontrado no PATH.", 0.0
    safe_sandbox = sandbox if sandbox in ("read-only", "workspace-write") else "workspace-write"
    cmd = prefix + [
        "exec",
        "--skip-git-repo-check",
        "--ephemeral",
        "-C",
        str(cwd),
        "-s",
        safe_sandbox,
        "-o",
        str(out_file),
    ]
    for d in (extra_dirs or []):
        # Nunca conceder escrita na raiz inteira do projeto (onde ficam engine e eventuais segredos)
        try:
            if d.resolve() == BASE_DIR.resolve():
                continue
        except OSError:
            continue
        cmd.extend(["--add-dir", str(d)])
    if modelo:
        cmd.extend(["-m", modelo])
    cmd.append("-")
    env = ambiente_seguro_agente(papel)
    code, raw = _run_streaming_proc(tid, cmd, cwd, stdin_text=prompt_body, env=env)
    final_msg = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    return code, (final_msg or raw), 0.0


def executar_claude(
    prompt_file: Path,
    cwd: Path,
    modelo: str = "",
    max_usd: float = 3.0,
    tid: str = "cl",
    papel: str = "",
    allowed_tools: list[str] | None = None,
    disallowed_tools: list[str] | None = None,
) -> tuple[int, str, float]:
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
    if allowed_tools:
        cmd.extend(["--allowedTools", ",".join(allowed_tools)])
    if disallowed_tools:
        cmd.extend(["--disallowedTools", ",".join(disallowed_tools)])
    if modelo:
        cmd.extend(["--model", modelo])
    env = ambiente_seguro_agente(papel)
    code, raw = _run_streaming_proc(tid, cmd, cwd, env=env)
    custo = 0.0
    texts: list[str] = []
    for line in raw.splitlines():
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
    return code, ("\n".join(texts).strip() or raw), custo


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
    """Executa simulação realista gravando progresso ao vivo no .live.log."""
    tid = tarefa["id"]
    papel = tarefa["papel"]
    _append_live_log(tid, f"Iniciando simulação de {papel}...")
    time.sleep(0.35)
    if _is_cancelled(tid):
        return 1, "Cancelado.", 0.0
    _append_live_log(tid, "Lendo memória da casa e gerando artefatos...")
    time.sleep(0.35)
    if _is_cancelled(tid):
        return 1, "Cancelado.", 0.0

    casa_slug = tarefa.get("casa") or "geral"
    canal_dir = BASE_DIR / (casa.get("pasta", f"canais/{casa_slug}") if casa else f"canais/{casa_slug}")
    if tarefa.get("video_pasta"):
        video_pasta = BASE_DIR / tarefa["video_pasta"]
    elif casa:
        video_pasta = _proximo_video_pasta(casa)
    else:
        video_pasta = BASE_DIR / f"canais/{casa_slug}/{time.strftime('%Y-%m')}/001"
    for sub in ("01-Roteiro", "02-Audio", "03-Postar", "04-Material"):
        (video_pasta / sub).mkdir(parents=True, exist_ok=True)

    aprov_cfg = read_json(CONFIG_PATH, {}).get("aprovacoes", {})
    auto_casa = bool(casa and casa.get("automatico"))
    arquivos: list[str] = []
    status = "feito"
    proximo = "nenhum"
    resumo = f"[Simulação] {papel} concluiu sua etapa."
    pergunta = ""
    nota_line = ""
    devolver_line = ""

    if papel == "pauteiro":
        nicho = (casa or {}).get("nicho", "Curiosidades")
        temas = [
            {"id": f"t-{int(time.time())}-1", "titulo": f"O Segredo Oculto de {nicho} que Quase Ninguém Nota", "gancho": "Nos primeiros 15 segundos revelamos o erro que mudou a história.", "duracao": "10 min", "forca": 5},
            {"id": f"t-{int(time.time())}-2", "titulo": f"Por que Todos Acreditavam Nessa Versão de {nicho}?", "gancho": "Documentos descobertos décadas depois provam o oposto.", "duracao": "9 min", "forca": 4},
            {"id": f"t-{int(time.time())}-3", "titulo": f"O Caso Esquecido que Mudou Tudo em {nicho}", "gancho": "Uma decisão tomada em silêncio alterou o rumo de toda uma era.", "duracao": "11 min", "forca": 5},
            {"id": f"t-{int(time.time())}-4", "titulo": f"3 Pistas Reais que Ninguém Ligou Até Hoje ({nicho})", "gancho": "Quando colocadas lado a lado, as datas não batem.", "duracao": "8 min", "forca": 4},
            {"id": f"t-{int(time.time())}-5", "titulo": f"O Experimento Proibido Ligado a {nicho}", "gancho": "Por que os registros sumiram logo após o primeiro teste?", "duracao": "12 min", "forca": 4},
        ]
        out = video_pasta / "01-Roteiro" / "pautas_sugeridas.md"
        out.write_text("# Pautas Geradas (Simulação)\n" + "\n".join(f"{i+1}. {t['titulo']}" for i, t in enumerate(temas)), encoding="utf-8")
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
        status = "aguardando_aprovacao" if aprov_cfg.get("texto_capa", True) and not tarefa.get("finalizar_capa") else "feito"
        proximo = "nenhum"
        resumo = "3 opções de texto e layout de thumbnail preparadas pelo Designer (Codex)."
        pergunta = "" if status == "feito" else "Escolha o texto da thumbnail."
    elif papel == "auditor":
        nota_sim = 6.5 if "[FORCAR_NOTA_BAIXA]" in tarefa.get("instrucao", "") else 9.2
        aud = video_pasta / "03-Postar" / "auditoria.md"
        aud.write_text(f"# Auditoria — Nota {nota_sim}/10\n- Gancho e ritmo conferidos.\n", encoding="utf-8")
        arquivos = [str(aud.relative_to(BASE_DIR))]
        status = "aguardando_aprovacao" if aprov_cfg.get("entrega", True) else "feito"
        proximo = "carteiro"
        nota_line = f"nota: {nota_sim}"
        devolver_line = "devolver_para: editor" if nota_sim < 8.0 else ""
        resumo = f"Auditoria concluída com nota {nota_sim}/10."
        pergunta = "" if status == "feito" else "Liberar entrega para o Carteiro?"
    elif papel == "carteiro":
        pkg_dir = CORREIO_DIR / casa_slug / f"sim-{video_pasta.parent.name}-{video_pasta.name}"
        pkg_dir.mkdir(parents=True, exist_ok=True)
        pkg = pkg_dir / "PACOTE.md"
        pkg.write_text(
            f"# Simulação sem vídeo — {casa_slug} ({video_pasta.name})\n\n"
            "- **Título:** O Segredo Oculto que Quase Ninguém Nota\n"
            "- **Descrição:** Documentário produzido na Vila dos Canais.\n"
            "- **Tags:** historia, curiosidades, documentario\n"
            "- **Pasta origem:** `" + str(video_pasta.relative_to(BASE_DIR)) + "`\n",
            encoding="utf-8",
        )
        arquivos = [str(pkg.relative_to(BASE_DIR))]
        proximo = "nenhum"
        resumo = f"Simulação concluída no Correio ({pkg_dir.name}). Nenhum MP4 foi gerado."
    elif papel == "organizador":
        org = video_pasta / "03-Postar" / "plano_publicacao.md"
        org.write_text("# Plano de Publicação (Organizador)\n- Agendamento, playlist, comentário fixado e comunidade prontos.\n", encoding="utf-8")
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

    _append_live_log(tid, f"Etapa finalizada: {resumo}")
    block = [
        f"Simulação concluída para {papel} em {canal_dir.name}.",
        "",
        "=== RELATORIO VILA ===",
        f"status: {status}",
    ]
    if nota_line:
        block.append(nota_line)
    if papel == "pauteiro":
        block.append("temas: " + json.dumps(temas, ensure_ascii=False))
    if devolver_line:
        block.append(devolver_line)
    block.extend(
        [
            f"resumo: {resumo}",
            f"arquivos: {';'.join(arquivos)}",
            f"proximo: {proximo}",
            f"pergunta: {pergunta}",
            "=== FIM ===",
        ]
    )
    return 0, "\n".join(block), 0.0


def atualizar_casa_apos_tarefa(casa_slug: str, papel: str, estado: str) -> None:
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
    tentativa_auditoria: int = 0,
    finalizar_capa: bool = False,
    retomar_auditoria: bool = False,
) -> dict[str, Any]:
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
            if papel in PAPEIS_QUE_RESERVAM_VIDEO:
                vp = str(_proximo_video_pasta(casa_obj).relative_to(BASE_DIR))
            elif papel in PAPEIS_QUE_REUSAM_VIDEO:
                existente = _ultima_video_pasta_existente(casa_obj)
                if existente is not None:
                    vp = str(existente.relative_to(BASE_DIR))
                else:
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
            "tentativa_auditoria": int(tentativa_auditoria),
            "finalizar_capa": finalizar_capa,
            "retomar_auditoria": retomar_auditoria,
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
    catalogo = _carregar_catalogo()
    casa_slug = tarefa.get("casa", "")
    papel = tarefa["papel"]
    vp = tarefa.get("video_pasta")
    tent = int(tarefa.get("tentativa_auditoria", 0))
    prox = (prox or "").strip().lower()

    if papel == "pauteiro" and casa_slug and tarefa.get("tema_auto"):
        tema = tarefa["tema_auto"]
        enfileirar_tarefa(casa_slug, "roteirista", f"Escrever roteiro sobre {tema['titulo']}. Gancho: {tema['gancho']}",
                          pai=tarefa["id"], video_pasta=vp, tentativa_auditoria=tent)
        return

    if papel == "roteirista" and casa_slug:
        if prox in ("dono", "nenhum"):
            return
        if prox in ("narrador", "", "roteirista"):
            enfileirar_tarefa(casa_slug, "narrador", f"Narrar roteiro aprovado ({tarefa['id']}).", pai=tarefa["id"], video_pasta=vp, tentativa_auditoria=tent)
            enfileirar_tarefa(casa_slug, "designer", f"Criar thumbnail para o roteiro ({tarefa['id']}).", pai=tarefa["id"], video_pasta=vp, tentativa_auditoria=tent)
            return
        if prox == "designer":
            enfileirar_tarefa(casa_slug, "designer", f"Criar thumbnail para o roteiro ({tarefa['id']}).", pai=tarefa["id"], video_pasta=vp, tentativa_auditoria=tent)
            return

    if prox in catalogo.get("funcionarios", {}):
        enfileirar_tarefa(
            casa=casa_slug,
            papel=prox,
            instrucao=f"Continuar produção após {papel} ({tarefa['id']}).",
            pai=tarefa["id"],
            video_pasta=vp,
            tentativa_auditoria=tent,
        )


def _processar_com_seguranca(tarefa: dict[str, Any]) -> dict[str, Any]:
    """Garante que uma exceção inesperada não deixe a tarefa presa em 'fazendo'."""
    tid = tarefa.get("id", "")
    try:
        return processar_tarefa(tarefa)
    except Exception as exc:
        _append_live_log(tid, f"Erro inesperado: {exc}")

        def _falhar(data: dict[str, Any]) -> dict[str, Any]:
            for t in data.get("tarefas", []):
                if t.get("id") == tid:
                    t["estado"] = "falhou"
                    t["fim"] = now_iso()
                    t["resumo"] = f"Erro inesperado: {exc}"[:300]
            return data

        update_json(FILA_PATH, {"tarefas": []}, _falhar)
        append_mensagem(f"Falha inesperada em {tid}: {exc}", tipo="erro", casa=tarefa.get("casa", ""), papel=tarefa.get("papel", ""))
        return {"id": tid, "estado": "falhou", "resumo": f"Erro inesperado: {exc}"}


def processar_tarefa(tarefa: dict[str, Any]) -> dict[str, Any]:
    """Executa tarefa, suporta modo híbrido Python, cancelamento e loop automático do Auditor."""
    tid = tarefa["id"]
    def cancelada() -> bool:
        return _is_cancelled(tid) or any(t["id"] == tid and t["estado"] == "cancelada"
                                         for t in read_json(FILA_PATH, {}).get("tarefas", []))

    if cancelada():
        return {"id": tid, "estado": "cancelada", "resumo": "Cancelada antes de iniciar."}

    cfg = read_json(CONFIG_PATH, {})
    catalogo = _carregar_catalogo()
    papel = tarefa["papel"]
    papel_info = catalogo.get("funcionarios", {}).get(papel, {})
    casa_slug = tarefa.get("casa", "")
    casa = _buscar_casa(casa_slug) if casa_slug else None
    modo = cfg.get("motores", {}).get("modo_execucao", "simulacao")
    hibrido = bool(cfg.get("pipeline_hibrido", True))
    # Tarefas antigas ou papéis de vídeo sem pasta recebem pasta apropriada antes de montar o prompt.
    if casa and not tarefa.get("video_pasta"):
        if papel in PAPEIS_QUE_RESERVAM_VIDEO:
            tarefa["video_pasta"] = str(_proximo_video_pasta(casa).relative_to(BASE_DIR))
        elif papel in PAPEIS_QUE_REUSAM_VIDEO:
            existente = _ultima_video_pasta_existente(casa)
            tarefa["video_pasta"] = str((existente or _proximo_video_pasta(casa)).relative_to(BASE_DIR))
    preferido = tarefa.get("motor") or papel_info.get("motor") or cfg.get("motores", {}).get("padrao", "opencode")
    motor = energia.escolher_motor_disponivel(preferido, cfg)

    policy = _policy_for_role(papel, casa, catalogo, cfg)
    cwd = policy["cwd"]
    prompt_file, prompt_body = montar_prompt(tarefa, casa)
    out_file = TAREFAS_DIR / f"{tid}_out.txt"

    _append_live_log(tid, f"Iniciando {papel} (modo={modo}, motor={motor}, sandbox={policy['codex_sandbox']})...")

    if modo == "simulacao":
        code, raw_text, custo = executar_simulacao(tarefa, casa)
        motor_usado = f"{motor} (simulação)"
    elif papel == "carteiro":
        motor_usado, custo = "hibrido_python (correio)", 0.0
        try:
            pai = next((t for t in read_json(FILA_PATH, {}).get("tarefas", []) if t["id"] == tarefa.get("pai")), {})
            if (not casa or pai.get("papel") != "auditor" or pai.get("estado") != "feito"
                    or pai.get("casa") != casa_slug or pai.get("video_pasta") != tarefa.get("video_pasta")
                    or pai.get("nota") is None or pai.get("proximo") != "carteiro"
                    or "simulação" in pai.get("motor_usado", "")):
                raise ValueError("O Carteiro exige auditoria real aprovada para o mesmo vídeo.")
            destino = entrega.empacotar(BASE_DIR / tarefa["video_pasta"], CORREIO_DIR / casa_slug)
            _incrementar_entregas(casa_slug)
            code = 0
            raw_text = ("=== RELATORIO VILA ===\nstatus: feito\n"
                        f"resumo: Pacote validado e entregue em {destino.name}.\n"
                        f"arquivos: {destino.relative_to(BASE_DIR) / 'final.mp4'}\nproximo: nenhum\n=== FIM ===")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            code, raw_text = 1, f"Entrega bloqueada: {exc}"
    elif hibrido and papel == "narrador" and casa and (casa.get("tts_motor") or "edge-tts").lower() in ("edge", "edge-tts"):
        _append_live_log(tid, "Executando Pipeline Híbrido (Edge TTS local, 0 tokens)...")
        vp = BASE_DIR / tarefa["video_pasta"] if tarefa.get("video_pasta") else (_proximo_video_pasta(casa) if casa else BASE_DIR / f"canais/{casa_slug}/{time.strftime('%Y-%m')}/001")
        hres = pipeline_hibrido.narrar_roteiro_hibrido(vp, casa.get("tts_motor", "edge-tts"), casa.get("tts_voz", "pt-BR-AntonioNeural"))
        if hres["ok"]:
            code, custo, motor_usado = 0, 0.0, "hibrido_python (edge-tts)"
            raw_text = (
                "=== RELATORIO VILA ===\n"
                "status: feito\n"
                f"resumo: {hres['resumo']}\n"
                f"arquivos: {';'.join(hres['arquivos'])}\n"
                "proximo: editor\n"
                "pergunta: \n"
                "=== FIM ==="
            )
        else:
            code, custo, motor_usado = 1, 0.0, "hibrido_python (edge-tts)"
            raw_text = f"Erro no pipeline híbrido: {hres.get('erro')}"
    else:
        motores_cfg = cfg.get("motores", {}).get("disponiveis", {})
        m_cfg = motores_cfg.get(motor, {})
        modelo = m_cfg.get("modelo") or catalogo.get("modelos", {}).get(motor, {}).get(papel_info.get("modelo", "producao"), "")
        if motor == "opencode":
            code, raw_text, custo = executar_opencode(
                prompt_file,
                cwd,
                modelo=modelo,
                tid=tid,
                papel=papel,
                opencode_config=policy["opencode_config_json"],
            )
        elif motor == "codex":
            code, raw_text, custo = executar_codex(
                prompt_body,
                cwd,
                out_file,
                modelo=modelo,
                sandbox=policy["codex_sandbox"],
                tid=tid,
                papel=papel,
                extra_dirs=policy["add_dirs"],
            )
        elif motor == "claude":
            code, raw_text, custo = executar_claude(
                prompt_file,
                cwd,
                modelo=modelo,
                max_usd=float(papel_info.get("max_usd", 3.0)),
                tid=tid,
                papel=papel,
                allowed_tools=policy["claude_allowed_tools"],
                disallowed_tools=policy["claude_disallowed_tools"],
            )
        else:
            code, raw_text, custo = 1, f"Motor desconhecido: {motor}", 0.0
        motor_usado = motor

        if not _is_cancelled(tid) and code != 0 and LIMIT_PATTERNS.search(raw_text or "") and papel_info.get("reserva"):
            reserva = papel_info.get("reserva_motor") or cfg.get("motores", {}).get("reserva")
            if reserva and reserva != motor and motores_cfg.get(reserva, {}).get("ativo"):
                _append_live_log(tid, f"Limite em {motor}; alternando para reserva {reserva}...")
                append_mensagem(f"Limite em {motor}; alternando para reserva {reserva} ({tid}).", tipo="aviso", casa=casa_slug, papel=papel)
                r_cfg = motores_cfg.get(reserva, {})
                r_mod = r_cfg.get("modelo") or ""
                if reserva == "codex":
                    code, raw_text, custo = executar_codex(
                        prompt_body,
                        cwd,
                        out_file,
                        modelo=r_mod,
                        sandbox=policy["codex_sandbox"],
                        tid=tid,
                        papel=papel,
                        extra_dirs=policy["add_dirs"],
                    )
                elif reserva == "opencode":
                    code, raw_text, custo = executar_opencode(
                        prompt_file,
                        cwd,
                        modelo=r_mod,
                        tid=tid,
                        papel=papel,
                        opencode_config=policy["opencode_config_json"],
                    )
                motor_usado = reserva

    if cancelada():
        with _PROC_LOCK:
            _CANCELLED_IDS.discard(tid)
        return {"id": tid, "estado": "cancelada", "resumo": "Tarefa cancelada pelo usuário."}

    parsed = parse_relatorio(raw_text)
    if code != 0 and LIMIT_PATTERNS.search(raw_text or ""):
        novo_estado = "esperando_energia"
        parsed["resumo"] = "Limite temporário do motor atingido; aguardando energia para tentar novamente."
    elif code != 0:
        novo_estado = "falhou"
        parsed["resumo"] = (raw_text or "Falha ao executar CLI.").strip()[:300]
    else:
        novo_estado = parsed["status"]

    aprovacoes = cfg.get("aprovacoes", {})
    if casa and novo_estado in ("feito", "aguardando_aprovacao"):
        if papel == "pauteiro":
            temas = parsed.get("temas", [])
            for i, tema in enumerate(temas, 1):
                tema["id"] = f"{tid}-{i}"
            if not temas:
                novo_estado = "parcial"
                parsed["resumo"] = "O Pauteiro não enviou temas válidos. Solicite um ajuste."
            elif not casa.get("automatico") and aprovacoes.get("tema", True):
                novo_estado = "aguardando_aprovacao"
                _salvar_temas_pendentes(casa_slug, temas)
            elif novo_estado == "feito":
                tarefa["tema_auto"] = temas[0]
            else:
                _salvar_temas_pendentes(casa_slug, temas)
        elif papel == "roteirista" and aprovacoes.get("roteiro", True):
            novo_estado = "aguardando_aprovacao"
        elif papel == "editor":
            parsed["proximo"] = "auditor"
        elif papel == "designer":
            if aprovacoes.get("texto_capa", True) and not tarefa.get("finalizar_capa"):
                novo_estado = "aguardando_aprovacao"
            parsed["proximo"] = "auditor" if tarefa.get("retomar_auditoria") else "nenhum"
        elif papel == "auditor":
            parsed["proximo"] = "carteiro"
            if parsed["nota"] is None or not 0 <= parsed["nota"] <= 10:
                novo_estado = "parcial"
                parsed["resumo"] = "Auditoria sem nota válida de 0 a 10. Solicite um ajuste."
            elif aprovacoes.get("entrega", True):
                novo_estado = "aguardando_aprovacao"

    # Loop automático do Auditor (até max_devolucoes, padrão 2)
    auto_devolvido_para = ""
    if papel == "auditor" and novo_estado in ("feito", "aguardando_aprovacao") and parsed["nota"] is not None and casa:
        regras = casa.get("auditor_regras") or {}
        nota_min = float(regras.get("nota_minima", 8.0))
        max_dev = max(0, min(3, int(regras.get("max_devolucoes", 2))))
        tent = int(tarefa.get("tentativa_auditoria", 0))
        if parsed["nota"] < nota_min:
            if tent < max_dev:
                alvo_dev = parsed["devolver_para"] if parsed["devolver_para"] in ("editor", "narrador", "roteirista", "designer", "pauteiro") else "editor"
                motivo = parsed["resumo"]
                auto_devolvido_para = alvo_dev
                novo_estado = "feito"
                parsed["proximo"] = "nenhum"
                parsed["resumo"] = f"Nota {parsed['nota']:.1f} < {nota_min:.1f}: Auditor devolveu automaticamente para {alvo_dev} (tentativa {tent + 1}/{max_dev})."
                lic = MEMORIA_DIR / casa_slug / "LICOES.txt"
                lic.parent.mkdir(parents=True, exist_ok=True)
                with lic.open("a", encoding="utf-8") as fh:
                    fh.write(f"- [{today_str()} · Auto-Auditoria {tent + 1}/{max_dev}] Nota {parsed['nota']:.1f}: devolvido a {alvo_dev}.\n")
                enfileirar_tarefa(
                    casa=casa_slug,
                    papel=alvo_dev,
                    instrucao=f"[Auto-revisão do Auditor {tent + 1}/{max_dev}] Corrigir qualidade (nota {parsed['nota']:.1f} < {nota_min:.1f}). {motivo}",
                    pai=tid,
                    video_pasta=tarefa.get("video_pasta"),
                    tentativa_auditoria=tent + 1,
                    retomar_auditoria=alvo_dev == "designer",
                )
            else:
                novo_estado = "aguardando_aprovacao"
                parsed["resumo"] = f"Nota {parsed['nota']:.1f} < {nota_min:.1f}, mas limite de {max_dev} devoluções automáticas atingido. Aguardando decisão humana."

    if custo == 0.0 and modo != "simulacao" and not motor_usado.startswith("hibrido_") and novo_estado in ("feito", "aguardando_aprovacao", "parcial"):
        custo = 0.25

    if modo != "simulacao" and custo > 0:
        energia.registrar_uso(motor_usado, casa_slug or "vila", papel, tid, custo, cfg)

    rel_path = TAREFAS_DIR / f"{tid}.md"
    rel_md = (
        f"# Tarefa {tid} — {papel_info.get('nome', papel)}\n\n"
        f"- **Casa:** {casa_slug or 'Vila'}\n"
        f"- **Motor usado:** {motor_usado}\n"
        f"- **Estado final:** {novo_estado}\n"
        f"- **Nota Auditor:** {parsed['nota'] if parsed['nota'] is not None else '—'}\n"
        f"- **Custo estimado (US$):** {custo:.2f}\n\n"
        f"## Resumo\n{parsed['resumo']}\n\n"
        f"## Saída\n```text\n{(raw_text or '').strip()[-6000:]}\n```\n"
    )
    rel_path.write_text(rel_md, encoding="utf-8")

    concluida = False

    def _finish(data: dict[str, Any]) -> dict[str, Any]:
        nonlocal concluida
        for t in data.get("tarefas", []):
            if t.get("id") == tid and t["estado"] != "cancelada":
                concluida = True
                t["estado"] = novo_estado
                t["fim"] = now_iso()
                t["custo_usd"] = round(custo, 4)
                t["relatorio"] = str(rel_path.relative_to(BASE_DIR))
                t["resumo"] = parsed["resumo"]
                t["arquivos"] = parsed["arquivos"]
                t["proximo"] = parsed["proximo"]
                t["pergunta"] = parsed["pergunta"]
                t["nota"] = parsed["nota"]
                t["motor_usado"] = motor_usado
                if tarefa.get("video_pasta"):
                    t["video_pasta"] = tarefa["video_pasta"]
        return data

    update_json(FILA_PATH, {"tarefas": []}, _finish)
    if not concluida:
        return {"id": tid, "estado": "cancelada", "resumo": "Cancelada durante a execução."}
    atualizar_casa_apos_tarefa(casa_slug, papel, novo_estado)

    if auto_devolvido_para:
        append_mensagem(parsed["resumo"], tipo="ajuste", casa=casa_slug, papel=auto_devolvido_para)
    elif novo_estado == "aguardando_aprovacao":
        append_mensagem(f"{papel_info.get('nome', papel)} aguarda seu OK em {casa_slug or 'Vila'}: {parsed['resumo']}", tipo="aprovacao", casa=casa_slug, papel=papel)
    elif novo_estado == "falhou":
        append_mensagem(f"Falha em {papel_info.get('nome', papel)} ({casa_slug}): {parsed['resumo']}", tipo="erro", casa=casa_slug, papel=papel)
    elif novo_estado == "esperando_energia":
        append_mensagem(f"{tid} aguardando energia.", tipo="energia", casa=casa_slug, papel=papel)
    elif novo_estado == "parcial":
        append_mensagem(f"{papel_info.get('nome', papel)} entregou parcial ({casa_slug or 'Vila'}); pipeline pausado para sua decisão.", tipo="aviso", casa=casa_slug, papel=papel)
    else:
        append_mensagem(f"{papel_info.get('nome', papel)} concluiu ({casa_slug or 'Vila'}): {parsed['resumo']}", tipo="feito", casa=casa_slug, papel=papel)
        disparar_proximos_apos_conclusao(tarefa, parsed["proximo"])

    return {"id": tid, "estado": novo_estado, "resumo": parsed["resumo"], "auto_devolvido_para": auto_devolvido_para}


def _despachar_consultorio_se_livre() -> None:
    vila = read_json(VILA_PATH, {"casas": []})
    fila = read_json(FILA_PATH, {"tarefas": []})
    ativas_por_casa = {
        t.get("casa")
        for t in fila.get("tarefas", [])
        if t.get("estado") in ("fila", "fazendo", "aguardando_aprovacao", "esperando_energia", "parcial")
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
        enfileirar_tarefa(casa=item["casa"], papel=item.get("papel", "pauteiro"), instrucao=item.get("instrucao", "Item agendado pelo Consultório (SUS)."))
        append_mensagem(f"Consultório despachou '{item.get('papel')}' para {item['casa']}.", tipo="sistema", casa=item["casa"])


class OperarioManager:
    def __init__(self, auto_recover: bool = False) -> None:
        self._lock = threading.Lock()
        self._running = False
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        if auto_recover and not _queue_lock_held_by_other():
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
            if self._thread and self._thread.is_alive():
                append_mensagem("O ciclo anterior ainda está finalizando; aguarde antes de religar.", tipo="aviso")
                return False
            if not _acquire_queue_lock():
                append_mensagem("Outro operário já está no comando da fila. Feche o outro processo primeiro.", tipo="erro")
                return False
            self.recuperar_travadas()
            self._running = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._loop, name="OperarioVila", daemon=True)
            self._thread.start()
            append_mensagem("Operário da Vila LIGADO (dono único da fila).", tipo="sistema")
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
        try:
            while not self._stop_event.is_set():
                try:
                    self.rodar_ciclo()
                except Exception as exc:
                    append_mensagem(f"Erro no ciclo do operário: {exc}", tipo="erro")
                self._stop_event.wait(2.5)
        finally:
            with self._lock:
                self._running = False
            _release_queue_lock()

    def rodar_ciclo(self) -> list[dict[str, Any]]:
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
            ocupadas_papel.update((t.get("casa"), "pauteiro") for t in tarefas
                                  if t["papel"] == "pauteiro" and t.get("estado") in ("aguardando_aprovacao", "parcial"))
            ultimas = {(t.get("casa"), t.get("video_pasta"), t["papel"]): t for t in tarefas}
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
                if casa in pausadas or (casa, papel) in ocupadas_papel:
                    continue
                if papel == "editor" and (casa, t.get("video_pasta")) in bloqueando_editor:
                    continue
                if papel == "auditor" and any(
                    anterior.get("estado", "feito") != "feito" or anterior.get("ajuste_solicitado") or anterior.get("aguarda_arte")
                    for etapa in ("designer", "editor", "narrador", "roteirista")
                    for anterior in [ultimas.get((casa, t.get("video_pasta"), etapa), {})]
                ):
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
            for res in pool.map(_processar_com_seguranca, selecionadas):
                resultados.append(res)
        return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description="Operário de tarefas da Vila dos Canais")
    parser.add_argument("--once", action="store_true", help="Executa um ciclo e encerra")
    parser.add_argument("--loop", action="store_true", help="Mantém o operário rodando continuamente")
    args = parser.parse_args()

    mgr = OperarioManager()
    if args.once:
        if not _acquire_queue_lock():
            print("Outro operário já está no comando da fila. Feche-o antes de rodar --once.")
            return
        try:
            mgr.recuperar_travadas()
            print(json.dumps(mgr.rodar_ciclo(), ensure_ascii=False, indent=2))
        finally:
            _release_queue_lock()
        return
    if args.loop:
        if not mgr.ligar():
            print("Outro operário já está no comando da fila. Feche-o antes de rodar --loop.")
            return
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            mgr.desligar()
            deadline = time.time() + 30
            while time.time() < deadline and mgr._thread and mgr._thread.is_alive():
                time.sleep(0.2)
        return
    parser.print_help()


if __name__ == "__main__":
    main()

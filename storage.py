"""Utilitários de armazenamento JSON seguro com trava entre threads e processos."""
from __future__ import annotations

import contextlib
import json
import os
import re
import threading
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

BASE_DIR = Path(__file__).resolve().parent
DADOS_DIR = BASE_DIR / "dados"
MEMORIA_DIR = BASE_DIR / "memoria"
CANAIS_DIR = BASE_DIR / "canais"
CORREIO_DIR = BASE_DIR / "correio"
RELATORIOS_DIR = BASE_DIR / "relatorios"
FUNCIONARIOS_DIR = BASE_DIR / "funcionarios"
SKILLS_DIR = BASE_DIR / "skills"
APP_DIR = BASE_DIR / "app"

_THREAD_LOCKS: dict[str, threading.RLock] = {}
_THREAD_LOCKS_GUARD = threading.Lock()
_VILA_SECRETS: dict[str, str] = {}
_VILA_SECRETS_LOCK = threading.Lock()

ALLOWED_ENV_KEYS = [
    "PEXELS_API_KEY",
    "PIXABAY_API_KEY",
    "CONTATO_USER_AGENT",
    "ELEVENLABS_API_KEY",
    "GEMINI_API_KEY",
    "DARKPLANNER_API_KEY",
    "DARKPLANNER_BASE",
    "DARKPLANNER_MULTIVOZ_ID",
    "OPENAI_API_KEY",
    "YOUTUBE_API_KEY",
]
KIT_ENV_KEYS = {
    "PEXELS_API_KEY",
    "PIXABAY_API_KEY",
    "CONTATO_USER_AGENT",
    "ELEVENLABS_API_KEY",
    "GEMINI_API_KEY",
    "DARKPLANNER_API_KEY",
    "DARKPLANNER_BASE",
    "DARKPLANNER_MULTIVOZ_ID",
}
MEDIA_AGENT_KEYS = {"PEXELS_API_KEY", "PIXABAY_API_KEY", "CONTATO_USER_AGENT"}


def external_env_path() -> Path:
    """Caminho padrão do .env fora do repositório (evita acesso acidental por CLIs e vazamento no Git)."""
    override = (os.environ.get("VILA_ENV_FILE") or "").strip()
    if override:
        return Path(override).expanduser()
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else (Path.home() / "AppData" / "Roaming")
        return base / "VilaDeCanais" / ".env"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else (Path.home() / ".config")
    return base / "vila-de-canais" / ".env"


def _parse_env_file(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return out
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        if k:
            out[k] = v
    return out


def carregar_env_seguro() -> dict[str, str]:
    """Carrega segredos do .env externo (com fallback ao .env da raiz) em memória, sem poluir CLIs de agentes."""
    legacy = _parse_env_file(BASE_DIR / ".env")
    ext = _parse_env_file(external_env_path())
    merged: dict[str, str] = {}
    for src in (legacy, ext):
        for k, v in src.items():
            if v:
                merged[k] = v
    with _VILA_SECRETS_LOCK:
        _VILA_SECRETS.clear()
        _VILA_SECRETS.update(merged)
    return dict(merged)


def get_secret(key: str, default: str = "") -> str:
    """Lê segredo carregado pela Vila (ou variável de ambiente do sistema)."""
    with _VILA_SECRETS_LOCK:
        if key in _VILA_SECRETS and _VILA_SECRETS[key]:
            return _VILA_SECRETS[key]
    return os.environ.get(key, default)


def env_no_repositorio() -> bool:
    """True quando existe um .env com chaves dentro da raiz do repositório."""
    return any(v for v in _parse_env_file(BASE_DIR / ".env").values())


NON_CLI_SECRET_KEYS = {
    "PEXELS_API_KEY",
    "PIXABAY_API_KEY",
    "CONTATO_USER_AGENT",
    "ELEVENLABS_API_KEY",
    "DARKPLANNER_API_KEY",
    "DARKPLANNER_BASE",
    "DARKPLANNER_MULTIVOZ_ID",
    "YOUTUBE_API_KEY",
}


def ambiente_seguro_agente(papel: str = "", extra: dict[str, str] | None = None) -> dict[str, str]:
    """Monta env limpo para subprocessos de agentes sem vazar segredos do .env da Vila."""
    env = dict(os.environ)
    for k in NON_CLI_SECRET_KEYS:
        env.pop(k, None)
    # Apenas editor pode precisar de chaves de mídia gratuita para scripts do Video-Cinematografico
    if papel == "editor":
        for k in MEDIA_AGENT_KEYS:
            val = get_secret(k)
            if val:
                env[k] = val
    if extra:
        env.update(extra)
    return env


def now_iso() -> str:
    """Retorna timestamp ISO-8601 com fuso local."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def today_str() -> str:
    """Retorna data local YYYY-MM-DD."""
    return datetime.now().strftime("%Y-%m-%d")


def safe_slug(text: str, fallback: str = "navio") -> str:
    """Converte um nome em identificador seguro de pasta."""
    norm = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    return slug[:48] or fallback


def is_within(target: Path, allowed_roots: list[Path]) -> bool:
    """Confere se `target` resolve estritamente dentro de alguma raiz permitida."""
    try:
        resolved = target.resolve()
    except OSError:
        return False
    for root in allowed_roots:
        try:
            root_resolved = root.resolve()
        except OSError:
            continue
        if resolved == root_resolved or root_resolved in resolved.parents:
            return True
    return False


def _get_thread_lock(key: str) -> threading.RLock:
    with _THREAD_LOCKS_GUARD:
        if key not in _THREAD_LOCKS:
            _THREAD_LOCKS[key] = threading.RLock()
        return _THREAD_LOCKS[key]


@contextlib.contextmanager
def file_lock(path: Path, timeout: float = 10.0, stale_seconds: float = 30.0):
    """Garante exclusividade entre threads e processos usando arquivo .lock."""
    resolved = path.resolve()
    tlock = _get_thread_lock(str(resolved))
    lock_path = resolved.with_suffix(resolved.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with tlock:
        deadline = time.monotonic() + timeout
        acquired = False
        while True:
            try:
                fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(fd, f"{os.getpid()}:{time.time()}".encode("ascii", errors="ignore"))
                os.close(fd)
                acquired = True
                break
            except FileExistsError:
                try:
                    age = time.time() - lock_path.stat().st_mtime
                    if age > stale_seconds:
                        lock_path.unlink(missing_ok=True)
                        continue
                except OSError:
                    pass
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Tempo esgotado aguardando trava de {path.name}")
                time.sleep(0.04)
        try:
            yield
        finally:
            if acquired:
                try:
                    lock_path.unlink(missing_ok=True)
                except OSError:
                    pass


def read_json(path: Path, default: Any = None) -> Any:
    """Lê JSON em UTF-8 sob trava de thread (evita PermissionError em os.replace simultâneo no Windows)."""
    tlock = _get_thread_lock(str(path.resolve()))
    with tlock:
        if not path.exists():
            return json.loads(json.dumps(default)) if default is not None else {}
        for tentativa in range(5):
            try:
                text = path.read_text(encoding="utf-8-sig")
                if not text.strip():
                    return json.loads(json.dumps(default)) if default is not None else {}
                return json.loads(text)
            except PermissionError:
                if tentativa < 4:
                    time.sleep(0.02 * (tentativa + 1))
                    continue
                return json.loads(json.dumps(default)) if default is not None else {}
            except (OSError, json.JSONDecodeError):
                return json.loads(json.dumps(default)) if default is not None else {}
        return json.loads(json.dumps(default)) if default is not None else {}


def write_json(path: Path, data: Any) -> None:
    """Grava JSON em UTF-8 de forma atômica via arquivo temporário com retry seguro no Windows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tlock = _get_thread_lock(str(path.resolve()))
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    with tlock:
        tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(payload, encoding="utf-8")
        try:
            for tentativa in range(6):
                try:
                    os.replace(tmp, path)
                    return
                except PermissionError:
                    if tentativa < 5:
                        time.sleep(0.02 * (tentativa + 1))
                        continue
                    raise
        finally:
            if tmp.exists():
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass


def update_json(path: Path, default: Any, mutator: Callable[[Any], Any]) -> Any:
    """Executa leitura, modificação e gravação atômica sob trava de arquivo."""
    with file_lock(path):
        data = read_json(path, default)
        result = mutator(data)
        to_write = data if result is None else result
        write_json(path, to_write)
        return to_write


def append_mensagem(
    texto: str,
    tipo: str = "info",
    casa: str = "",
    papel: str = "",
    de: str = "",
    para: str = "",
) -> dict[str, Any]:
    """Registra evento no diário da vila (mantendo as últimas 250 mensagens)."""
    msg_path = DADOS_DIR / "mensagens.json"
    entry: dict[str, Any] = {
        "id": f"M-{int(time.time() * 1000)}",
        "ts": now_iso(),
        "tipo": tipo,
        "casa": casa,
        "papel": papel,
        "de": de,
        "para": para,
        "texto": texto,
    }

    def _mutate(data: dict[str, Any]) -> dict[str, Any]:
        msgs = data.setdefault("mensagens", [])
        msgs.append(entry)
        if len(msgs) > 250:
            data["mensagens"] = msgs[-250:]
        return data

    update_json(msg_path, {"mensagens": []}, _mutate)
    return entry

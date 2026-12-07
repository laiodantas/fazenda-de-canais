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
    """Lê JSON em UTF-8 retornando cópia de `default` se ausente ou inválido."""
    if not path.exists():
        return json.loads(json.dumps(default)) if default is not None else {}
    try:
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            return json.loads(json.dumps(default)) if default is not None else {}
        return json.loads(text)
    except (OSError, json.JSONDecodeError):
        return json.loads(json.dumps(default)) if default is not None else {}


def write_json(path: Path, data: Any) -> None:
    """Grava JSON em UTF-8 de forma atômica via arquivo temporário."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)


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

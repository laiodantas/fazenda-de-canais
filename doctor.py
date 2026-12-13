"""Diagnóstico de ambiente da Vila dos Canais (ideal para rodar ao clonar em outro PC)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pipeline_hibrido
from storage import (
    BASE_DIR,
    CANAIS_DIR,
    CORREIO_DIR,
    DADOS_DIR,
    MEMORIA_DIR,
    RELATORIOS_DIR,
    carregar_env_seguro,
    env_no_repositorio,
    external_env_path,
    read_json,
)


def _ok(label: str, detail: str) -> None:
    print(f"[OK]    {label}: {detail}")


def _warn(label: str, detail: str) -> None:
    print(f"[AVISO] {label}: {detail}")


def _err(label: str, detail: str) -> None:
    print(f"[ERRO]  {label}: {detail}")


def main() -> int:
    print("=== Doctor · Vila dos Canais (MarineFord) ===\n")
    erros = 0

    # 1. Python
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 10):
        _ok("Python", py_ver)
    else:
        _err("Python", f"{py_ver} (use Python 3.10+)")
        erros += 1

    # 2. Pacotes Python do painel
    for pkg in ("edge_tts", "send2trash", "yt_dlp", "numpy", "PIL"):
        if importlib.util.find_spec(pkg):
            _ok(f"Pacote {pkg}", "instalado")
        else:
            _warn(f"Pacote {pkg}", "ausente — rode: python -m pip install -r requirements.txt")

    # 3. CLIs locais
    for cli in ("opencode", "codex", "claude", "ffmpeg", "ffprobe", "yt-dlp"):
        res = pipeline_hibrido.testar_conexao_cli(cli)
        if res["ok"]:
            _ok(f"CLI {cli}", f"{res['versao']} ({res['tempo_ms']}ms)")
        else:
            _warn(f"CLI {cli}", res["detalhe"])

    # 4. Pastas de trabalho
    for nome, p in [
        ("dados/", DADOS_DIR),
        ("memoria/", MEMORIA_DIR),
        ("canais/", CANAIS_DIR),
        ("correio/", CORREIO_DIR),
        ("relatorios/", RELATORIOS_DIR),
    ]:
        if p.exists():
            _ok(f"Pasta {nome}", str(p))
        else:
            _warn(f"Pasta {nome}", "ainda não criada — rode preparar_casa.ps1 ou python vila.py")

    # 5. Configuração e sandbox
    cfg = read_json(BASE_DIR / "config.json", {})
    modo = cfg.get("motores", {}).get("modo_execucao", "simulacao")
    _ok("Modo atual", modo)
    if (BASE_DIR / "opencode.json").exists():
        _ok("opencode.json", "regras de permissão presentes")
    else:
        _warn("opencode.json", "ausente na raiz")

    # 6. Segredos (.env externo vs. raiz do repositório)
    secrets_map = carregar_env_seguro()
    ext_env = external_env_path()
    if ext_env.exists():
        _ok(".env externo", f"{ext_env} ({len(secrets_map)} chave(s) carregada(s))")
    else:
        _warn(".env externo", f"ainda não criado ({ext_env}) — salve chaves pelo painel em Energia/Config")
    if env_no_repositorio():
        _warn(
            ".env no repositório",
            "há chaves no .env da raiz! Mova para o .env externo e apague o da raiz antes do modo REAL.",
        )

    print("\nResumo:", "Diagnóstico local concluído. Autenticação e produção real não testadas." if erros == 0 else f"{erros} erro(s) impeditivo(s).")
    return 0 if erros == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

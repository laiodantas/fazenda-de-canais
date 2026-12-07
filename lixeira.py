"""Remoção segura: envia arquivos e pastas apenas para a Lixeira do sistema."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from storage import BASE_DIR, CANAIS_DIR, CORREIO_DIR, DADOS_DIR, MEMORIA_DIR, RELATORIOS_DIR, is_within

ALLOWED_TRASH_ROOTS = [CANAIS_DIR, MEMORIA_DIR, CORREIO_DIR, RELATORIOS_DIR, DADOS_DIR, BASE_DIR / "skills"]
CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def _ps_escape(value: str) -> str:
    return value.replace("'", "''")


def enviar_para_lixeira(caminho: str | Path) -> dict[str, Any]:
    """Envia um arquivo ou diretório para a Lixeira sem apagar definitivamente."""
    alvo = Path(caminho)
    if not alvo.is_absolute():
        alvo = (BASE_DIR / alvo).resolve()
    else:
        alvo = alvo.resolve()

    if not alvo.exists():
        return {"ok": True, "caminho": str(alvo), "metodo": "inexistente", "aviso": "Caminho já não existe."}

    if not is_within(alvo, ALLOWED_TRASH_ROOTS) or alvo in [r.resolve() for r in ALLOWED_TRASH_ROOTS] or alvo == BASE_DIR.resolve():
        raise ValueError(f"Caminho fora das pastas permitidas para Lixeira: {alvo}")

    # 1. Tenta send2trash se estiver instalado
    try:
        import send2trash  # type: ignore

        send2trash.send2trash(str(alvo))
        return {"ok": True, "caminho": str(alvo), "metodo": "send2trash"}
    except ImportError:
        pass
    except Exception as exc:
        if not sys.platform.startswith("win"):
            return {"ok": False, "caminho": str(alvo), "metodo": "send2trash", "erro": str(exc)}

    # 2. Fallback nativo do Windows (Shell Recycle Bin via Microsoft.VisualBasic)
    if sys.platform == "win32":
        escaped = _ps_escape(str(alvo))
        if alvo.is_dir():
            action = (
                f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory("
                f"'{escaped}', 'OnlyErrorDialogs', 'SendToRecycleBin')"
            )
        else:
            action = (
                f"[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile("
                f"'{escaped}', 'OnlyErrorDialogs', 'SendToRecycleBin')"
            )
        script = f"Add-Type -AssemblyName Microsoft.VisualBasic; {action}"
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=CREATE_NO_WINDOW,
            timeout=30,
        )
        if proc.returncode == 0 and not alvo.exists():
            return {"ok": True, "caminho": str(alvo), "metodo": "windows_recycle_bin"}
        err = (proc.stderr or proc.stdout or "Falha ao mover para a Lixeira").strip()
        return {"ok": False, "caminho": str(alvo), "metodo": "windows_recycle_bin", "erro": err}

    return {"ok": False, "caminho": str(alvo), "metodo": "unsupported", "erro": "send2trash não instalado neste sistema."}

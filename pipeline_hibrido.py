"""Pipeline híbrido em Python: executa etapas determinísticas (Edge TTS, FFmpeg, testes CLI) sem gastar tokens."""
from __future__ import annotations

import asyncio
import re
import shutil
import subprocess
import sys
import time
from uuid import uuid4
from pathlib import Path
from typing import Any

from storage import BASE_DIR, CANAIS_DIR, safe_slug

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
KIT_FERRAMENTAS = BASE_DIR / "skills" / "Video-Cinematografico" / "ferramentas"


def resolve_cli_prefix(name: str) -> list[str] | None:
    """Resolve executáveis .cmd/.bat/.ps1/.exe no Windows e binários POSIX."""
    if name == "yt-dlp" and (Path(sys.executable).parent / ("yt-dlp.exe" if sys.platform == "win32" else "yt-dlp")).is_file():
        return [sys.executable, "-m", "yt_dlp"]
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


def testar_conexao_cli(motor: str) -> dict[str, Any]:
    """Testa disponibilidade e versão de um CLI local sem ler credenciais."""
    t0 = time.monotonic()
    prefix = resolve_cli_prefix(motor)
    if not prefix:
        return {"ok": False, "motor": motor, "instalado": False, "versao": "", "tempo_ms": 0, "detalhe": "CLI não encontrado no PATH"}

    flag = "-version" if motor in ("ffmpeg", "ffprobe") else "--version"
    try:
        proc = subprocess.run(
            prefix + [flag],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=CREATE_NO_WINDOW,
            timeout=15,
        )
        ms = int((time.monotonic() - t0) * 1000)
        out = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        first_line = next((ln.strip() for ln in out.splitlines() if ln.strip()), "")
        return {
            "ok": proc.returncode == 0,
            "motor": motor,
            "instalado": True,
            "versao": first_line[:90],
            "tempo_ms": ms,
            "detalhe": "Pronto" if proc.returncode == 0 else first_line[:120],
        }
    except Exception as exc:
        return {"ok": False, "motor": motor, "instalado": True, "versao": "", "tempo_ms": 0, "detalhe": str(exc)}


def _limpar_roteiro_para_fala(texto_md: str) -> str:
    """Remove marcações técnicas ([VISUAL:], [SOM:], títulos de seção, fontes) para TTS."""
    linhas_limpas: list[str] = []
    for raw in texto_md.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.upper().startswith("## FONTES"):
            break
        if s.startswith("#"):
            continue
        if re.match(r"^\[(VISUAL|MOTION|SOM|FONTE|SFX|MUSICA).*\]$", s, re.IGNORECASE):
            continue
        s = re.sub(r"\[(?:VISUAL|MOTION|SOM|FONTE)[^\]]*\]", "", s, flags=re.IGNORECASE).strip()
        if s:
            linhas_limpas.append(s)
    return "\n\n".join(linhas_limpas)


def _fmt_srt_time(ticks_100ns: int) -> str:
    total_ms = max(0, int(ticks_100ns / 10_000))
    ms = total_ms % 1000
    sec = (total_ms // 1000) % 60
    mins = (total_ms // 60_000) % 60
    hrs = total_ms // 3_600_000
    return f"{hrs:02d}:{mins:02d}:{sec:02d},{ms:03d}"


async def _edge_tts_gerar(texto: str, voz: str, out_mp3: Path, out_srt: Path | None = None) -> None:
    import edge_tts  # type: ignore

    comm = edge_tts.Communicate(texto, voice=voz, boundary="WordBoundary")
    sub_entries: list[tuple[int, int, str]] = []
    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_mp3.with_suffix(f".{uuid4().hex}.tmp")
    tmp_srt = tmp.with_suffix(".srt.tmp")
    try:
        grupo = 7
        with tmp.open("wb") as fh:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    fh.write(chunk["data"])
                elif chunk["type"] in ("WordBoundary", "SentenceBoundary") and out_srt is not None:
                    if chunk["type"] == "SentenceBoundary":
                        grupo = 1
                    sub_entries.append((int(chunk["offset"]), int(chunk["duration"]), str(chunk["text"])))
        if not tmp.stat().st_size:
            raise ValueError("Edge TTS não retornou áudio.")
        if out_srt is not None:
            if not sub_entries:
                raise ValueError("Edge TTS não retornou marcações de tempo para a legenda.")
            blocks = []
            for i in range(0, len(sub_entries), grupo):
                grp = sub_entries[i : i + grupo]
                ini = grp[0][0]
                fim = grp[-1][0] + grp[-1][1]
                frase = " ".join(w[2] for w in grp)
                blocks.append(f"{len(blocks)+1}\n{_fmt_srt_time(ini)} --> {_fmt_srt_time(fim)}\n{frase}\n")
            tmp_srt.write_text("\n".join(blocks), encoding="utf-8")
            tmp_srt.replace(out_srt)
        tmp.replace(out_mp3)
    finally:
        tmp.unlink(missing_ok=True)
        tmp_srt.unlink(missing_ok=True)


def gerar_amostra_voz(
    casa_slug: str,
    provedor: str = "edge-tts",
    voz: str = "pt-BR-AntonioNeural",
    texto: str | None = None,
) -> dict[str, Any]:
    """Gera amostra rápida de 1 frase em MP3 usando Edge TTS grátis (0 tokens)."""
    slug = safe_slug(casa_slug or "navio-teste")
    prov = (provedor or "edge-tts").lower()
    if prov not in ("edge", "edge-tts"):
        return {
            "ok": False,
            "erro": f"Prévia instantânea gratuita disponível para Edge TTS; provedor '{provedor}' usa chave externa no .env.",
        }
    frase = (texto or "").strip() or "Teste de narração da Vila dos Canais. Voz clara, ritmo envolvente e pronta para edição cinematográfica."
    out_mp3 = CANAIS_DIR / slug / "02-Audio" / "amostra_voz.mp3"
    try:
        asyncio.run(_edge_tts_gerar(frase, voz or "pt-BR-AntonioNeural", out_mp3, None))
        rel = str(out_mp3.relative_to(BASE_DIR)).replace("\\", "/")
        return {"ok": True, "arquivo": rel, "url": f"/arquivo?c={rel}&t={int(time.time())}", "voz": voz}
    except Exception as exc:
        return {"ok": False, "erro": f"Falha ao gerar amostra Edge TTS: {exc}"}


def narrar_roteiro_hibrido(video_pasta: Path, provedor: str, voz: str) -> dict[str, Any]:
    """Executa narração + SRT direto em Python a partir de 01-Roteiro/roteiro.md (0 tokens de IA)."""
    rot_md = video_pasta / "01-Roteiro" / "roteiro.md"
    rot_txt = video_pasta / "01-Roteiro" / "roteiro.txt"
    fonte = rot_md if rot_md.exists() else (rot_txt if rot_txt.exists() else None)
    if not fonte:
        return {"ok": False, "erro": f"Roteiro não encontrado em {video_pasta / '01-Roteiro'}."}

    texto_limpo = _limpar_roteiro_para_fala(fonte.read_text(encoding="utf-8", errors="replace"))
    if not texto_limpo:
        return {"ok": False, "erro": "Roteiro sem texto falado após limpeza."}

    out_mp3 = video_pasta / "02-Audio" / "narracao.mp3"
    out_srt = video_pasta / "02-Audio" / "narracao.srt"
    try:
        asyncio.run(_edge_tts_gerar(texto_limpo, voz or "pt-BR-AntonioNeural", out_mp3, out_srt))
        return {
            "ok": True,
            "arquivos": [
                str(out_mp3.relative_to(BASE_DIR)).replace("\\", "/"),
                str(out_srt.relative_to(BASE_DIR)).replace("\\", "/"),
            ],
            "resumo": f"Narração híbrida Edge TTS ({voz}) e legenda SRT geradas localmente com 0 tokens.",
        }
    except Exception as exc:
        return {"ok": False, "erro": str(exc)}

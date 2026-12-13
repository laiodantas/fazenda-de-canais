"""Validação local dos arquivos e entrega no Correio por mês e vídeo."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from storage import is_within


ID_VIDEO = re.compile(r"(\d{4}-(?:0[1-9]|1[0-2]))-(\d{3,})")
OBRIGATORIOS = ("final.mp4", "PACOTE.md", "creditos.csv", "narracao.srt")


def _arquivos(pasta: Path) -> list[Path]:
    return [pasta / nome for nome in OBRIGATORIOS] + sorted(pasta.glob("capa_*.png"))


def pronto(pasta: Path) -> bool:
    """Confere os tamanhos gravados após validação, sem rodar FFprobe a cada refresh."""
    if not ID_VIDEO.fullmatch(pasta.name):
        return False
    try:
        manifesto = json.loads((pasta / ".entrega.json").read_text(encoding="utf-8"))
        arquivos = _arquivos(pasta)
        return (len(arquivos) > len(OBRIGATORIOS)
                and all(p.is_file() and not p.is_symlink() and p.stat().st_size > 0 for p in arquivos)
                and manifesto == {p.name: p.stat().st_size for p in arquivos})
    except (OSError, ValueError):
        return False


def _validar_mp4(video: Path) -> None:
    resultado = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
        capture_output=True, timeout=60, check=True,
    )
    info = json.loads(resultado.stdout)
    tipos = {s.get("codec_type") for s in info.get("streams", [])
             if not s.get("disposition", {}).get("attached_pic")}
    if not {"video", "audio"} <= tipos or float(info["format"].get("duration", 0)) <= 0:
        raise ValueError("O MP4 precisa ter duração positiva e faixas de vídeo e áudio.")


def empacotar(video: Path, destino_casa: Path) -> Path:
    from PIL import Image

    chave = f"{video.parent.name}-{video.name}"
    destino = destino_casa / chave
    if not ID_VIDEO.fullmatch(chave) or destino.exists():
        raise ValueError("Identificador de vídeo inválido ou pacote já existente. Verifique o Correio.")
    postar = video / "03-Postar"
    arquivos = [postar / nome for nome in OBRIGATORIOS if nome != "narracao.srt"]
    legenda = video / "02-Audio/narracao.srt"
    arquivos.append(legenda)
    capas = sorted(postar.glob("capa_*.png"))
    if not capas:
        raise ValueError("Falta a capa em 03-Postar/capa_*.png.")
    arquivos.extend(capas)
    for p in arquivos:
        if not is_within(p, [video]) or not p.is_file() or not p.stat().st_size:
            raise ValueError(f"Arquivo obrigatório ausente ou inválido: {p.name}")
    if not re.search(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}\s+\S", legenda.read_text(encoding="utf-8-sig")):
        raise ValueError("A legenda SRT não contém fala com marcação de tempo.")
    for capa in capas:
        with Image.open(capa) as imagem:
            imagem.verify()
    _validar_mp4(postar / "final.mp4")

    destino_casa.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino_casa, prefix=".montando-") as tmp:
        pacote = Path(tmp) / chave
        pacote.mkdir()
        for p in arquivos:
            shutil.copy2(p, pacote / p.name)
        manifesto = {p.name: p.stat().st_size for p in arquivos}
        (pacote / ".entrega.json").write_text(json.dumps(manifesto), encoding="utf-8")
        if not pronto(pacote):
            raise ValueError("Pacote incompleto após cópia.")
        pacote.rename(destino)
    return destino

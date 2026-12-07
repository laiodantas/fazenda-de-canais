"""Funções comuns das ferramentas do kit Vídeo Cinematográfico.

Nada aqui guarda chave, nome de canal ou caminho pessoal: tudo é relativo à pasta do kit
ou vem do arquivo config/.env de QUEM USA.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
UA = "video-cinematografico/1.0 (ferramenta educacional; python-urllib)"


def user_agent():
    """alguns acervos (Wikimedia) pedem um contato no User-Agent; quem usa pode pôr o SEU em config/.env."""
    contato = carregar_env().get("CONTATO_USER_AGENT", "").strip()
    return f"video-cinematografico/1.0 ({contato})" if contato else UA


def licenca_comercial_ok(lic):
    """False para licenças que proíbem uso comercial (NC) ou alteração (ND): não servem para canal monetizado."""
    lic = (lic or "").lower()
    return not re.search(r"(\bnc\b|by-nc|non-?commercial|nao comercial|não comercial|\bnd\b|by-nd|no-?deriv)", lic)

try:  # acentos no terminal do Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


# ---------------------------------------------------------------- configuração
def carregar_env():
    """Lê config/.env (se existir) sem sobrescrever variáveis já definidas no sistema."""
    d = dict(os.environ)
    arq = KIT / "config" / ".env"
    if arq.exists():
        for linha in arq.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, v = linha.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if v and not d.get(k.strip()):
                    d[k.strip()] = v
    return d


def chave(nome, obrigatoria=False, ajuda=""):
    v = carregar_env().get(nome, "").strip()
    if not v and obrigatoria:
        raise SystemExit(f"Falta {nome} em config/.env (copie config/.env.exemplo para config/.env e preencha "
                         f"com a SUA chave). {ajuda}".strip())
    return v


def config():
    padrao = {"pasta_projetos": "", "idioma_padrao": "pt-BR", "provedor_voz": "edge",
              "largura": 1920, "altura": 1080, "fps": 30}
    arq = KIT / "config" / "config.json"
    if arq.exists():
        padrao.update(json.loads(arq.read_text(encoding="utf-8")))
    return padrao


def pasta_projetos():
    p = config().get("pasta_projetos") or ""
    return Path(p).expanduser() if p else KIT / "projetos"


def slug(txt, maxlen=60):
    t = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return (t[:maxlen].strip("-")) or "projeto"


def projeto(nome):
    """Aceita caminho de pasta ou nome/slug de um projeto em pasta_projetos."""
    if not nome:
        raise SystemExit("Informe --projeto <nome ou pasta do projeto>.")
    p = Path(nome)
    if p.exists() and p.is_dir():
        return p.resolve()
    q = pasta_projetos() / slug(nome)
    if q.exists():
        return q
    raise SystemExit(f"Projeto não encontrado: {nome} (procurei em {q}). Crie com ferramentas/novo_projeto.py.")


def ler_json(p, padrao=None):
    p = Path(p)
    if not p.exists():
        if padrao is not None:
            return padrao
        raise SystemExit(f"Arquivo não encontrado: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def salvar_json(p, dados):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


# ---------------------------------------------------------------- ffmpeg
def exe(nome):
    caminho = shutil.which(nome)
    if not caminho:
        raise SystemExit(f"Não achei o '{nome}'. Instale o FFmpeg (veja LEIA-ME.md, passo 1) e abra o terminal de novo.")
    return caminho


def rodar(cmd, cwd=None, mostrar=False):
    cmd = [str(c) for c in cmd]
    if mostrar:
        print(" ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("\n--- comando que falhou ---\n" + " ".join(cmd)[:3000], file=sys.stderr)
        print("--- erro ---\n" + (r.stderr or "")[-4000:], file=sys.stderr)
        raise SystemExit(f"falhou ({cmd[0]}), código {r.returncode}")
    return r


def info_midia(path):
    r = rodar([exe("ffprobe"), "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    d = json.loads(r.stdout)
    out = {"dur": float(d.get("format", {}).get("duration") or 0), "w": 0, "h": 0, "fps": 0.0,
           "audio": False, "video": False, "imagem": False}
    for s in d.get("streams", []):
        if s.get("codec_type") == "video" and not out["video"]:
            out["video"] = True
            out["w"], out["h"] = int(s.get("width") or 0), int(s.get("height") or 0)
            num, _, den = (s.get("avg_frame_rate") or "0/1").partition("/")
            try:
                out["fps"] = float(num) / float(den or 1)
            except (ValueError, ZeroDivisionError):
                out["fps"] = 0.0
            if s.get("codec_name") in ("png", "mjpeg", "webp", "bmp", "tiff") and out["dur"] < 0.1:
                out["imagem"] = True
            if not s.get("duration") and s.get("codec_name") in ("png", "mjpeg", "webp", "bmp", "tiff"):
                out["imagem"] = out["dur"] < 0.1 or Path(path).suffix.lower() in EXT_IMAGEM
        if s.get("codec_type") == "audio":
            out["audio"] = True
    if Path(path).suffix.lower() in EXT_IMAGEM:
        out["imagem"] = True
    return out


EXT_IMAGEM = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
EXT_VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".ogv", ".mpg", ".mpeg"}


def decodificar_audio(path, sr=48000):
    import numpy as np
    r = subprocess.run([exe("ffmpeg"), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def salvar_wav(path, y, sr=48000):
    import wave
    import numpy as np
    y = np.clip(np.asarray(y, dtype=np.float32), -1, 1)
    if y.ndim == 1:
        y = y[:, None]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(y.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((y * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- tempo / legendas
def seg(txt):
    """'1:02.5' / '00:01:02' / '62.5' -> segundos."""
    if isinstance(txt, (int, float)):
        return float(txt)
    partes = [float(p) for p in str(txt).replace(",", ".").split(":")]
    s = 0.0
    for p in partes:
        s = s * 60 + p
    return s


def srt_tempo(s):
    s = max(0.0, s)
    h, r = divmod(int(round(s * 1000)), 3600000)
    m, r = divmod(r, 60000)
    ss, ms = divmod(r, 1000)
    return f"{h:02d}:{m:02d}:{ss:02d},{ms:03d}"


def ler_srt(path):
    txt = Path(path).read_text(encoding="utf-8-sig")
    itens = []
    for bloco in re.split(r"\n\s*\n", txt.strip()):
        linhas = [l for l in bloco.splitlines() if l.strip()]
        for i, l in enumerate(linhas):
            m = re.match(r"(\d+:\d+:\d+[,.]\d+)\s*-->\s*(\d+:\d+:\d+[,.]\d+)", l)
            if m:
                itens.append((seg(m.group(1)), seg(m.group(2)), " ".join(linhas[i + 1:]).strip()))
                break
    return itens


def escrever_srt(path, itens):
    linhas = []
    for i, (a, b, t) in enumerate(itens, 1):
        linhas += [str(i), f"{srt_tempo(a)} --> {srt_tempo(b)}", t, ""]
    Path(path).write_text("\n".join(linhas), encoding="utf-8")


# ---------------------------------------------------------------- rede
def baixar_json(url, headers=None, timeout=60):
    h = {"User-Agent": user_agent()}
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def baixar_arquivo(url, destino, headers=None, timeout=300):
    h = {"User-Agent": user_agent()}
    h.update(headers or {})
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".parcial")
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    tmp.replace(destino)
    return destino


def q(txt):
    return urllib.parse.quote(str(txt))


# ---------------------------------------------------------------- créditos
CAMPOS_CREDITO = ["arquivo", "fonte", "id", "titulo", "autor", "licenca", "url_pagina", "url_arquivo", "tomada", "obs"]


def registrar_credito(proj, **dados):
    arq = Path(proj) / "03-midia" / "creditos.csv"
    arq.parent.mkdir(parents=True, exist_ok=True)
    novo = not arq.exists()
    with open(arq, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_CREDITO)
        if novo:
            w.writeheader()
        w.writerow({k: dados.get(k, "") for k in CAMPOS_CREDITO})


def ler_creditos(proj):
    arq = Path(proj) / "03-midia" / "creditos.csv"
    if not arq.exists():
        return []
    with open(arq, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- fontes (tipografia)
_SISTEMA = {
    "serif": ["Cinzel-Regular.ttf", "CormorantGaramond-SemiBold.ttf", "georgia.ttf", "Georgia.ttf", "times.ttf",
              "Times New Roman.ttf", "DejaVuSerif.ttf", "LiberationSerif-Regular.ttf"],
    "sans": ["Inter-Regular.ttf", "Montserrat-Regular.ttf", "segoeui.ttf", "arial.ttf", "Arial.ttf",
             "Helvetica.ttc", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
    "mono": ["consola.ttf", "cour.ttf", "Courier New.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf"],
}
_PASTAS_FONTES = [KIT / "fontes", Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts",
                  Path.home() / "AppData/Local/Microsoft/Windows/Fonts", Path("/Library/Fonts"),
                  Path("/System/Library/Fonts/Supplemental"), Path("/System/Library/Fonts"),
                  Path.home() / "Library/Fonts", Path("/usr/share/fonts"), Path.home() / ".fonts"]


def achar_fonte(pedido="serif"):
    """pedido: caminho .ttf/.otf, nome de arquivo, ou família 'serif' | 'sans' | 'mono'."""
    if pedido and Path(pedido).is_file():
        return str(Path(pedido))
    nomes = _SISTEMA.get(pedido, [pedido] + _SISTEMA["serif"])
    # 1) fontes que a pessoa colocou em fontes/ têm prioridade
    if (KIT / "fontes").exists() and pedido in _SISTEMA:
        proprias = sorted((KIT / "fontes").glob("*.[to]tf"))
        preferida = [f for f in proprias if pedido == "serif" and re.search(r"cinzel|cormorant|garamond|serif|playfair", f.name, re.I)
                     or pedido == "sans" and re.search(r"inter|montserrat|sans|roboto|lato|oswald", f.name, re.I)
                     or pedido == "mono" and re.search(r"mono|courier|code", f.name, re.I)]
        if preferida:
            return str(preferida[0])
    for nome in nomes:
        for pasta in _PASTAS_FONTES:
            if not pasta.exists():
                continue
            direto = pasta / nome
            if direto.exists():
                return str(direto)
            for achado in pasta.rglob(nome):
                return str(achado)
    raise SystemExit("Nenhuma fonte encontrada. Coloque um arquivo .ttf na pasta fontes/ do kit.")


def cor(hexa, alfa=255):
    h = hexa.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alfa)

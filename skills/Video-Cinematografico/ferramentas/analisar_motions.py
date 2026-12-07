"""Perícia de vídeos/motions de referência: mede cortes, transições, ritmo, movimento de câmera,
cor e sincronia com o som, e gera imagens para a IA OLHAR e descrever o que os números não pegam.

uso:
  python ferramentas/analisar_motions.py <pasta|arquivo|URL> [mais...] --projeto P [--nome meu_estilo]
                                         [--max-min 6] [--fps 15]

Saída em P/00-referencias/analise/:
  <video>.json            medidas de cada referência (tomadas, transições, movimento, cor, som)
  folha_<video>.png       1 quadro por tomada com tempo e duração (a IA abre e olha)
  transicoes_<video>.png  tiras de 5 quadros de cada transição que não é corte seco
  perfil_estilo.json      resumo de todas as referências + sugestão de montagem
  ANALISE.md              relatório legível
E uma cópia do perfil em conhecimento/estilos/<nome>.json para reaproveitar em outros vídeos.

Sem --projeto, salva em ./analise_referencias/.
URLs (YouTube etc.) são baixadas em 720p só para estudo, com yt-dlp. Não use o material baixado no vídeo.
"""
import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from comum import (EXT_VIDEO, KIT, achar_fonte, exe, info_midia, projeto, salvar_json, slug)

W, H = 128, 72
INCERTOS = ("zoom_transicao", "efeito")   # a imagem decide: transição de verdade ou câmera rápida?


# ------------------------------------------------------------------ leitura
def baixar_referencia(url, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    print("baixando referência (só para estudo):", url)
    saida = pasta / "%(title).60s [%(id)s].%(ext)s"
    cmd = [sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4",
           "-o", str(saida), "--no-playlist", "--print", "after_move:filepath", url]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit("yt-dlp falhou (instale com: python -m pip install yt-dlp)\n" + r.stderr[-1500:])
    return Path(r.stdout.strip().splitlines()[-1])


def ler_quadros(path, fps, max_s):
    cmd = [exe("ffmpeg"), "-v", "error", "-t", str(max_s), "-i", str(path),
           "-vf", f"fps={fps},scale={W}:{H}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def ler_audio(path, max_s, sr=16000):
    cmd = [exe("ffmpeg"), "-v", "error", "-t", str(max_s), "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr),
           "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    return np.frombuffer(r.stdout, np.float32) if r.returncode == 0 else np.zeros(0, np.float32)


def lufs(path, max_s):
    r = subprocess.run([exe("ffmpeg"), "-hide_banner", "-nostats", "-t", str(max_s), "-i", str(path), "-vn",
                        "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


# ------------------------------------------------------------------ medidas
def histos(q):
    b = (q // 64).astype(np.int32)                      # 4 níveis por canal -> 64 cores
    idx = b[..., 0] * 16 + b[..., 1] * 4 + b[..., 2]
    hs = np.stack([np.bincount(f.ravel(), minlength=64) for f in idx]).astype(np.float32)
    return hs / hs.sum(axis=1, keepdims=True)


_JANELA = np.outer(np.hanning(H), np.hanning(W)).astype(np.float32)


def desloc(a, b):
    """deslocamento (dx, dy) em pixels do conteúdo de a para b (+x = conteúdo foi para a direita)."""
    A = np.fft.fft2((a - a.mean()) * _JANELA)
    B = np.fft.fft2((b - b.mean()) * _JANELA)
    R = B * np.conj(A)
    R /= np.abs(R) + 1e-9
    r = np.fft.ifft2(R).real
    y, x = np.unravel_index(np.argmax(r), r.shape)
    if y > H // 2:
        y -= H
    if x > W // 2:
        x -= W
    return float(x), float(y)


def escala(a, b):
    """fator s em que zoom(a, s) ~ b  (s > 1 = aproximou / push-in)."""
    ia = Image.fromarray((a * 255).astype(np.uint8))
    ib = Image.fromarray((b * 255).astype(np.uint8))
    m = (slice(int(H * .15), int(H * .85)), slice(int(W * .15), int(W * .85)))
    melhor, erro_min = 1.0, 9e9
    for s in (0.92, 0.94, 0.955, 0.97, 0.98, 0.99, 1.0, 1.01, 1.02, 1.03, 1.045, 1.06, 1.08):
        if s >= 1:
            cw, ch = W / s, H / s
            z = ia.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
            e = np.abs(np.asarray(z, np.float32)[m] - np.asarray(ib, np.float32)[m]).mean()
        else:
            cw, ch = W * s, H * s
            z = ib.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))
            e = np.abs(np.asarray(z, np.float32)[m] - np.asarray(ia, np.float32)[m]).mean()
        if e < erro_min - 0.02:
            melhor, erro_min = s, e
    return melhor


def tarjas(gray):
    """linhas pretas fixas em cima/embaixo (letterbox)."""
    linhas = gray.mean(axis=(0, 2))
    n = 0
    while n < H // 3 and linhas[n] < 0.035 and linhas[H - 1 - n] < 0.035:
        n += 1
    return n


def kmeans(px, k=6, it=12, seed=1):
    rng = np.random.default_rng(seed)
    c = px[rng.choice(len(px), k, replace=False)]
    for _ in range(it):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            if (lab == j).any():
                c[j] = px[lab == j].mean(0)
    cont = np.bincount(lab, minlength=k) / len(px)
    ordem = np.argsort(-cont)
    return [("#%02X%02X%02X" % tuple(int(v) for v in c[j]), float(cont[j])) for j in ordem]


# ------------------------------------------------------------------ análise de um vídeo
def analisar(path, fps, max_s):
    inf = info_midia(path)
    q = ler_quadros(path, fps, max_s)
    n = len(q)
    if n < fps:
        raise SystemExit(f"vídeo curto demais ou ilegível: {path}")
    f = q.astype(np.float32) / 255
    gray = f.mean(axis=3)
    barra = tarjas(gray)
    miolo = gray[:, barra:H - barra] if barra else gray
    luma = miolo.mean(axis=(1, 2))
    hs = histos(q[:, barra:H - barra] if barra else q)
    hd = np.zeros(n, np.float32)
    hd[1:] = 0.5 * np.abs(hs[1:] - hs[:-1]).sum(1)
    pdif = np.zeros(n, np.float32)
    pdif[1:] = np.abs(miolo[1:] - miolo[:-1]).mean(axis=(1, 2))
    desvio = miolo.std(axis=(1, 2))
    chapado = desvio < 0.02                                  # quadro liso (preto, branco ou cor única)

    def dif(i, j, alinhar=False):
        """0 = mesma imagem, 1 = nada a ver (1 - correlação), com compensação de movimento opcional."""
        if chapado[i] or chapado[j]:
            return 0.0 if (chapado[i] and chapado[j]) else min(1.0, abs(luma[i] - luma[j]) * 4)
        a_, b_ = miolo[i], miolo[j]
        if alinhar:
            dx, dy = desloc(gray[i], gray[j])
            b_ = np.roll(b_, (-int(dy), -int(dx)), axis=(0, 1))
            m = (slice(abs(int(dy)), b_.shape[0] - abs(int(dy)) or None), slice(abs(int(dx)), W - abs(int(dx)) or None))
            a_, b_ = a_[m], b_[m]
        a_ = a_ - a_.mean()
        b_ = b_ - b_.mean()
        return float(1 - (a_ * b_).sum() / np.sqrt((a_ * a_).sum() * (b_ * b_).sum() + 1e-9))

    c = np.zeros(n, np.float32)
    for t in range(1, n):
        c[t] = max(dif(t - 1, t), 1.6 * hd[t] if not (chapado[t] or chapado[t - 1]) else 0.0)
    med_glob = float(np.median(c[1:])) if n > 2 else 0.0

    # --- cortes secos: pico isolado de mudança
    cortes = []
    for t in range(1, n):
        viz = np.concatenate([c[max(1, t - fps):t], c[t + 1:t + 1 + fps]])
        base = float(np.median(viz)) if viz.size else 0.0
        if c[t] > 0.3 and c[t] > 4.0 * base + 0.12:
            if not cortes or t - cortes[-1] > 2:
                cortes.append(t)

    # --- trechos pretos (fade / mergulho no preto)
    preto = (luma < 0.05) & chapado
    trans = []
    t = 0
    while t < n:
        if preto[t]:
            a = t
            while t < n and preto[t]:
                t += 1
            b = t - 1
            ia = a
            while ia > 0 and luma[ia - 1] > luma[ia] + 0.002 and not preto[ia - 1]:
                ia -= 1
            fb = b
            while fb < n - 1 and luma[fb + 1] > luma[fb] + 0.002:
                fb += 1
            if a == 0:
                tipo, q_ = "abre_do_preto", fb
            elif b == n - 1:
                tipo, q_ = "fecha_no_preto", ia
            else:
                tipo, q_ = "mergulho_preto", (a + b) // 2
            trans.append({"quadro": int(q_), "t": round(q_ / fps, 2), "tipo": tipo,
                          "dur": round((fb - ia + 1) / fps, 2), "de": round(ia / fps, 2), "ate": round(fb / fps, 2)})
            cortes = [x for x in cortes if not (ia - 2 <= x <= fb + 2)]
        t += 1
    zonas_pretas = [(int(x["de"] * fps) - 2, int(x["ate"] * fps) + 2) for x in trans]

    # --- flashes (sobe e volta rápido)
    flashes = []
    for t in range(2, n - 3):
        if luma[t] > 0.75 and luma[t] - max(luma[t - 2], luma[min(n - 1, t + 3)]) > 0.25:
            if not flashes or t - flashes[-1] > 3:
                flashes.append(t)

    # --- transições graduais: imagem muda muito em ~0,8 s, mesmo descontando o movimento de câmera
    k = max(3, int(round(fps * 0.4)))
    longo = np.zeros(n, np.float32)
    for t in range(k, n - k):
        longo[t] = dif(t - k, t + k, alinhar=True)
    def dif_camera(i, j):
        """como dif(), mas descontando também zoom de câmera (mesma cena aproximando/afastando)."""
        if chapado[i] or chapado[j]:
            return dif(i, j)
        dx, dy = desloc(gray[i], gray[j])
        bj = np.roll(gray[j], (-int(round(dy)), -int(round(dx))), axis=(0, 1))
        s_ = escala(gray[i], bj)
        if s_ == 1.0:
            return dif(i, j, alinhar=True)
        ia, ib = Image.fromarray((gray[i] * 255).astype(np.uint8)), Image.fromarray((bj * 255).astype(np.uint8))
        if s_ > 1:
            cw, ch = W / s_, H / s_
            za = np.asarray(ia.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)), np.float32)
            zb = np.asarray(ib, np.float32)
        else:
            cw, ch = W * s_, H * s_
            zb = np.asarray(ib.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2)), np.float32)
            za = np.asarray(ia, np.float32)
        m = (slice(int(H * .15), int(H * .85)), slice(int(W * .15), int(W * .85)))
        a_, b_ = za[m] - za[m].mean(), zb[m] - zb[m].mean()
        return float(1 - (a_ * b_).sum() / np.sqrt((a_ * a_).sum() * (b_ * b_).sum() + 1e-9))

    suave = np.convolve(c, np.ones(3) / 3, "same")
    elevado = (longo > 0.35) & (suave > max(0.02, 2.0 * med_glob))
    for t in np.where(elevado)[0]:                 # mesma cena com câmera andando não é transição
        if dif_camera(t - k, t + k) < 0.3:
            elevado[t] = False
    graduais, t = [], 0
    while t < n:
        if elevado[t]:
            a = t
            while t < n and elevado[t]:
                t += 1
            b = t - 1
            perto_corte = any(a - k <= x <= b + k for x in cortes)
            no_preto = any(za <= a <= zb or za <= b <= zb for za, zb in zonas_pretas)
            if not perto_corte and not no_preto and b - a >= 1:
                graduais.append((a, b))
        t += 1

    def classificar(a, b):
        a0, b0 = max(0, a - k // 2), min(n - 1, b + k // 2)
        trecho = luma[a0:b0 + 1]
        if trecho.max() > 0.85 and max(luma[a0], luma[b0]) < 0.7:
            return "flash_branco"
        dx = [desloc(gray[i], gray[i + 1])[0] for i in range(a0, b0)]
        if dx and np.mean(np.abs(dx)) > 5:
            return "chicote_esq" if np.mean(dx) < 0 else "chicote_dir"
        A, B, M = f[a0], f[b0], f[(a0 + b0) // 2]
        e_mix = np.abs(M - (A + B) / 2).mean()
        if e_mix < 0.7 * min(np.abs(M - A).mean(), np.abs(M - B).mean()):
            return "dissolver"
        s_ = [escala(gray[i], gray[min(b0, i + 2)]) for i in range(a0, b0, 2)]
        if s_ and abs(np.log(np.mean(s_))) > 0.015:
            return "zoom_transicao"
        return "efeito"

    trans += [{"quadro": int(x), "t": round(x / fps, 2), "tipo": "corte", "dur": 0.0} for x in cortes]
    for a, b in graduais:
        tipo = classificar(a, b)
        meio = (a + b) // 2
        item = {"quadro": int(meio), "t": round(meio / fps, 2), "tipo": tipo,
                "dur": round((b - a + 1 + k) / fps, 2), "de": round(a / fps, 2), "ate": round(b / fps, 2)}
        if tipo in INCERTOS:
            item["confirmar"] = True      # pode ser câmera rápida na mesma cena: a IA confere na tira
        trans.append(item)
    for fl in flashes:
        if not any(abs(fl - x["quadro"]) < 3 for x in trans):
            trans.append({"quadro": int(fl), "t": round(fl / fps, 2), "tipo": "flash_branco", "dur": round(3 / fps, 2)})
    trans.sort(key=lambda x: x["quadro"])

    # --- tomadas entre transições
    limites = [0] + [x["quadro"] for x in trans if 0 < x["quadro"] < n - 1 and not x.get("confirmar")
                     and x["tipo"] not in ("abre_do_preto", "fecha_no_preto")] + [n]
    tomadas = []
    passo = max(1, int(round(fps / 5)))
    for i in range(len(limites) - 1):
        a, b = limites[i], limites[i + 1]
        if b - a < max(2, int(0.25 * fps)) and tomadas:
            tomadas[-1]["fim_q"] = b
            continue
        tomadas.append({"ini_q": a, "fim_q": b})
    faixas = [(int(x["de"] * fps) - 1, int(x["ate"] * fps) + 1) for x in trans if x.get("de") is not None]
    for tm in tomadas:
        a, b = tm["ini_q"], tm["fim_q"]
        dur = (b - a) / fps
        for fa, fb in faixas:                   # mede o movimento só na parte "limpa" da tomada
            if fa <= a <= fb:
                a = min(fb + 1, b)
            if fa <= b <= fb:
                b = max(fa - 1, a)
        if b - a < 4:
            a, b = tm["ini_q"], tm["fim_q"]
        dxs, dys, ss = [], [], []
        for t in range(a + 2, b - 2 - passo, passo):
            dx, dy = desloc(gray[t], gray[t + passo])
            dxs.append(dx)
            dys.append(dy)
        segs = max(1e-6, passo / fps)
        vx = (np.median(dxs) / W / segs) if dxs else 0.0          # fração da largura por segundo
        vy = (np.median(dys) / H / segs) if dys else 0.0
        gz = int(min(fps, max(2, (b - a) // 2)))                  # zoom: compara quadros mais distantes
        for t in list(range(a + 1, b - 1 - gz, max(1, gz // 2)))[:10]:
            dx, dy = desloc(gray[t], gray[t + gz])
            alinhado = np.roll(gray[t + gz], (-int(round(dy)), -int(round(dx))), axis=(0, 1))
            ss.append(escala(gray[t], alinhado))
        zoom = (np.log(np.median(ss)) / (gz / fps)) if ss else 0.0  # log-escala por segundo
        agit = float(pdif[a + 1:b].mean()) if b - a > 2 else 0.0
        if zoom > 0.02:
            mov = "push_in"
        elif zoom < -0.02:
            mov = "pull_out"
        elif abs(vx) > 0.025 and abs(vx) >= abs(vy):
            mov = "pan_esq" if vx > 0 else "pan_dir"           # conteúdo vai p/ direita = câmera vai p/ esquerda
        elif abs(vy) > 0.025:
            mov = "tilt_cima" if vy > 0 else "tilt_baixo"
        elif agit > 0.02:
            mov = "movimento_interno"
        else:
            mov = "parado"
        meio = f[(a + b) // 2, barra:H - barra] if barra else f[(a + b) // 2]
        mx, mn = meio.max(axis=2), meio.min(axis=2)
        tm.update({"inicio": round(tm["ini_q"] / fps, 2), "fim": round(tm["fim_q"] / fps, 2), "dur": round(dur, 2), "movimento": mov,
                   "vel_x": round(float(vx), 3), "vel_y": round(float(vy), 3), "zoom_s": round(float(zoom), 3),
                   "luma": round(float(luma[a:b].mean()), 3),
                   "saturacao": round(float(((mx - mn) / (mx + 1e-6)).mean()), 3)})

    # --- cor geral
    amostras = np.concatenate([(f[(tm["ini_q"] + tm["fim_q"]) // 2, barra:H - barra] if barra
                                else f[(tm["ini_q"] + tm["fim_q"]) // 2]).reshape(-1, 3) for tm in tomadas])
    rng = np.random.default_rng(0)
    amostras = amostras[rng.choice(len(amostras), min(20000, len(amostras)), replace=False)] * 255
    paleta = kmeans(amostras.astype(np.float32))
    lum_px = amostras.mean(1) / 255
    escuro, claro = amostras[lum_px < 0.3], amostras[lum_px > 0.6]
    sombra_azul = float((escuro[:, 2] - escuro[:, 0]).mean() / 255) if len(escuro) > 50 else 0.0
    luz_quente = float((claro[:, 0] - claro[:, 2]).mean() / 255) if len(claro) > 50 else 0.0
    temp = float((amostras[:, 0] - amostras[:, 2]).mean() / 255)

    # --- som: cortes no tempo das batidas/efeitos
    som = {"lufs": None, "cortes_no_tempo_do_som": None, "picos_por_minuto": None}
    if inf["audio"]:
        y = ler_audio(path, max_s)
        if y.size > 16000:
            hop = 160
            env = np.sqrt(np.convolve(y ** 2, np.ones(hop) / hop, "same")[::hop] + 1e-9)
            le = np.log(env)
            onset = np.maximum(0, np.diff(le, prepend=le[0]))
            thr = onset.mean() + 2.5 * onset.std()
            picos = [i for i in range(1, len(onset) - 1)
                     if onset[i] > thr and onset[i] >= onset[i - 1] and onset[i] >= onset[i + 1]]
            pt = np.array(picos) * hop / 16000
            secos = [x["t"] for x in trans if x["tipo"] == "corte"]
            if secos and len(pt):
                perto = sum(1 for c in secos if np.min(np.abs(pt - c)) <= 0.1)
                som["cortes_no_tempo_do_som"] = round(perto / len(secos), 2)
            som["picos_por_minuto"] = round(len(picos) / (len(y) / 16000 / 60), 1)
        som["lufs"] = lufs(path, max_s)

    dur_total = n / fps
    return {
        "arquivo": str(path), "nome": Path(path).stem, "analisado_s": round(dur_total, 1),
        "fonte": {"w": inf["w"], "h": inf["h"], "fps": round(inf["fps"], 2), "dur": round(inf["dur"], 1)},
        "letterbox": (round((inf["w"] / max(1, inf["h"])) * H / (H - 2 * barra), 2) if barra else None),
        "tomadas": [{k2: v for k2, v in tm.items() if k2 not in ("ini_q", "fim_q")} for tm in tomadas],
        "transicoes": trans,
        "cor": {"paleta": [{"hex": h_, "pct": round(p, 3)} for h_, p in paleta],
                "luma_media": round(float(luma.mean()), 3), "contraste": round(float(miolo.std(axis=(1, 2)).mean()), 3),
                "saturacao": round(float(np.mean([t_["saturacao"] for t_ in tomadas])), 3),
                "temperatura": round(temp, 3), "sombra_azul": round(sombra_azul, 3), "luz_quente": round(luz_quente, 3)},
        "som": som,
        "_tiras": [(x["quadro"], x["tipo"]) for x in trans if x["tipo"] != "corte"],
        "_quadros": f,
    }


# ------------------------------------------------------------------ imagens para a IA olhar
def fonte_pil(tam):
    try:
        return ImageFont.truetype(achar_fonte("sans"), tam)
    except Exception:
        return ImageFont.load_default()


def quadro_em(path, t, largura=320):
    r = subprocess.run([exe("ffmpeg"), "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1",
                        "-vf", f"scale={largura}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    from io import BytesIO
    try:
        return Image.open(BytesIO(r.stdout)).convert("RGB")
    except Exception:
        return Image.new("RGB", (largura, largura * 9 // 16), (40, 40, 40))


def folha_tomadas(res, destino, maximo=80):
    tms = res["tomadas"]
    if len(tms) > maximo:
        idx = np.linspace(0, len(tms) - 1, maximo).round().astype(int)
        tms = [tms[i] for i in idx]
    cols, lw = 6, 320
    imgs = [quadro_em(res["arquivo"], (t["inicio"] + t["fim"]) / 2, lw) for t in tms]
    lh = imgs[0].height if imgs else 180
    linhas = (len(imgs) + cols - 1) // cols
    folha = Image.new("RGB", (cols * lw, linhas * (lh + 26) + 40), (18, 18, 20))
    d = ImageDraw.Draw(folha)
    ft, fp = fonte_pil(15), fonte_pil(20)
    d.text((8, 8), f"{res['nome'][:70]}  |  {len(res['tomadas'])} tomadas em {res['analisado_s']} s", fill=(240, 240, 240), font=fp)
    for i, (im, t) in enumerate(zip(imgs, tms)):
        x, y = (i % cols) * lw, 40 + (i // cols) * (lh + 26)
        folha.paste(im, (x, y))
        d.text((x + 4, y + lh + 4), f"{t['inicio']:.1f}s  {t['dur']:.1f}s  {t['movimento']}", fill=(220, 220, 220), font=ft)
    folha.save(destino)


def tiras_transicoes(res, fps, destino, maximo=24):
    tiras = res["_tiras"][:maximo]
    if not tiras:
        return False
    f = res["_quadros"]
    n = len(f)
    k = max(3, int(round(fps * 0.4)))
    tw, th = W * 2, H * 2
    folha = Image.new("RGB", (5 * tw + 170, len(tiras) * (th + 6) + 6), (18, 18, 20))
    d = ImageDraw.Draw(folha)
    ft = fonte_pil(15)
    for i, (q_, tipo) in enumerate(tiras):
        y = 6 + i * (th + 6)
        d.text((6, y + 4), f"{q_ / fps:.2f}s", fill=(240, 240, 240), font=ft)
        d.text((6, y + 26), tipo, fill=(230, 190, 90), font=ft)
        for j, off in enumerate(np.linspace(-k, k, 5).round().astype(int)):
            idx = int(np.clip(q_ + off, 0, n - 1))
            im = Image.fromarray((f[idx] * 255).astype(np.uint8)).resize((tw, th), Image.BILINEAR)
            folha.paste(im, (170 + j * tw, y))
    folha.save(destino)
    return True


# ------------------------------------------------------------------ perfil agregado
def perfil(resultados, nome):
    durs = np.array([t["dur"] for r in resultados for t in r["tomadas"]] or [3.0])
    todas = [x for r in resultados for x in r["transicoes"]]
    trans = [x for x in todas if not x.get("confirmar")]
    a_confirmar = [x for x in todas if x.get("confirmar")]
    total_min = sum(r["analisado_s"] for r in resultados) / 60
    tipos = {}
    for x in trans:
        tipos[x["tipo"]] = tipos.get(x["tipo"], 0) + 1
    tot_t = max(1, len(trans))
    movs = {}
    for r in resultados:
        for t in r["tomadas"]:
            movs[t["movimento"]] = movs.get(t["movimento"], 0) + t["dur"]
    tot_m = max(1e-6, sum(movs.values()))
    pal = {}
    for r in resultados:
        for p in r["cor"]["paleta"]:
            pal[p["hex"]] = pal.get(p["hex"], 0) + p["pct"] / len(resultados)
    cor_med = {k: float(np.mean([r["cor"][k] for r in resultados]))
               for k in ("luma_media", "contraste", "saturacao", "temperatura", "sombra_azul", "luz_quente")}
    lb = [r["letterbox"] for r in resultados if r["letterbox"]]
    sinc = [r["som"]["cortes_no_tempo_do_som"] for r in resultados if r["som"]["cortes_no_tempo_do_som"] is not None]
    lu = [r["som"]["lufs"] for r in resultados if r["som"]["lufs"] is not None]

    if cor_med["saturacao"] < 0.06:
        grade = "pb"
    elif cor_med["sombra_azul"] > 0.025 and cor_med["luz_quente"] > 0.03:
        grade = "cinematico"
    elif cor_med["saturacao"] < 0.2 and cor_med["temperatura"] > 0.03:
        grade = "antigo"
    elif cor_med["saturacao"] < 0.2:
        grade = "dessaturado"
    elif cor_med["temperatura"] > 0.06:
        grade = "quente"
    elif cor_med["temperatura"] < -0.02:
        grade = "frio"
    else:
        grade = "neutro"
    graduais = {k: v for k, v in tipos.items() if k not in ("corte", "abre_do_preto", "fecha_no_preto")}
    principal = max(graduais, key=graduais.get) if graduais else "dissolver"
    mov_ord = sorted(movs, key=movs.get, reverse=True)
    durs_g = [x["dur"] for x in trans if x["tipo"] != "corte" and x["dur"]]
    return {
        "nome": nome,
        "criado_em": datetime.date.today().isoformat(),
        "referencias": [Path(r["arquivo"]).name for r in resultados],
        "ritmo": {"minutos_analisados": round(total_min, 1),
                  "cortes_por_minuto": round(len(trans) / max(total_min, 1e-6), 1),
                  "tomada_s": {"media": round(float(durs.mean()), 2), "mediana": round(float(np.median(durs)), 2),
                               "p10": round(float(np.percentile(durs, 10)), 2),
                               "p90": round(float(np.percentile(durs, 90)), 2)}},
        "transicoes": {k: round(v / tot_t, 3) for k, v in sorted(tipos.items(), key=lambda kv: -kv[1])},
        "transicoes_a_confirmar": {"quantidade": len(a_confirmar),
                                   "obs": "zoom_transicao/efeito: pode ser transição de efeito OU câmera rápida "
                                          "na mesma cena. A IA olha transicoes_*.png e registra em notas_da_ia."},
        "transicao_gradual_dur_s": round(float(np.median(durs_g)), 2) if durs_g else 0.6,
        "movimento": {k: round(v / tot_m, 3) for k, v in sorted(movs.items(), key=lambda kv: -kv[1])},
        "cor": {"paleta": [{"hex": h_, "pct": round(p, 3)} for h_, p in sorted(pal.items(), key=lambda kv: -kv[1])[:8]],
                **{k: round(v, 3) for k, v in cor_med.items()}},
        "letterbox": round(float(np.median(lb)), 2) if lb else None,
        "som": {"lufs": round(float(np.median(lu)), 1) if lu else None,
                "cortes_no_tempo_do_som": round(float(np.mean(sinc)), 2) if sinc else None},
        "sugestao_montagem": {
            "tomada_alvo_s": round(float(np.clip(np.median(durs), 1.2, 8.0)), 2),
            "tomada_min_s": round(float(np.clip(np.percentile(durs, 10), 0.8, 4)), 2),
            "tomada_max_s": round(float(np.clip(np.percentile(durs, 90), 2.5, 12)), 2),
            "transicao_principal": principal,
            "proporcao_cortes_secos": round(tipos.get("corte", 0) / tot_t, 2),
            "movimentos_preferidos": [m for m in mov_ord if m not in ("movimento_interno",)][:4] or ["push_in"],
            "grade": grade,
            "letterbox": round(float(np.median(lb)), 2) if lb else None,
            "grao": 6,
            "vinheta": 0.35,
            "cortar_na_batida": bool(sinc and np.mean(sinc) >= 0.5),
        },
        "notas_da_ia": {
            "transicoes": "", "efeitos": "", "tipografia_e_textos": "", "motions": "", "som": "",
            "assinaturas": "", "o_que_NAO_copiar": "",
            "_instrucao": "A IA preenche olhando folha_*.png e transicoes_*.png. Descreva a TÉCNICA, nunca copie "
                          "logotipo, vinheta, personagem ou identidade do canal de referência.",
        },
    }


def relatorio(pf, resultados, destino):
    r = pf["ritmo"]
    s = pf["sugestao_montagem"]
    L = [f"# Análise de referências — {pf['nome']}", "",
         f"Referências: {', '.join(pf['referencias'])}  ({r['minutos_analisados']} min analisados)", "",
         "## Ritmo",
         f"- {r['cortes_por_minuto']} trocas de tomada por minuto",
         f"- tomada típica {r['tomada_s']['mediana']} s (10% mais curtas ≤ {r['tomada_s']['p10']} s, "
         f"10% mais longas ≥ {r['tomada_s']['p90']} s)", "",
         "## Transições (proporção)"]
    L += [f"- {k}: {v * 100:.0f}%" for k, v in pf["transicoes"].items()]
    L += [f"- duração típica das graduais: {pf['transicao_gradual_dur_s']} s",
          f"- a confirmar olhando as tiras (efeito/zoom rápido): {pf['transicoes_a_confirmar']['quantidade']}",
          "", "## Movimento de câmera (por tempo de tela)"]
    L += [f"- {k}: {v * 100:.0f}%" for k, v in pf["movimento"].items()]
    c = pf["cor"]
    sinc = pf["som"]["cortes_no_tempo_do_som"]
    sinc_txt = "—" if sinc is None else f"{sinc * 100:.0f}%"
    L += ["", "## Cor",
          "- paleta: " + ", ".join(f"{p['hex']} ({p['pct'] * 100:.0f}%)" for p in c["paleta"]),
          f"- brilho {c['luma_media']}, contraste {c['contraste']}, saturação {c['saturacao']}, temperatura {c['temperatura']}",
          f"- letterbox: {pf['letterbox'] or 'não'}", "", "## Som",
          f"- loudness: {pf['som']['lufs']} LUFS; cortes que caem num pico de som: "
          f"{sinc_txt}",
          "", "## Sugestão para a montagem",
          f"- tomada alvo {s['tomada_alvo_s']} s (entre {s['tomada_min_s']} e {s['tomada_max_s']} s)",
          f"- transição principal: {s['transicao_principal']}; cortes secos ≈ {s['proporcao_cortes_secos'] * 100:.0f}%",
          f"- movimentos: {', '.join(s['movimentos_preferidos'])}",
          f"- grade: {s['grade']}; letterbox: {s['letterbox'] or 'não'}; cortar na batida: {'sim' if s['cortar_na_batida'] else 'não'}",
          "", "## Para a IA completar (olhando as imagens)",
          "Abra folha_*.png e transicoes_*.png e preencha `notas_da_ia` em perfil_estilo.json: tipos de efeito, textos na tela, "
          "como os motions entram e saem, luz/grão, assinaturas. Os números acima são medidos; o olhar confirma.", ""]
    for rr in resultados:
        L.append(f"### {rr['nome']}: {len(rr['tomadas'])} tomadas, {len(rr['transicoes'])} transições")
    Path(destino).write_text("\n".join(L), encoding="utf-8")


# ------------------------------------------------------------------ principal
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entradas", nargs="+")
    ap.add_argument("--projeto", default="")
    ap.add_argument("--nome", default="")
    ap.add_argument("--max-min", type=float, default=6.0, help="analisa só os primeiros N minutos de cada vídeo")
    ap.add_argument("--fps", type=int, default=15)
    a = ap.parse_args()

    proj = projeto(a.projeto) if a.projeto else None
    saida = (proj / "00-referencias" / "analise") if proj else Path("analise_referencias").resolve()
    saida.mkdir(parents=True, exist_ok=True)
    arquivos = []
    for e in a.entradas:
        if re.match(r"https?://", e):
            arquivos.append(baixar_referencia(e, (proj / "00-referencias") if proj else saida))
            continue
        p = Path(e)
        if p.is_dir():
            arquivos += sorted(x for x in p.rglob("*") if x.suffix.lower() in EXT_VIDEO)
        elif p.exists():
            arquivos.append(p)
        else:
            print("ignorado (não existe):", e)
    if not arquivos:
        raise SystemExit("Nenhum vídeo para analisar.")

    resultados = []
    for arq in arquivos:
        print(f"analisando {arq.name} ...", flush=True)
        r = analisar(arq, a.fps, a.max_min * 60)
        base = slug(arq.stem, 40)
        folha_tomadas(r, saida / f"folha_{base}.png")
        tem_tiras = tiras_transicoes(r, a.fps, saida / f"transicoes_{base}.png")
        salvar_json(saida / f"{base}.json", {k: v for k, v in r.items() if not k.startswith("_")})
        resultados.append(r)
        print(f"   {len(r['tomadas'])} tomadas, {len(r['transicoes'])} transições"
              f"{' (tiras salvas)' if tem_tiras else ''}")

    nome = a.nome or (f"estilo_{proj.name}" if proj else "estilo_referencia")
    pf = perfil(resultados, slug(nome, 40).replace("-", "_"))
    salvar_json(saida / "perfil_estilo.json", pf)
    relatorio(pf, resultados, saida / "ANALISE.md")
    salvar_json(KIT / "conhecimento" / "estilos" / f"{pf['nome']}.json", pf)
    if proj:
        import json
        pj = proj / "projeto.json"
        d = json.loads(pj.read_text(encoding="utf-8"))
        d["estilo"] = pf["nome"]
        d["etapas"]["referencias"] = "analisada"
        pj.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nPronto:", saida)
    print("Agora a IA deve ABRIR as imagens folha_*.png e transicoes_*.png e completar notas_da_ia no perfil_estilo.json.")


if __name__ == "__main__":
    main()

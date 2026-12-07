"""Motions cinematográficos prontos (Pillow + FFmpeg, sem programa pago). Cores e fontes vêm de projeto.json > identidade.

uso:
  python ferramentas/motions.py <preset> --projeto P --texto "..." [--sub "..."] [--dur 5] [--alpha] [--tomada 7] [opções]
  python ferramentas/motions.py lote --projeto P        (renderiza todos os motions pedidos na decupagem)
  python ferramentas/motions.py galeria --projeto P     (uma amostra de cada preset, para escolher o visual)

presets:
  titulo       título do vídeo: letras se aproximam, linha fina cresce, brilho passa pelo texto
  capitulo     cartão de capítulo: rótulo pequeno + nome grande entre filetes   (--sub "CAPÍTULO I")
  data         carimbo de data/lugar no canto, máquina de escrever            (--texto "1177 antes de Cristo" --sub "Mediterrâneo")
  citacao      citação de estudo/fonte: palavras surgem uma a uma              (--texto "frase" --sub "Autor et al., 2013 — Revista")
  destaque     imagem (mapa, documento, artefato) com zoom até um ponto pulsando e rótulo
               (--fundo mapa.jpg --x 0.62 --y 0.41 --texto "Ugarit")
  linha_tempo  linha do tempo que se desenha com marcos       (--itens "-3000|3000 a.C.|Primeiras cidades;-1177|1177 a.C.|Colapso")
  numero       contador grande                               (--de 0 --ate 3200 --texto "anos de história" [--prefixo/--sufixo])
  legenda      tarja inferior com nome e função              (--texto "Dra. Fulana" --sub "Arqueóloga, Universidade X")

--alpha gera .mov com fundo transparente (para pôr por cima de uma tomada); sem --alpha gera .mp4 com fundo escuro.
--escurecer 0.5 (com --alpha) põe um véu escuro atrás do texto para ler sobre qualquer imagem.
"""
import argparse
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from comum import achar_fonte, cor, exe, ler_json, projeto, salvar_json, slug

DUR_PADRAO = {"titulo": 5.5, "capitulo": 4.5, "data": 4.5, "citacao": 0, "destaque": 6.5, "linha_tempo": 8.0,
              "numero": 4.5, "legenda": 5.0}
SOBRE_TELA = {"data", "legenda"}             # por padrão são sobreposição (alpha)


# ------------------------------------------------------------------ utilitários
def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def ease_in_out(x):
    x = min(1.0, max(0.0, x))
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def janela(t, ini, fim):
    """0 antes de ini, 1 depois de fim, suave no meio."""
    return ease_out((t - ini) / max(1e-6, fim - ini))


def saida(t, dur, d=0.7):
    return 1 - ease_in_out((t - (dur - d)) / d) if t > dur - d else 1.0


class Ctx:
    def __init__(self, W, H, ident, alpha, escurecer=0.0):
        self.W, self.H, self.alpha, self.escurecer = W, H, alpha, escurecer
        self.c_texto = ident.get("cor_texto", "#F3EEE4")
        self.c_dest = ident.get("cor_destaque", "#C9A45C")
        self.c_fundo = ident.get("cor_fundo", "#0B0B0D")
        self.f_tit = achar_fonte(ident.get("fonte_titulo", "serif"))
        self.f_txt = achar_fonte(ident.get("fonte_texto", "sans"))
        self._cache = {}
        self._fundo = None

    def fonte(self, qual, px):
        k = (qual, int(px))
        if k not in self._cache:
            self._cache[k] = ImageFont.truetype(self.f_tit if qual == "tit" else self.f_txt, int(px))
        return self._cache[k]

    def fundo(self):
        """fundo escuro com leve luz central (opaco) ou transparente (alpha)."""
        if self.alpha:
            img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
            if self.escurecer > 0:
                img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, int(255 * self.escurecer)))
            return img
        if self._fundo is None:
            y, x = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
            r = np.sqrt(((x - self.W / 2) / (self.W * 0.6)) ** 2 + ((y - self.H / 2) / (self.H * 0.7)) ** 2)
            base = np.array(cor(self.c_fundo)[:3], np.float32)
            luz = np.clip(1.25 - 0.55 * r, 0.6, 1.25)[..., None]
            arr = np.clip(base * luz + 4 * (1 - np.clip(r, 0, 1))[..., None], 0, 255).astype(np.uint8)
            self._fundo = Image.fromarray(arr, "RGB").convert("RGBA")
        return self._fundo.copy()


def camada(ctx):
    return Image.new("RGBA", (ctx.W, ctx.H), (0, 0, 0, 0))


def compor(base, cam, op=1.0):
    if op <= 0:
        return base
    if op < 1:
        a = cam.getchannel("A").point(lambda v: int(v * op))
        cam = cam.copy()
        cam.putalpha(a)
    return Image.alpha_composite(base, cam)


def largura_espacada(txt, fonte, esp):
    return sum(fonte.getlength(c) for c in txt) + esp * max(0, len(txt) - 1)


def texto_espacado(d, x_centro, y_base, txt, fonte, fill, esp, alinhar="centro"):
    total = largura_espacada(txt, fonte, esp)
    x = x_centro - total / 2 if alinhar == "centro" else x_centro
    for ch in txt:
        d.text((x, y_base), ch, font=fonte, fill=fill, anchor="ls")
        x += fonte.getlength(ch) + esp
    return total


def quebrar(txt, fonte, largura_max):
    palavras, linhas, atual = txt.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if fonte.getlength(teste) <= largura_max or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def brilho(img, caixa, pos, ctx, forca=0.55):
    """faixa de luz diagonal passando sobre os pixels do texto dentro de 'caixa'."""
    x0, y0, x1, y1 = [int(v) for v in caixa]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(ctx.W, x1), min(ctx.H, y1)
    if x1 <= x0 or y1 <= y0:
        return img
    reg = np.asarray(img.crop((x0, y0, x1, y1))).astype(np.float32)
    yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32)
    centro = x0 + (x1 - x0 + 400) * pos - 200
    banda = np.exp(-(((xx + x0) + 0.4 * yy - centro) / 70.0) ** 2) * forca
    msk = reg[..., 3:4] / 255.0
    reg[..., :3] = reg[..., :3] + (255 - reg[..., :3]) * banda[..., None] * msk
    img.paste(Image.fromarray(np.clip(reg, 0, 255).astype(np.uint8), "RGBA"), (x0, y0))
    return img


# ------------------------------------------------------------------ presets
def p_titulo(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    txt = a.texto.upper()
    f = ctx.fonte("tit", H * (0.085 if len(txt) < 22 else 0.065))
    esp_ini, esp_fim = f.size * 0.45, f.size * 0.14
    esp = esp_ini + (esp_fim - esp_ini) * ease_out(t / 2.8)
    linhas = quebrar(txt, f, W * 0.8) if largura_espacada(txt, f, esp_fim) > W * 0.82 else [txt]
    y = H * 0.5 - (len(linhas) - 1) * f.size * 0.62
    larg = 0
    for ln in linhas:
        larg = max(larg, texto_espacado(d, W / 2, y + f.size * 0.33, ln, f, cor(ctx.c_texto), esp))
        y += f.size * 1.2
    op = janela(t, 0.0, 1.3) * saida(t, dur, 0.9)
    deriva = -12 * ease_in_out((t - (dur - 0.9)) / 0.9) if t > dur - 0.9 else 0
    caixa = (W / 2 - larg / 2 - 20, H * 0.5 - f.size * 1.2 - (len(linhas) - 1) * f.size * 0.62,
             W / 2 + larg / 2 + 20, y - f.size * 0.6)
    if 0.9 < t < 3.0:
        cam = brilho(cam, caixa, (t - 0.9) / 2.1, ctx)
    # linha fina e subtítulo
    ly = y - f.size * 0.45
    lw = larg * 0.5 * janela(t, 0.8, 2.0)
    d2 = ImageDraw.Draw(cam)
    if lw > 2:
        d2.line([(W / 2 - lw / 2, ly), (W / 2 + lw / 2, ly)], fill=cor(ctx.c_dest), width=max(2, H // 400))
    if a.sub:
        fs = ctx.fonte("txt", H * 0.028)
        sub_cam = camada(ctx)
        texto_espacado(ImageDraw.Draw(sub_cam), W / 2, ly + fs.size * 2.0, a.sub.upper(), fs, cor(ctx.c_dest), fs.size * 0.35)
        cam = compor(cam, sub_cam, janela(t, 1.5, 2.5))
    if deriva:
        cam = cam.transform(cam.size, Image.AFFINE, (1, 0, 0, 0, 1, -deriva))
    return compor(img, cam, op)


def p_capitulo(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    fk = ctx.fonte("txt", H * 0.026)
    ft = ctx.fonte("tit", H * 0.075)
    kicker = (a.sub or "").upper()
    yk = H * 0.43
    if kicker:
        wk = texto_espacado(d, W / 2, yk, kicker, fk, cor(ctx.c_dest), fk.size * 0.5)
        filete = (W * 0.12) * janela(t, 0.2, 1.2)
        for s in (-1, 1):
            x0 = W / 2 + s * (wk / 2 + 24)
            d.line([(x0, yk - fk.size * 0.35), (x0 + s * filete, yk - fk.size * 0.35)], fill=cor(ctx.c_dest), width=2)
    linhas = quebrar(a.texto, ft, W * 0.78)
    y = H * 0.52 + ft.size * 0.4
    tit = camada(ctx)
    dt = ImageDraw.Draw(tit)
    for ln in linhas:
        dt.text((W / 2, y), ln, font=ft, fill=cor(ctx.c_texto), anchor="ms")
        y += ft.size * 1.15
    sobe = 18 * (1 - janela(t, 0.35, 1.4))
    tit = tit.transform(tit.size, Image.AFFINE, (1, 0, 0, 0, 1, -sobe))
    cam = compor(cam, tit, janela(t, 0.35, 1.4))
    return compor(img, cam, janela(t, 0, 0.5) * saida(t, dur, 0.8))


def p_data(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    f1 = ctx.fonte("tit", H * 0.056)
    f2 = ctx.fonte("txt", H * 0.025)
    mx, base = W * 0.07, H * 0.80          # acima da tarja do letterbox 2.39
    n = int(len(a.texto) * janela(t, 0.35, 0.35 + 0.045 * len(a.texto) + 0.3))
    alt = f1.size * 1.1 + (f2.size * 1.9 if a.sub else 0)
    barra = alt * janela(t, 0.0, 0.45)
    d.rectangle([mx, base - barra, mx + max(3, H // 270), base], fill=cor(ctx.c_dest))
    d.text((mx + 24, base - (f2.size * 1.9 if a.sub else 0) - f1.size * 0.15), a.texto[:n], font=f1, fill=cor(ctx.c_texto), anchor="ls")
    if a.sub:
        s = camada(ctx)
        texto_espacado(ImageDraw.Draw(s), mx + 26, base - f2.size * 0.25, a.sub.upper(), f2, cor(ctx.c_dest), f2.size * 0.28, "esq")
        cam = compor(cam, s, janela(t, 0.9, 1.6))
    sombra = cam.filter(ImageFilter.GaussianBlur(6))
    sombra = Image.merge("RGBA", (*Image.new("RGB", cam.size, (0, 0, 0)).split(), sombra.getchannel("A").point(lambda v: v * 0.7)))
    cam = Image.alpha_composite(sombra, cam)
    desliza = -30 * ease_in_out((t - (dur - 0.6)) / 0.6) if t > dur - 0.6 else 0
    if desliza:
        cam = cam.transform(cam.size, Image.AFFINE, (1, 0, -desliza, 0, 1, 0))
    return compor(img, cam, saida(t, dur, 0.6))


def p_citacao(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    f = ctx.fonte("tit", H * (0.052 if len(a.texto) < 140 else 0.042))
    linhas = quebrar(a.texto, f, W * 0.68)
    alt = len(linhas) * f.size * 1.3
    y0 = H / 2 - alt / 2 + f.size * 0.8
    fa = ctx.fonte("tit", H * 0.2)
    aspas = camada(ctx)
    ImageDraw.Draw(aspas).text((W * 0.16 + 10, y0 - f.size * 0.5), "“", font=fa, fill=cor(ctx.c_dest), anchor="ls")
    cam = compor(cam, aspas, janela(t, 0, 0.6) * 0.85)
    d = ImageDraw.Draw(cam)
    k = 0
    for i, ln in enumerate(linhas):
        x = W / 2 - f.getlength(ln) / 2
        for p in ln.split(" "):
            op = janela(t, 0.4 + k * 0.11, 0.4 + k * 0.11 + 0.35)
            if op > 0:
                c = cor(ctx.c_texto, int(255 * op))
                d.text((x, y0 + i * f.size * 1.3), p, font=f, fill=c, anchor="ls")
            x += f.getlength(p + " ")
            k += 1
    if a.sub:
        fs = ctx.fonte("txt", H * 0.026)
        s = camada(ctx)
        ImageDraw.Draw(s).text((W / 2, y0 + len(linhas) * f.size * 1.3 + fs.size * 1.2), "— " + a.sub, font=fs,
                               fill=cor(ctx.c_dest), anchor="ms")
        cam = compor(cam, s, janela(t, 0.4 + k * 0.11, 0.9 + k * 0.11))
    return compor(img, cam, saida(t, dur, 0.8))


def p_destaque(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    if not hasattr(ctx, "_img_fundo"):
        if not a.fundo or not Path(a.fundo).exists():
            raise SystemExit("destaque precisa de --fundo <imagem> (mapa, documento, foto de artefato).")
        im = Image.open(a.fundo).convert("RGB")
        s = max(W / im.width, H / im.height) * 1.0
        ctx._img_fundo = im.resize((int(im.width * s * 1.6), int(im.height * s * 1.6)), Image.LANCZOS)
        ctx._esc = s * 1.6
    big = ctx._img_fundo
    z = 1.0 + (a.zoom - 1.0) * ease_in_out(t / max(1, dur - 0.5))
    px, py = a.x * big.width, a.y * big.height
    vw, vh = big.width / 1.6 / z, big.height / 1.6 / z
    vw, vh = min(vw, big.width), min(vh, big.height)
    cx0, cy0 = big.width / 2, big.height / 2
    k = ease_in_out(t / max(1, dur - 0.5))
    cx = cx0 + (px - cx0) * k * 0.85
    cy = cy0 + (py - cy0) * k * 0.85
    cx = min(max(cx, vw / 2), big.width - vw / 2)
    cy = min(max(cy, vh / 2), big.height - vh / 2)
    box = (cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2)
    quadro = big.resize((W, H), Image.BILINEAR, box=box).convert("RGBA")
    y, x = np.mgrid[0:H:4, 0:W:4].astype(np.float32)
    r = np.sqrt(((x - W / 2) / W) ** 2 + ((y - H / 2) / H) ** 2)
    vin = Image.fromarray((np.clip((r - 0.25) * 1.6, 0, 0.75) * 255).astype(np.uint8)).resize((W, H))
    quadro = Image.alpha_composite(quadro, Image.merge("RGBA", (*Image.new("RGB", (W, H)).split(), vin)))
    sx = (px - box[0]) / (box[2] - box[0]) * W
    sy = (py - box[1]) / (box[3] - box[1]) * H
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    ap = janela(t, 0.6, 1.1)
    if ap > 0:
        cd = cor(ctx.c_dest)
        for fase in (0.0, 0.5):
            ciclo = ((t * 0.8 + fase) % 1.0)
            rr = 10 + 70 * ciclo
            d.ellipse([sx - rr, sy - rr, sx + rr, sy + rr], outline=(cd[0], cd[1], cd[2], int(255 * (1 - ciclo) * ap)), width=3)
        d.ellipse([sx - 9, sy - 9, sx + 9, sy + 9], fill=(cd[0], cd[1], cd[2], int(255 * ap)))
    if a.texto:
        fr = ctx.fonte("txt", H * 0.032)
        op = janela(t, 1.2, 1.8)
        lx = sx + (90 if sx < W * 0.7 else -90)
        ly = sy - 70
        d.line([(sx, sy), (lx, ly)], fill=cor(ctx.c_texto, int(220 * op)), width=2)
        tw = fr.getlength(a.texto.upper()) + 28
        x0 = lx if lx > sx else lx - tw
        d.rectangle([x0, ly - fr.size - 10, x0 + tw, ly + 8], fill=(0, 0, 0, int(170 * op)))
        d.text((x0 + 14, ly - 4), a.texto.upper(), font=fr, fill=cor(ctx.c_texto, int(255 * op)), anchor="ls")
    return compor(quadro, cam, 1.0)


def p_linha_tempo(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    itens = []
    for bloco in (a.itens or "").split(";"):
        partes = [p.strip() for p in bloco.split("|")]
        if partes and partes[0]:
            try:
                v = float(partes[0])
            except ValueError:
                v = float(len(itens))
            itens.append((v, partes[1] if len(partes) > 1 else partes[0], partes[2] if len(partes) > 2 else ""))
    if not itens:
        raise SystemExit('linha_tempo precisa de --itens "valor|rótulo|descrição;valor|rótulo|descrição"')
    vmin, vmax = min(i[0] for i in itens), max(i[0] for i in itens)
    x0, x1, yl = W * 0.1, W * 0.9, H * 0.55
    prog = janela(t, 0.3, dur - 2.2)
    xa = x0 + (x1 - x0) * prog
    d.line([(x0, yl), (xa, yl)], fill=cor(ctx.c_texto, 200), width=max(2, H // 360))
    fa = ctx.fonte("tit", H * 0.04)
    fd = ctx.fonte("txt", H * 0.022)
    for k, (v, rot, desc) in enumerate(sorted(itens)):
        xm = x0 + (x1 - x0) * ((v - vmin) / (vmax - vmin) if vmax > vmin else k / max(1, len(itens) - 1))
        if xa < xm - 1:
            continue
        chegou = (xa - xm) / (x1 - x0)
        op = ease_out(chegou * 12)
        ult = k == len(itens) - 1
        cdst = cor(ctx.c_dest, int(255 * op))
        rr = 7 + (4 * math.sin(t * 4) if ult and prog >= 1 else 0)
        d.ellipse([xm - rr, yl - rr, xm + rr, yl + rr], fill=cdst)
        cima = k % 2 == 0
        yt = yl - 34 if cima else yl + 34 + fa.size
        d.line([(xm, yl - (10 if cima else -10)), (xm, yt + (8 if cima else -fa.size - 8))], fill=cor(ctx.c_texto, int(120 * op)), width=1)
        d.text((xm, yt - (0 if cima else 0)), rot, font=fa, fill=cor(ctx.c_texto, int(255 * op)), anchor="ms")
        if desc:
            d.text((xm, yt + (fd.size * 1.4 if cima else fd.size * 1.4)), desc.upper(), font=fd,
                   fill=cor(ctx.c_dest, int(255 * op)), anchor="ms")
    return compor(img, cam, janela(t, 0, 0.4) * saida(t, dur, 0.8))


def formatar_numero(v, idioma, casas=0):
    s = f"{v:,.{casas}f}"
    if idioma.split("-")[0] in ("pt", "es", "de", "it", "pl", "cs", "fr", "ru"):
        sep = " " if idioma.startswith(("fr", "pl", "cs", "ru")) else "."
        s = s.replace(",", "§").replace(".", ",").replace("§", sep)
    return s


def p_numero(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    v = a.de + (a.ate - a.de) * ease_out((t - 0.3) / 2.3)
    casas = 0 if float(a.ate).is_integer() and float(a.de).is_integer() else 1
    txt = f"{a.prefixo}{formatar_numero(v, ctx.idioma, casas)}{a.sufixo}"
    f = ctx.fonte("tit", H * 0.17)
    d.text((W / 2, H * 0.53), txt, font=f, fill=cor(ctx.c_texto), anchor="ms")
    lw = W * 0.18 * janela(t, 0.4, 1.6)
    d.line([(W / 2 - lw, H * 0.6), (W / 2 + lw, H * 0.6)], fill=cor(ctx.c_dest), width=max(2, H // 360))
    if a.texto:
        fs = ctx.fonte("txt", H * 0.032)
        s = camada(ctx)
        texto_espacado(ImageDraw.Draw(s), W / 2, H * 0.6 + fs.size * 2.0, a.texto.upper(), fs, cor(ctx.c_dest), fs.size * 0.3)
        cam = compor(cam, s, janela(t, 1.0, 1.8))
    return compor(img, cam, janela(t, 0, 0.4) * saida(t, dur, 0.7))


def p_legenda(t, dur, ctx, a):
    W, H = ctx.W, ctx.H
    img = ctx.fundo()
    cam = camada(ctx)
    d = ImageDraw.Draw(cam)
    f1 = ctx.fonte("txt", H * 0.04)
    f2 = ctx.fonte("txt", H * 0.025)
    x, y = W * 0.07, H * 0.77
    larg = max(f1.getlength(a.texto), f2.getlength(a.sub or "")) + 60
    k = janela(t, 0, 0.6)
    d.rectangle([x, y - f1.size * 1.3, x + larg * k, y + (f2.size * 1.6 if a.sub else 10)], fill=(0, 0, 0, 150))
    d.rectangle([x, y - f1.size * 1.3, x + 6, y + (f2.size * 1.6 if a.sub else 10)], fill=cor(ctx.c_dest))
    tx = camada(ctx)
    dt = ImageDraw.Draw(tx)
    dt.text((x + 26, y - f1.size * 0.25), a.texto, font=f1, fill=cor(ctx.c_texto), anchor="ls")
    if a.sub:
        dt.text((x + 26, y + f2.size * 1.05), a.sub, font=f2, fill=cor(ctx.c_dest), anchor="ls")
    cam = compor(cam, tx, janela(t, 0.35, 0.9))
    return compor(img, cam, saida(t, dur, 0.6))


PRESETS = {"titulo": p_titulo, "capitulo": p_capitulo, "data": p_data, "citacao": p_citacao, "destaque": p_destaque,
           "linha_tempo": p_linha_tempo, "numero": p_numero, "legenda": p_legenda}


# ------------------------------------------------------------------ render
def renderizar(preset, a, ctx, fps, destino):
    dur = a.dur or DUR_PADRAO[preset] or (2.8 + 0.3 * len(a.texto.split()))
    n = int(round(dur * fps))
    destino.parent.mkdir(parents=True, exist_ok=True)
    if ctx.alpha:
        enc = ["-c:v", "png", "-pix_fmt", "rgba", str(destino.with_suffix(".mov"))]
    else:
        enc = ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", str(destino.with_suffix(".mp4"))]
    proc = subprocess.Popen([exe("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
                             "-s", f"{ctx.W}x{ctx.H}", "-r", str(fps), "-i", "-", *enc], stdin=subprocess.PIPE)
    f = PRESETS[preset]
    for i in range(n):
        quadro = f(i / fps, dur, ctx, a)
        if not ctx.alpha:
            quadro = quadro.convert("RGB").convert("RGBA")
        proc.stdin.write(quadro.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg falhou ao gravar o motion")
    return destino.with_suffix(".mov" if ctx.alpha else ".mp4"), dur


def contexto(proj, alpha, escurecer, largura=0, altura=0):
    pj = ler_json(proj / "projeto.json") if proj else {"formato": {"largura": 1920, "altura": 1080, "fps": 30},
                                                        "identidade": {}, "idioma": "pt-BR"}
    W = largura or pj["formato"]["largura"]
    H = altura or pj["formato"]["altura"]
    ctx = Ctx(W, H, pj.get("identidade", {}), alpha, escurecer)
    ctx.idioma = pj.get("idioma", "pt-BR")
    return ctx, pj["formato"]["fps"]


def args_motion(**kw):
    base = dict(texto="", sub="", dur=0.0, fundo="", x=0.5, y=0.5, zoom=1.35, itens="", de=0.0, ate=100.0,
                prefixo="", sufixo="")
    base.update(kw)
    return argparse.Namespace(**base)


def cmd_lote(proj):
    arq = proj / "04-montagem" / "decupagem.json"
    dec = ler_json(arq)
    feitos = 0
    for t in dec["tomadas"]:
        dur_t = t["fim"] - t["inicio"]
        for s in t.get("sobreposicoes", []):
            if s.get("arquivo") or s.get("motion") not in PRESETS:
                continue
            preset = s["motion"]
            em = float(s.get("em", 0.3))
            dur = max(2.0, min(DUR_PADRAO[preset] or 6, dur_t - em))
            a = args_motion(texto=s.get("texto", ""), sub=s.get("sub", ""), dur=dur, fundo=s.get("fundo", ""),
                            x=s.get("x", 0.5), y=s.get("y", 0.5), itens=s.get("itens", ""),
                            de=float(s.get("de", 0)), ate=float(s.get("ate", 100)))
            if preset == "destaque" and not a.fundo:
                print(f"tomada {t['id']}: destaque sem 'fundo' (imagem) — pulei"); continue
            esc = 0.0 if preset in SOBRE_TELA else float(s.get("escurecer", 0.55))
            ctx, fps = contexto(proj, True, esc)
            nome = f"{preset}_t{t['id']}_{slug(s.get('texto', '') or preset, 24)}"
            out, _ = renderizar(preset, a, ctx, fps, proj / "03-midia" / "motion" / nome)
            s["arquivo"] = out.relative_to(proj).as_posix()
            feitos += 1
            print(f"tomada {t['id']}: {preset} -> {s['arquivo']} ({dur:.1f} s)")
            salvar_json(arq, dec)
    print(f"{feitos} motion(s) renderizado(s).")


def cmd_galeria(proj):
    pasta = (proj / "03-midia" / "motion" / "_galeria") if proj else Path("galeria_motions").resolve()
    amostras = {
        "titulo": args_motion(texto="O Colapso da Idade do Bronze", sub="o que a ciência descobriu"),
        "capitulo": args_motion(texto="Os Povos do Mar", sub="Capítulo II"),
        "data": args_motion(texto="1177 antes de Cristo", sub="Mediterrâneo Oriental"),
        "citacao": args_motion(texto="A seca durou mais de três séculos e coincidiu com o colapso das cidades.",
                               sub="Kaniewski et al., 2013 — PLOS ONE"),
        "linha_tempo": args_motion(itens="-3000|3000 a.C.|Primeiras cidades;-1600|1600 a.C.|Auge;-1177|1177 a.C.|Colapso;-800|800 a.C.|Recomeço"),
        "numero": args_motion(de=0, ate=3200, texto="anos de seca"),
        "legenda": args_motion(texto="Nome do Especialista", sub="Arqueólogo, Universidade"),
    }
    from PIL import Image as _I
    miniaturas = []
    for preset, a in amostras.items():
        ctx, fps = contexto(proj, preset in SOBRE_TELA, 0.0, 960 if not proj else 0, 540 if not proj else 0)
        out, dur = renderizar(preset, a, ctx, fps, pasta / preset)
        r = subprocess.run([exe("ffmpeg"), "-v", "error", "-ss", f"{dur * 0.62:.2f}", "-i", str(out), "-frames:v", "1",
                            "-vf", "scale=480:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        from io import BytesIO
        m = _I.open(BytesIO(r.stdout)).convert("RGBA")
        bg = _I.new("RGBA", m.size, (70, 90, 110, 255))
        miniaturas.append((preset, _I.alpha_composite(bg, m).convert("RGB")))
        print("amostra:", out)
    lw, lh = miniaturas[0][1].size
    folha = _I.new("RGB", (lw * 4, (lh + 30) * 2), (18, 18, 20))
    d = ImageDraw.Draw(folha)
    for i, (nome, m) in enumerate(miniaturas):
        x, y = (i % 4) * lw, (i // 4) * (lh + 30)
        folha.paste(m, (x, y))
        d.text((x + 6, y + lh + 6), nome, fill=(230, 230, 230))
    folha.save(pasta / "galeria.png")
    print("folha:", pasta / "galeria.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("preset", choices=list(PRESETS) + ["lote", "galeria"])
    ap.add_argument("--projeto", default="")
    ap.add_argument("--texto", default="")
    ap.add_argument("--sub", default="")
    ap.add_argument("--dur", type=float, default=0.0)
    ap.add_argument("--alpha", action="store_true")
    ap.add_argument("--escurecer", type=float, default=0.0)
    ap.add_argument("--fundo", default="")
    ap.add_argument("--x", type=float, default=0.5)
    ap.add_argument("--y", type=float, default=0.5)
    ap.add_argument("--zoom", type=float, default=1.35)
    ap.add_argument("--itens", default="")
    ap.add_argument("--de", type=float, default=0.0)
    ap.add_argument("--ate", type=float, default=100.0)
    ap.add_argument("--prefixo", default="")
    ap.add_argument("--sufixo", default="")
    ap.add_argument("--tomada", type=int)
    ap.add_argument("--em", type=float, default=0.3, help="com --alpha e --tomada: segundos após o início da tomada")
    ap.add_argument("--saida", default="")
    a = ap.parse_args()
    proj = projeto(a.projeto) if a.projeto else None
    if a.preset == "lote":
        if not proj:
            raise SystemExit("lote precisa de --projeto")
        return cmd_lote(proj)
    if a.preset == "galeria":
        return cmd_galeria(proj)
    alpha = a.alpha or (a.preset in SOBRE_TELA and not a.saida.endswith(".mp4"))
    ctx, fps = contexto(proj, alpha, a.escurecer)
    nome = a.saida or f"{a.preset}_{slug(a.texto or a.preset, 30)}"
    destino = Path(nome) if (a.saida and not proj) else ((proj / "03-midia" / "motion" / Path(nome).stem) if proj else Path(nome).resolve())
    out, dur = renderizar(a.preset, a, ctx, fps, destino)
    print(f"motion: {out}  ({dur:.1f} s, {'transparente' if alpha else 'fundo próprio'})")
    if proj and a.tomada:
        arq = proj / "04-montagem" / "decupagem.json"
        dec = ler_json(arq)
        rel = out.relative_to(proj).as_posix()
        for t in dec["tomadas"]:
            if t["id"] == a.tomada:
                if alpha:
                    t.setdefault("sobreposicoes", []).append({"motion": a.preset, "texto": a.texto, "arquivo": rel, "em": a.em})
                else:
                    t["fonte"], t["tipo"], t["de"] = rel, "motion", 0.0
        salvar_json(arq, dec)
        print(f"tomada {a.tomada} atualizada.")


if __name__ == "__main__":
    main()

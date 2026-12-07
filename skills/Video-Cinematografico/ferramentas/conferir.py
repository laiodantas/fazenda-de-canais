"""Travas de qualidade. ANTES do render final, os erros precisam estar em zero.

uso:
  python ferramentas/conferir.py antes  --projeto P     (decupagem: buracos, mídia faltando, cena repetida, créditos...)
  python ferramentas/conferir.py depois --projeto P [--video arquivo.mp4]
        (duração, quadros pretos/congelados, loudness e folha de quadros 05-entrega/_conferencia/folha_final.png
         que a IA DEVE abrir e olhar antes de entregar)
"""
import argparse
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from comum import achar_fonte, exe, info_midia, ler_creditos, ler_json, licenca_comercial_ok, projeto


def antes(proj):
    dec = ler_json(proj / "04-montagem" / "decupagem.json")
    tms = sorted(dec["tomadas"], key=lambda t: t["inicio"])
    erros, avisos = [], []
    creditos = {c["arquivo"]: c for c in ler_creditos(proj)}
    narr = proj / dec.get("audio", {}).get("narracao", "02-audio/narracao.wav")
    dur_narr = info_midia(narr)["dur"] if narr.exists() else 0
    if not narr.exists():
        erros.append("sem narração em 02-audio/narracao.wav")
    usos = {}
    for i, t in enumerate(tms):
        d = t["fim"] - t["inicio"]
        rot = f"tomada {t['id']} ({t['inicio']:.1f}s)"
        if d <= 0:
            erros.append(f"{rot}: fim antes do início")
        elif d < 0.5:
            erros.append(f"{rot}: dura {d:.2f}s (curta demais)")
        elif d < 0.9:
            avisos.append(f"{rot}: dura {d:.2f}s (rápida; confira se é intencional)")
        if i > 0:
            buraco = t["inicio"] - tms[i - 1]["fim"]
            if abs(buraco) > 0.04:
                erros.append(f"{rot}: {'buraco' if buraco > 0 else 'sobreposição'} de {abs(buraco):.2f}s com a anterior")
        tr = t.get("transicao", "corte")
        dt = float(t.get("dur_transicao") or 0)
        if tr not in ("corte", "abre_preto", "", None) and i > 0:
            if dt <= 0:
                erros.append(f"{rot}: transição '{tr}' sem dur_transicao")
            elif dt > 0.45 * min(d, tms[i - 1]["fim"] - tms[i - 1]["inicio"]):
                avisos.append(f"{rot}: transição de {dt}s longa para tomadas tão curtas (vai ser encurtada)")
        f = t.get("fonte")
        if not f:
            erros.append(f"{rot}: sem mídia (fonte vazia) — fala: \"{t.get('fala', '')[:60]}\"")
            continue
        arq = proj / f
        if not arq.exists():
            erros.append(f"{rot}: arquivo não existe: {f}")
            continue
        if f.startswith("03-midia/") and not f.startswith(("03-midia/motion/", "03-midia/proprio/")):
            c = creditos.get(f)
            if not c:
                erros.append(f"{rot}: {f} sem registro de fonte/licença em 03-midia/creditos.csv "
                             "(baixe pelas ferramentas do kit ou mova material SEU para 03-midia/proprio/)")
            elif not licenca_comercial_ok(c["licenca"]) and "autoriza" not in c["licenca"].lower():
                erros.append(f"{rot}: {f} tem licença '{c['licenca']}' (NC/ND) — proibida em canal monetizado")
            elif c["fonte"].startswith("youtube") and "creative commons" not in c["licenca"].lower() and "autoriza" not in c["licenca"].lower():
                erros.append(f"{rot}: trecho do YouTube sem licença Creative Commons nem autorização registrada")
        inf = info_midia(arq)
        if not inf["imagem"] and t.get("tipo") != "motion":
            de = float(t.get("de", 0) or 0)
            vel = float(t.get("velocidade", 1) or 1)
            fim_uso = de + d * vel
            if inf["dur"] - de < d * vel * 0.6:
                avisos.append(f"{rot}: vídeo de origem curto ({inf['dur'] - de:.1f}s a partir de 'de' para {d:.1f}s de tela)")
            for (a0, a1, outro) in usos.get(f, []):
                if de < a1 and a0 < fim_uso:
                    erros.append(f"{rot}: CENA REPETIDA — mesmo trecho de {f} já usado na tomada {outro}")
                    break
            else:
                if usos.get(f):
                    avisos.append(f"{rot}: outro trecho de {f} (já usado na tomada {usos[f][0][2]}); confira se não parece repetido")
            usos.setdefault(f, []).append((de, fim_uso, t["id"]))
        elif inf["imagem"]:
            if usos.get(f):
                (erros if usos[f][-1][2] == tms[i - 1]["id"] else avisos).append(
                    f"{rot}: imagem {f} repetida (já na tomada {usos[f][-1][2]})")
            usos.setdefault(f, []).append((0, 0, t["id"]))
        if inf["w"] and inf["w"] < dec["formato"]["largura"] * 0.5 and not inf["imagem"]:
            avisos.append(f"{rot}: resolução baixa ({inf['w']}x{inf['h']}) para {dec['formato']['largura']}p")
        for s in t.get("sobreposicoes", []):
            if s.get("motion") and not s.get("arquivo"):
                avisos.append(f"{rot}: motion '{s['motion']}' pedido mas não renderizado (motions.py lote)")
            elif s.get("arquivo"):
                pa = proj / s["arquivo"]
                if not pa.exists():
                    erros.append(f"{rot}: sobreposição não existe: {s['arquivo']}")
                else:
                    sobra = d - float(s.get("em", 0)) - info_midia(pa)["dur"]
                    if sobra < -0.3:
                        avisos.append(f"{rot}: motion '{Path(s['arquivo']).name}' é {-sobra:.1f}s mais longo que a tomada (vai cortar)")
    if tms and dur_narr and tms[-1]["fim"] < dur_narr - 0.2:
        erros.append(f"decupagem termina em {tms[-1]['fim']:.1f}s mas a narração vai até {dur_narr:.1f}s")
    if tms and abs(tms[0]["inicio"]) > 0.01:
        erros.append(f"a primeira tomada começa em {tms[0]['inicio']}s (deve começar em 0)")
    au = dec.get("audio", {})
    if not au.get("musica"):
        avisos.append("sem trilha musical (audio > musica). Vídeo cinematográfico pede trilha; veja guias/05-midia-e-direitos.md")
    elif not (proj / au["musica"]).exists():
        erros.append(f"música não encontrada: {au['musica']}")
    W, H = dec["formato"]["largura"], dec["formato"]["altura"]
    if dec.get("acabamento", {}).get("letterbox") and H > W:
        avisos.append("letterbox em vídeo vertical não faz sentido; use null")
    tipos = {}
    for t in tms:
        tipos[t.get("tipo") or "?"] = tipos.get(t.get("tipo") or "?", 0) + 1
    print(f"{len(tms)} tomadas, {tms[-1]['fim'] / 60:.1f} min | tipos: {tipos}")
    for a in avisos:
        print("AVISO:", a)
    for e in erros:
        print("ERRO: ", e)
    print(f"\n{len(erros)} erro(s), {len(avisos)} aviso(s).", "Pode renderizar o final." if not erros else
          "Corrija os erros antes do render final (a prévia funciona mesmo assim).")
    return not erros


def detectar(video, filtro, padrao):
    r = subprocess.run([exe("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-vf", filtro, "-an", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    return re.findall(padrao, r.stderr)


def folha_final(video, destino, dur):
    passo = max(2.0, dur / 48)
    W, H = 320, 180
    tempos = list(np.arange(0.5, max(0.6, dur - 0.3), passo))
    quadros = []
    for t in tempos:                      # busca exata em cada tempo (o filtro fps erra perto do fim do arquivo)
        r = subprocess.run([exe("ffmpeg"), "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
                            "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True)
        if len(r.stdout) >= W * H * 3:
            quadros.append((t, np.frombuffer(r.stdout[:W * H * 3], np.uint8).reshape(H, W, 3)))
    cols = 8
    linhas = max(1, (len(quadros) + cols - 1) // cols)
    img = Image.new("RGB", (cols * W, linhas * (H + 20)), (18, 18, 20))
    d = ImageDraw.Draw(img)
    try:
        ft = ImageFont.truetype(achar_fonte("sans"), 14)
    except Exception:
        ft = ImageFont.load_default()
    for i, (t, fr) in enumerate(quadros):
        x, y = (i % cols) * W, (i // cols) * (H + 20)
        img.paste(Image.fromarray(fr), (x, y))
        d.text((x + 4, y + H + 2), f"{int(t // 60)}:{t % 60:04.1f}", fill=(220, 220, 220), font=ft)
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino)


def depois(proj, video):
    pj = ler_json(proj / "projeto.json")
    dec = ler_json(proj / "04-montagem" / "decupagem.json")
    video = Path(video) if video else proj / "05-entrega" / f"{pj['slug']}.mp4"
    if not video.exists():
        raise SystemExit(f"vídeo não encontrado: {video}")
    inf = info_midia(video)
    esperado = dec["tomadas"][-1]["fim"] - dec["tomadas"][0]["inicio"]
    erros, avisos = [], []
    print(f"vídeo: {video.name}  {inf['w']}x{inf['h']} {inf['fps']:.0f}fps  {inf['dur'] / 60:.2f} min  áudio: {inf['audio']}")
    if "_previa" not in video.name and "_trecho" not in video.name and abs(inf["dur"] - esperado) > 0.5:
        erros.append(f"duração {inf['dur']:.1f}s difere da decupagem ({esperado:.1f}s)")
    if not inf["audio"]:
        erros.append("vídeo sem áudio")
    pretos_ok = [t["inicio"] for t in dec["tomadas"] if t.get("transicao") in ("preto", "abre_preto")]
    for ini, fim in detectar(video, "blackdetect=d=0.4:pix_th=0.08", r"black_start:([\d.]+) black_end:([\d.]+)"):
        ini, fim = float(ini), float(fim)
        if ini < 1.6 or fim > inf["dur"] - 2.0 or any(abs(p - (ini + fim) / 2) < 1.2 for p in pretos_ok):
            continue
        erros.append(f"tela preta não planejada de {ini:.1f}s a {fim:.1f}s")
    for ini in detectar(video, "freezedetect=n=0.002:d=3", r"freeze_start: ([\d.]+)"):
        avisos.append(f"imagem congelada por 3 s ou mais a partir de {float(ini):.1f}s (vídeo de origem curto?)")
    r = subprocess.run([exe("ffmpeg"), "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    i_ = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    if i_:
        lufs = float(i_[-1])
        print(f"loudness: {lufs} LUFS (YouTube: -14 ±1)" + (f", pico {tp[-1]} dBFS" if tp else ""))
        if abs(lufs + 14) > 1.5:
            avisos.append(f"loudness {lufs} LUFS longe de -14")
        if tp and float(tp[-1]) > -0.5:
            avisos.append(f"pico {tp[-1]} dBFS: risco de distorção")
    folha = proj / "05-entrega" / "_conferencia" / f"folha_{video.stem}.png"
    folha_final(video, folha, inf["dur"])
    for a in avisos:
        print("AVISO:", a)
    for e in erros:
        print("ERRO: ", e)
    print(f"\nfolha de quadros: {folha}\nA IA deve ABRIR essa imagem e conferir: imagem casa com a fala? algo repetido? "
          "texto legível? marca d'água? quadro feio?")
    return not erros


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["antes", "depois"])
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--video", default="")
    a = ap.parse_args()
    proj = projeto(a.projeto)
    ok = antes(proj) if a.cmd == "antes" else depois(proj, a.video)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()

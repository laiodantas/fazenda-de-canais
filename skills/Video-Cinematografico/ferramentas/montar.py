"""Renderiza o vídeo a partir de 04-montagem/decupagem.json.

uso:
  python ferramentas/montar.py --projeto P --previa            (meia resolução, rápido, tomadas sem mídia viram cartão cinza)
  python ferramentas/montar.py --projeto P --previa --de 60 --ate 120   (só um trecho)
  python ferramentas/montar.py --projeto P                     (final em resolução cheia -> 05-entrega/<slug>.mp4)

Cada tomada vira um clipe guardado em 04-montagem/_render/ (cache): trocar UMA tomada re-renderiza só ela.

Campos de cada tomada (decupagem.json > tomadas[]):
  inicio, fim            segundos na linha do tempo (casados com a narração)
  tipo                   video | imagem | motion
  fonte                  caminho relativo ao projeto (03-midia/...)
  de                     segundo de início dentro do vídeo de origem
  velocidade             1.0 normal, 0.5 câmera lenta (vídeo)
  movimento              push_in | pull_out | pan_dir | pan_esq | tilt_cima | tilt_baixo | nenhum | auto
  intensidade            multiplica o movimento (padrão 1.0)
  transicao              transição de ENTRADA: corte | dissolver | preto | branco | chicote_esq | chicote_dir | zoom |
                         desfoque | luz | abre_preto (ou qualquer nome do xfade do FFmpeg)
  dur_transicao          segundos (0,3 a 1,2 costuma ficar bom)
  sobreposicoes          [{"arquivo": "03-midia/motion/x.mov", "em": 0.3}]  (motions transparentes por cima)
  efeitos                [{"som": "impacto" | "whoosh" | "02-audio/efeitos/x.wav", "em": 0.0, "db": -12}]
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

from comum import (EXT_IMAGEM, KIT, achar_fonte, decodificar_audio, exe, info_midia, ler_json, projeto, rodar,
                   salvar_json, salvar_wav)

XFADE = {"dissolver": "fade", "preto": "fadeblack", "branco": "fadewhite", "chicote_esq": "smoothleft",
         "chicote_dir": "smoothright", "zoom": "zoomin", "desfoque": "hblur", "luz": "fadewhite", "cinza": "fadegrays",
         "radial": "radial", "cortina": "horzopen"}
SEM_TRANSICAO = {"corte", "abre_preto", "", None}
GRADES = {
    "neutro": "eq=contrast=1.04:saturation=1.0",
    "cinematico": "colorbalance=rs=-0.04:gs=-0.01:bs=0.07:rh=0.07:gh=0.02:bh=-0.06,eq=contrast=1.08:saturation=0.95:gamma=0.98",
    "frio": "colorbalance=rs=-0.06:bs=0.07:rm=-0.03:bm=0.04,eq=contrast=1.06:saturation=0.85",
    "quente": "colorbalance=rs=0.05:bs=-0.06:rm=0.05:bm=-0.04:rh=0.03:bh=-0.03,eq=contrast=1.07:saturation=1.04",
    "epico": "colorbalance=rs=-0.03:bs=0.05:rh=0.08:bh=-0.07,eq=contrast=1.12:saturation=1.05:gamma=0.96",
    "antigo": "eq=saturation=0.55:contrast=1.08,colorbalance=rs=0.07:gs=0.03:bs=-0.07:rh=0.04:bh=-0.05",
    "dessaturado": "eq=saturation=0.68:contrast=1.06",
    "pb": "hue=s=0,eq=contrast=1.16:gamma=0.97",
    "nenhum": "",
}
SOM_TRANSICAO = {"preto": "impacto", "chicote_esq": "whoosh", "chicote_dir": "whoosh", "zoom": "whoosh",
                 "dissolver": "whoosh_curto", "branco": "impacto", "luz": "whoosh_curto", "desfoque": "whoosh_curto"}


def movimento_params(mov, tipo, intens=1.0):
    """-> (z0, z1, px0, px1, py0, py1); px/py = posição do recorte (0 = esquerda/topo, 1 = direita/baixo)."""
    k = intens
    if mov == "auto":
        mov = "push_in" if tipo == "imagem" else "push_leve"
    if mov == "push_in":
        return 1.0, 1.0 + 0.11 * k, .5, .5, .5, .5
    if mov == "push_leve":
        return 1.0, 1.0 + 0.04 * k, .5, .5, .5, .5
    if mov == "pull_out":
        return 1.0 + 0.11 * k, 1.0, .5, .5, .5, .5
    z = 1.0 + 0.12 * k
    if mov == "pan_dir":
        return z, z, 0.08, 0.92, .5, .5
    if mov == "pan_esq":
        return z, z, 0.92, 0.08, .5, .5
    if mov == "tilt_cima":
        return z, z, .5, .5, 0.92, 0.08
    if mov == "tilt_baixo":
        return z, z, .5, .5, 0.08, 0.92
    return 1.0, 1.0, .5, .5, .5, .5


def chave_cache(t, L, W, H, fps, proj):
    itens = {k: t.get(k) for k in ("tipo", "fonte", "de", "velocidade", "movimento", "intensidade", "sobreposicoes", "visual_sugerido")}
    itens.update({"L": round(L, 3), "W": W, "H": H, "fps": fps, "v": 3})
    for caminho in [t.get("fonte")] + [s.get("arquivo") for s in t.get("sobreposicoes", [])]:
        if caminho and (proj / caminho).exists():
            itens[caminho] = (proj / caminho).stat().st_mtime
    return hashlib.md5(json.dumps(itens, sort_keys=True, default=str).encode()).hexdigest()[:12]


def cartao_faltando(t, W, H, fps, L, destino):
    """tomada sem mídia na prévia: cartão cinza com o que deveria aparecer."""
    txt = f"TOMADA {t['id']} SEM MIDIA: {(t.get('visual_sugerido') or t.get('busca') or '')[:70]}"
    txt = txt.replace("\\", " ").replace(":", " -").replace("'", " ").replace("%", " ")
    fonte = achar_fonte("sans").replace("\\", "/").replace(":", "\\:")
    rodar([exe("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x2a2a30:s={W}x{H}:r={fps}:d={L:.3f}",
           "-vf", f"drawtext=fontfile='{fonte}':text='{txt}':fontcolor=white:fontsize={H // 28}:x=(w-tw)/2:y=(h-th)/2",
           "-frames:v", str(int(round(L * fps))), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
           "-pix_fmt", "yuv420p", destino])


def render_tomada(t, L, proj, W, H, fps, pasta, previa, avisos):
    destino = pasta / f"t{t['id']:04d}_{chave_cache(t, L, W, H, fps, proj)}.mp4"
    if destino.exists():
        return destino
    for velho in pasta.glob(f"t{t['id']:04d}_*.mp4"):
        velho.unlink()
    N = int(round(L * fps))
    fonte = proj / t["fonte"] if t.get("fonte") else None
    if not fonte or not fonte.exists():
        if not previa:
            raise SystemExit(f"tomada {t['id']}: mídia não encontrada ({t.get('fonte') or 'vazia'}). Rode conferir.py.")
        cartao_faltando(t, W, H, fps, L, destino)
        return destino
    inf = info_midia(fonte)
    tipo = t.get("tipo") or ("imagem" if fonte.suffix.lower() in EXT_IMAGEM else "video")
    if tipo == "motion":
        mov = "nenhum"
    else:
        mov = t.get("movimento") or "auto"
    z0, z1, px0, px1, py0, py1 = movimento_params(mov, "imagem" if inf["imagem"] else "video", float(t.get("intensidade", 1.0)))
    entrada = []
    filtros = []
    movendo = (z0, z1, px0, px1, py0, py1) != (1.0, 1.0, .5, .5, .5, .5)
    S = 2 if movendo else 1                     # supersample: movimento sem tremer
    if inf["imagem"]:
        # redimensiona a foto UMA vez (em vez de reescalar a imagem gigante em todo quadro)
        pre = pasta / f"img_{hashlib.md5(f'{fonte}{fonte.stat().st_mtime}{W * S}x{H * S}'.encode()).hexdigest()[:10]}.png"
        if not pre.exists():
            from PIL import Image, ImageOps
            with Image.open(fonte) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                ImageOps.fit(im, (W * S, H * S), Image.LANCZOS).save(pre, compress_level=1)
        entrada = ["-loop", "1", "-framerate", str(fps), "-t", f"{L + 0.2:.3f}", "-i", pre]
    else:
        vel = float(t.get("velocidade", 1.0) or 1.0)
        de = float(t.get("de", 0) or 0)
        if de > inf["dur"] - 0.5:
            avisos.append(f"tomada {t['id']}: 'de' ({de}s) além do fim do vídeo ({inf['dur']:.1f}s); usei 0")
            de = 0.0
        disp = inf["dur"] - de
        precisa = L * vel
        if disp < precisa:
            if disp >= precisa * 0.6:
                vel = disp / L
                avisos.append(f"tomada {t['id']}: vídeo curto; desacelerei para {vel:.2f}x")
            else:
                avisos.append(f"tomada {t['id']}: vídeo curto ({disp:.1f}s para {L:.1f}s); o fim congela — troque ou encurte")
        entrada = ["-ss", f"{de:.3f}", "-t", f"{precisa + 0.5:.3f}", "-i", fonte]
        filtros.append(f"setpts=(PTS-STARTPTS)/{vel:.4f}")
    filtros.append(f"fps={fps}")
    if not inf["imagem"]:
        filtros += [f"scale={W * S}:{H * S}:force_original_aspect_ratio=increase:flags=lanczos", f"crop={W * S}:{H * S}"]
    if movendo:
        n1 = max(1, N - 1)
        filtros += [f"zoompan=z='{z0}+({z1}-{z0})*on/{n1}':x='(iw-iw/zoom)*({px0}+({px1}-{px0})*on/{n1})'"
                    f":y='(ih-ih/zoom)*({py0}+({py1}-{py0})*on/{n1})':d=1:s={W}x{H}:fps={fps}"]
    filtros += ["setsar=1", f"tpad=stop_mode=clone:stop_duration={L:.3f}", "format=yuv420p"]
    grafo = f"[0:v]{','.join(filtros)}[b0]"
    ultimo = "b0"
    extras = []
    for k, s in enumerate([s for s in t.get("sobreposicoes", []) if s.get("arquivo")], 1):
        arq = proj / s["arquivo"]
        if not arq.exists():
            avisos.append(f"tomada {t['id']}: sobreposição não encontrada {s['arquivo']}")
            continue
        extras += ["-i", arq]
        em = float(s.get("em", 0.0))
        grafo += (f";[{k}:v]scale={W}:{H},format=rgba,setpts=PTS-STARTPTS+{em:.3f}/TB[o{k}]"
                  f";[{ultimo}][o{k}]overlay=eof_action=pass:format=auto,format=yuv420p[b{k}]")
        ultimo = f"b{k}"
    q = ["-c:v", "libx264", "-preset", "ultrafast" if previa else "veryfast", "-crf", "22" if previa else "14"]
    rodar([exe("ffmpeg"), "-v", "error", "-y", *entrada, *extras, "-filter_complex", grafo, "-map", f"[{ultimo}]",
           "-frames:v", str(N), "-r", str(fps), *q, "-pix_fmt", "yuv420p", "-an", destino])
    return destino


def render_cadeia(clipes, pasta, fps, previa):
    """clipes: [(arquivo, dur, transicao_saida, dur_trans_saida)] ligados por transições graduais."""
    if len(clipes) == 1:
        return clipes[0][0]
    h = hashlib.md5("|".join(f"{c[0].name}{c[1]}{c[2]}{c[3]}" for c in clipes).encode()).hexdigest()[:12]
    destino = pasta / f"cadeia_{h}.mp4"
    if destino.exists():
        return destino
    entradas, grafo = [], []
    for i, c in enumerate(clipes):
        entradas += ["-i", c[0]]
        grafo.append(f"[{i}:v]settb=AVTB,fps={fps}[v{i}]")
    atual, acumulado = "v0", 0.0
    for i in range(1, len(clipes)):
        acumulado += clipes[i - 1][1]
        trans = clipes[i - 1][2]
        d = clipes[i - 1][3]
        nome = XFADE.get(trans, trans)
        grafo.append(f"[{atual}][v{i}]xfade=transition={nome}:duration={d:.3f}:offset={acumulado:.3f},settb=AVTB[x{i}]")
        atual = f"x{i}"
    total = sum(c[1] for c in clipes) + clipes[-1][3]
    q = ["-c:v", "libx264", "-preset", "ultrafast" if previa else "veryfast", "-crf", "22" if previa else "14"]
    rodar([exe("ffmpeg"), "-v", "error", "-y", *entradas, "-filter_complex", ";".join(grafo), "-map", f"[{atual}]",
           "-t", f"{total:.3f}", "-r", str(fps), *q, "-pix_fmt", "yuv420p", "-an", destino])
    return destino


def arquivo_efeito(proj, som):
    if not som:
        return None
    p = proj / som
    if p.suffix and p.exists():
        return p
    p = proj / "02-audio" / "efeitos" / f"{som}.wav"
    if p.exists():
        return p
    p = KIT / "conhecimento" / "sons" / f"{som}.wav"
    if p.exists():
        return p
    import sons
    gerar = {"whoosh": sons.whoosh, "whoosh_curto": lambda: sons.whoosh(0.45, 2), "impacto": sons.impacto,
             "riser": sons.riser, "tique": sons.tique, "pulso": sons.pulso}.get(som)
    if not gerar:
        return None
    destino = proj / "02-audio" / "efeitos" / f"{som}.wav"
    salvar_wav(destino, gerar(), 48000)
    return destino


def barramento_efeitos(proj, dec, tomadas, t0, T, destino):
    """mixa todos os efeitos numa faixa só (mais leve que dezenas de entradas no FFmpeg)."""
    sr = 48000
    bus = np.zeros((int((T + 3) * sr), 2), np.float32)
    cache = {}
    db_padrao = float(dec["audio"].get("efeitos_db", -14))
    eventos = []
    if dec["audio"].get("efeitos_nas_transicoes", True):
        for t in tomadas:
            tr = t.get("transicao")
            if tr in SOM_TRANSICAO:
                d = float(t.get("dur_transicao") or 0.5)
                som = SOM_TRANSICAO[tr]
                em = t["inicio"] - (0.0 if som == "impacto" else d * 0.5 + 0.2)
                eventos.append((som, em, db_padrao - (2 if som == "whoosh_curto" else 0)))
    for t in tomadas:
        for e in t.get("efeitos", []):
            eventos.append((e.get("som"), t["inicio"] + float(e.get("em", 0)), float(e.get("db", db_padrao))))
    usados = 0
    for som, em, db in eventos:
        arq = arquivo_efeito(proj, som)
        if not arq:
            continue
        if arq not in cache:
            y = decodificar_audio(arq, sr)
            cache[arq] = y
        y = cache[arq] * 10 ** (db / 20)
        ini = int((em - t0) * sr)
        if ini + len(y) <= 0 or ini >= len(bus):
            continue
        a, b = max(0, ini), min(len(bus), ini + len(y))
        bus[a:b] += y[a - ini:b - ini, None]
        usados += 1
    salvar_wav(destino, np.clip(bus, -1, 1), sr)
    return usados


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--previa", action="store_true")
    ap.add_argument("--de", type=float, default=None)
    ap.add_argument("--ate", type=float, default=None)
    ap.add_argument("--saida", default="")
    ap.add_argument("--paralelo", type=int, default=0, help="tomadas renderizadas juntas (padrão: metade dos núcleos, até 4)")
    a = ap.parse_args()
    proj = projeto(a.projeto)
    dec = ler_json(proj / "04-montagem" / "decupagem.json")
    pj = ler_json(proj / "projeto.json")
    W, H, fps = dec["formato"]["largura"], dec["formato"]["altura"], int(dec["formato"]["fps"])
    if a.previa:
        W, H = W // 2 // 2 * 2, H // 2 // 2 * 2
    tomadas = sorted(dec["tomadas"], key=lambda t: t["inicio"])
    if a.de is not None or a.ate is not None:
        de, ate = a.de or 0, a.ate or 1e9
        tomadas = [t for t in tomadas if t["fim"] > de and t["inicio"] < ate]
    if not tomadas:
        raise SystemExit("nenhuma tomada no intervalo")
    if not a.previa:
        faltando = [t["id"] for t in tomadas if not t.get("fonte") or not (proj / t["fonte"]).exists()]
        if faltando:
            raise SystemExit(f"Render final bloqueado: tomadas sem mídia {faltando[:20]}. Use --previa ou complete a decupagem.")
    pasta = proj / "04-montagem" / "_render" / ("previa" if a.previa else "final")
    pasta.mkdir(parents=True, exist_ok=True)
    avisos = []

    # duração de cada clipe = duração na linha do tempo + a transição de saída (sobreposição)
    t0 = tomadas[0]["inicio"]
    T = tomadas[-1]["fim"] - t0
    planos = []
    for i, t in enumerate(tomadas):
        dur = t["fim"] - t["inicio"]
        prox = tomadas[i + 1] if i + 1 < len(tomadas) else None
        tr_saida = prox.get("transicao") if prox else None
        d_saida = 0.0
        if prox and tr_saida not in SEM_TRANSICAO:
            d_saida = min(float(prox.get("dur_transicao") or 0.6), dur * 0.45, (prox["fim"] - prox["inicio"]) * 0.45)
        planos.append((t, dur, tr_saida if d_saida > 0 else "corte", d_saida))
    # várias tomadas ao mesmo tempo (cada uma é um FFmpeg separado)
    from concurrent.futures import ThreadPoolExecutor
    trabalhadores = a.paralelo or max(1, min(4, (os.cpu_count() or 2) // 2))
    feitos = [0]

    def um(pl):
        arq = render_tomada(pl[0], pl[1] + pl[3], proj, W, H, fps, pasta, a.previa, avisos)
        feitos[0] += 1
        print(f"   tomadas prontas: {feitos[0]}/{len(planos)}", end="\r", flush=True)
        return arq
    with ThreadPoolExecutor(trabalhadores) as ex:
        arquivos_t = list(ex.map(um, planos))
    print()
    clipes = [(arq, pl[1], pl[2], pl[3]) for arq, pl in zip(arquivos_t, planos)]
    cadeias, atual = [], []
    for c in clipes:
        atual.append(c)
        if c[2] == "corte":
            cadeias.append(atual)
            atual = []
    if atual:
        cadeias.append(atual)
    arquivos = [render_cadeia(cd, pasta, fps, a.previa) for cd in cadeias]
    lista = pasta / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in arquivos), encoding="utf-8")

    # ---------------- acabamento + áudio
    ac = dec.get("acabamento", {})
    vf = []
    if GRADES.get(ac.get("grade", "cinematico")):
        vf.append(GRADES[ac.get("grade", "cinematico")])
    if ac.get("lut"):
        lut = Path(ac["lut"]) if Path(ac["lut"]).is_absolute() else (KIT / ac["lut"] if (KIT / ac["lut"]).exists() else proj / ac["lut"])
        if lut.exists():
            vf.append(f"lut3d=file='{lut.as_posix().replace(':', chr(92) + ':')}'")
        else:
            avisos.append(f"LUT não encontrado: {ac['lut']}")
    if ac.get("vinheta"):
        vf.append(f"vignette=angle={0.25 + 0.55 * float(ac['vinheta']):.3f}")
    if ac.get("grao"):
        vf.append(f"noise=alls={int(ac['grao'])}:allf=t")
    if ac.get("letterbox"):
        r = float(ac["letterbox"])
        barra = max(0, int(round((H - W / r) / 2)))
        if barra > 0:
            vf.append(f"drawbox=x=0:y=0:w=iw:h={barra}:color=black:t=fill,drawbox=x=0:y=ih-{barra}:w=iw:h={barra}:color=black:t=fill")
    abre = float(ac.get("abrir_do_preto", 0.8)) if (a.de is None or a.de <= 0) else 0
    fecha = float(ac.get("fechar_no_preto", 1.5))
    if abre:
        vf.append(f"fade=t=in:st=0:d={abre}")
    if fecha:
        vf.append(f"fade=t=out:st={max(0, T - fecha):.3f}:d={fecha}")
    cwd = None
    if ac.get("legenda_queimada"):
        srt = proj / "02-audio" / ("legenda.srt" if (proj / "02-audio" / "legenda.srt").exists() else "narracao.srt")
        if srt.exists():
            cwd = str(srt.parent)
            tam = int(H / 1080 * 15)
            vf.append(f"subtitles=filename={srt.name}:force_style='FontName=Arial,FontSize={tam},Outline=1,Shadow=0,MarginV={int(H * 0.06)}'")
    vf.append("format=yuv420p")

    au = dec.get("audio", {})
    entradas = ["-f", "concat", "-safe", "0", "-i", lista]
    af, mix = [], []
    k = 1
    narr = proj / au.get("narracao", "02-audio/narracao.wav")
    if narr.exists():
        entradas += ["-ss", f"{t0:.3f}", "-t", f"{T:.3f}", "-i", narr]
        af.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{T:.3f}[voz]")
        k += 1
    else:
        avisos.append("sem narração (02-audio/narracao.wav)")
    musica = proj / au["musica"] if au.get("musica") else None
    if musica and musica.exists():
        entradas += ["-stream_loop", "-1", "-ss", f"{t0:.3f}", "-i", musica]
        af.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{T:.3f},volume={float(au.get('musica_db', -20))}dB,"
                  f"afade=t=in:d=2,afade=t=out:st={max(0, T - 4):.3f}:d=4[mus0]")
        k += 1
        if narr.exists() and au.get("ducking", True):
            af.append("[voz]asplit=2[voz][vsc]")
            af.append("[mus0][vsc]sidechaincompress=threshold=0.025:ratio=6:attack=40:release=700:makeup=1[mus]")
        else:
            af.append("[mus0]anull[mus]")
        mix.append("[mus]")
    elif au.get("musica"):
        avisos.append(f"música não encontrada: {au['musica']}")
    bus = pasta / "efeitos_bus.wav"
    n_ef = barramento_efeitos(proj, dec, tomadas, t0, T, bus)
    if n_ef:
        entradas += ["-i", bus]
        af.append(f"[{k}:a]atrim=0:{T:.3f}[sfx]")
        mix.append("[sfx]")
        k += 1
    if narr.exists():
        mix.insert(0, "[voz]")
    alvo = float(au.get("alvo_lufs", -14))
    if mix:
        af.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=longest,atrim=0:{T:.3f},"
                  f"loudnorm=I={alvo}:TP=-1.5:LRA=11[a]")
    saida = Path(a.saida) if a.saida else proj / "05-entrega" / (
        f"{pj['slug']}{'_previa' if a.previa else ''}{'_trecho' if (a.de is not None or a.ate is not None) else ''}.mp4")
    saida.parent.mkdir(parents=True, exist_ok=True)
    grafo = f"[0:v]{','.join(vf)}[v]" + (";" + ";".join(af) if af else "")
    cmd = [exe("ffmpeg"), "-v", "error", "-y", *entradas, "-filter_complex", grafo, "-map", "[v]"]
    if mix:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "256k", "-ar", "48000"]
    teto = ["-maxrate", "6M", "-bufsize", "12M"] if a.previa else ["-maxrate", "16M", "-bufsize", "32M"]  # grão infla o tamanho
    cmd += ["-c:v", "libx264", "-preset", "veryfast" if a.previa else "medium", "-crf", "24" if a.previa else "18", *teto,
            "-r", str(fps), "-t", f"{T:.3f}", "-movflags", "+faststart", saida]
    print("acabamento e mixagem...", flush=True)
    rodar(cmd, cwd=cwd)
    for av in avisos:
        print("AVISO:", av)
    print(f"vídeo: {saida}  ({T / 60:.1f} min, {len(tomadas)} tomadas, {n_ef} efeitos)")
    pj["etapas"]["previa" if a.previa else "final"] = "renderizado"
    salvar_json(proj / "projeto.json", pj)
    print("Agora:  python ferramentas/conferir.py depois --projeto", proj, "(folha de quadros + loudness + quadros pretos)")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main()

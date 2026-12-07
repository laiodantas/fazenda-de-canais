"""Narração do roteiro com voz GRÁTIS (padrão) ou com a conta de quem usa (DarkPlanner, ElevenLabs, Gemini).

uso:
  python ferramentas/gerar_audio.py provedores
  python ferramentas/gerar_audio.py vozes   --provedor edge --idioma pt-BR
  python ferramentas/gerar_audio.py amostra --provedor edge --voz pt-BR-AntonioNeural [--texto "..."] [--projeto P]
  python ferramentas/gerar_audio.py gerar   --projeto P [--provedor edge] [--voz pt-BR-AntonioNeural] [--velocidade -5]
  python ferramentas/gerar_audio.py importar --projeto P --arquivo minha_narracao.mp3   (áudio feito fora do kit)

Entrada: P/01-roteiro/roteiro_tts.txt (crie com: python ferramentas/roteiro.py extrair --projeto P)
  - parágrafos separados por linha em branco (pausa automática entre eles)
  - "# Título do capítulo" marca capítulo (NÃO é falado; vira marcador de tempo)
  - "(pausa 1.5s)" numa linha sozinha = pausa
  - "NOME: fala" troca o locutor (mapa NOME -> voz em projeto.json > voz > locutores). Sem prefixo = NARRADOR.
Saída em P/02-audio/: narracao.wav (nivelada a -16 LUFS), narracao.srt, tempos.json (trechos e capítulos).

Provedores:
  edge        GRÁTIS, online, sem chave, vozes neurais em ~70 idiomas (recomendado)        pip install edge-tts
  gtts        GRÁTIS, online, sem chave, voz simples (reserva)                              pip install gTTS
  kokoro      GRÁTIS, OFFLINE, en/es/fr/it/pt-BR/ja/zh/hi, boa qualidade                     pip install kokoro soundfile
  piper       GRÁTIS, OFFLINE, muitos idiomas (baixe o modelo .onnx da voz)                  programa 'piper'
  gemini      plano grátis do Google AI Studio (limite diário), chave GEMINI_API_KEY
  elevenlabs  plano grátis com limite mensal de caracteres, chave ELEVENLABS_API_KEY
  darkplanner só para quem assina; chave DARKPLANNER_API_KEY (UMA chamada por narração)
"""
import argparse
import asyncio
import base64
import json
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

from comum import (UA, carregar_env, chave, decodificar_audio, escrever_srt, exe, ler_json, ler_srt, projeto,
                   rodar, salvar_json, salvar_wav)

SR = 48000
PAUSA_PARAGRAFO = 0.55
PAUSA_LINHA = 0.18
PAUSA_TROCA = 0.35
TEXTO_AMOSTRA = {
    "pt": "Há três mil anos, uma civilização inteira desapareceu em poucas décadas. E a ciência acaba de descobrir por quê.",
    "en": "Three thousand years ago, an entire civilization vanished in just a few decades. And science has just found out why.",
    "es": "Hace tres mil años, una civilización entera desapareció en pocas décadas. Y la ciencia acaba de descubrir por qué.",
    "fr": "Il y a trois mille ans, une civilisation entière a disparu en quelques décennies. Et la science vient de découvrir pourquoi.",
    "de": "Vor dreitausend Jahren verschwand eine ganze Zivilisation in wenigen Jahrzehnten. Und die Wissenschaft hat gerade herausgefunden, warum.",
    "it": "Tremila anni fa, un'intera civiltà scomparve in pochi decenni. E la scienza ha appena scoperto perché.",
}
KOKORO_LANG = {"en-US": "a", "en-GB": "b", "es": "e", "fr": "f", "hi": "h", "it": "i", "pt": "p", "ja": "j", "zh": "z"}


# ------------------------------------------------------------------ leitura do roteiro
def ler_roteiro(arq):
    """-> lista de itens: ("fala", locutor, texto, paragrafo) | ("pausa", s) | ("capitulo", titulo)"""
    itens, par, ultimo_loc = [], 0, None
    for bruta in Path(arq).read_text(encoding="utf-8").splitlines():
        l = bruta.strip()
        if not l:
            par += 1
            continue
        if l.startswith("#"):
            itens.append(("capitulo", l.lstrip("#").strip()))
            continue
        m = re.match(r"^\(pausa\s*([\d.,]+)\s*s?\)$", l, re.I)
        if m:
            itens.append(("pausa", float(m.group(1).replace(",", "."))))
            continue
        m = re.match(r"^([A-ZÀ-Ü][A-ZÀ-Ü0-9 _-]{0,30}):\s*(.+)$", l)
        loc, txt = (m.group(1).strip(), m.group(2)) if m else (ultimo_loc or "NARRADOR", l)
        txt = re.sub(r"\[.*?\]", "", txt).strip()          # marcas [assim] nunca são lidas
        if not txt:
            continue
        ultimo_loc = loc
        # junta linhas do mesmo locutor no mesmo parágrafo
        if itens and itens[-1][0] == "fala" and itens[-1][1] == loc and itens[-1][3] == par:
            itens[-1] = ("fala", loc, itens[-1][2] + " " + txt, par)
        else:
            itens.append(("fala", loc, txt, par))
    return itens


def idioma_curto(idioma):
    return (idioma or "pt-BR").split("-")[0].lower()


# ------------------------------------------------------------------ provedores (um trecho por vez)
def sintetizar_edge(texto, voz, vel, saida):
    try:
        import edge_tts
    except ImportError:
        raise SystemExit("Instale a voz grátis:  python -m pip install edge-tts")
    rate = f"{int(vel):+d}%"

    async def _go():
        await edge_tts.Communicate(texto, voz, rate=rate).save(str(saida))
    for tentativa in range(4):
        try:
            asyncio.run(_go())
            return
        except Exception as e:  # rede instável: tenta de novo com espera
            if tentativa == 3:
                raise SystemExit(f"edge-tts falhou: {e}")
            time.sleep(3 * (tentativa + 1))


def sintetizar_gtts(texto, voz, vel, saida, idioma="pt-BR"):
    try:
        from gtts import gTTS
    except ImportError:
        raise SystemExit("Instale:  python -m pip install gTTS")
    tld = {"pt-BR": "com.br", "pt-PT": "pt", "en-GB": "co.uk", "en-US": "com", "es-MX": "com.mx", "fr-CA": "ca"}.get(idioma, "com")
    gTTS(texto, lang=idioma_curto(idioma), tld=tld, slow=False).save(str(saida))


def sintetizar_kokoro(texto, voz, vel, saida, idioma="pt-BR"):
    try:
        from kokoro import KPipeline
    except ImportError:
        raise SystemExit("Instale a voz offline:  python -m pip install kokoro soundfile")
    lang = KOKORO_LANG.get(idioma, KOKORO_LANG.get(idioma_curto(idioma), "a"))
    if not hasattr(sintetizar_kokoro, "_p") or sintetizar_kokoro._lang != lang:
        sintetizar_kokoro._p, sintetizar_kokoro._lang = KPipeline(lang_code=lang), lang
    partes = [np.asarray(a, np.float32) for _, _, a in sintetizar_kokoro._p(texto, voice=voz, speed=1 + vel / 100)]
    salvar_wav(saida, np.concatenate(partes), 24000)


def sintetizar_piper(texto, voz, vel, saida):
    if not Path(voz).exists():
        raise SystemExit("Para o piper, --voz é o caminho do arquivo .onnx da voz (baixe em github.com/rhasspy/piper).")
    escala = 1 / max(0.5, 1 + vel / 100)
    r = subprocess.run(["piper", "--model", voz, "--length_scale", f"{escala:.2f}", "--output_file", str(saida)],
                       input=texto, text=True, capture_output=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit("piper falhou: " + r.stderr[-800:])


def sintetizar_elevenlabs(texto, voz, vel, saida):
    k = chave("ELEVENLABS_API_KEY", True)
    corpo = {"text": texto, "model_id": carregar_env().get("ELEVENLABS_MODEL", "eleven_multilingual_v2"),
             "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "speed": max(0.7, min(1.2, 1 + vel / 100))}}
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voz}?output_format=mp3_44100_128",
                                 data=json.dumps(corpo).encode(), method="POST",
                                 headers={"xi-api-key": k, "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            Path(saida).write_bytes(r.read())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"ElevenLabs recusou (HTTP {e.code}): {e.read()[:300]!r}")


def sintetizar_gemini(texto, voz, vel, saida):
    k = chave("GEMINI_API_KEY", True, "Crie grátis em aistudio.google.com > Get API key.")
    modelo = carregar_env().get("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts")
    estilo = "Narre em tom de documentário cinematográfico, calmo e envolvente: "
    corpo = {"contents": [{"parts": [{"text": estilo + texto}]}],
             "generationConfig": {"responseModalities": ["AUDIO"],
                                  "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voz or "Charon"}}}}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
    for tentativa in range(5):
        req = urllib.request.Request(url, data=json.dumps(corpo).encode(), method="POST",
                                     headers={"x-goog-api-key": k, "Content-Type": "application/json", "User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                d = json.loads(r.read())
            pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
            salvar_wav(saida, np.frombuffer(pcm, "<i2").astype(np.float32) / 32768, 24000)
            return
        except urllib.error.HTTPError as e:
            if e.code == 429 and tentativa < 4:
                print("   limite por minuto do plano grátis; esperando 40 s...", flush=True)
                time.sleep(40)
                continue
            raise SystemExit(f"Gemini recusou (HTTP {e.code}): {e.read()[:300]!r}")


SINTETIZADORES = {"edge": sintetizar_edge, "gtts": sintetizar_gtts, "kokoro": sintetizar_kokoro,
                  "piper": sintetizar_piper, "elevenlabs": sintetizar_elevenlabs, "gemini": sintetizar_gemini}
PRECISA_IDIOMA = {"gtts", "kokoro"}


# ------------------------------------------------------------------ DarkPlanner (uma chamada só)
def dp_req(caminho, dados=None):
    e = carregar_env()
    k = e.get("DARKPLANNER_API_KEY") or chave("DARKPLANNER_API_KEY", True)
    base = (e.get("DARKPLANNER_BASE") or "").rstrip("/")
    if not base:
        raise SystemExit("Preencha DARKPLANNER_BASE em config/.env (endereço da API que aparece no painel da sua conta).")
    req = urllib.request.Request(base + caminho, data=json.dumps(dados).encode() if dados else None,
                                 method="POST" if dados else "GET",
                                 headers={"X-API-Key": k, "Content-Type": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise SystemExit(f"DarkPlanner recusou (HTTP {err.code}): {err.read()[:400]!r}. NÃO repita em laço: "
                         "cada tentativa pode gastar crédito do dia.")


def gerar_darkplanner(itens, mapa, vel, pasta, titulo):
    vozes = {mapa.get(i[1]) or mapa.get("NARRADOR") for i in itens if i[0] == "fala"}
    multi = len(vozes) > 1
    partes, ultimo = [], None
    for it in itens:
        if it[0] == "pausa":
            partes.append(f'<break time="{it[1]:.1f}s"/>')
        elif it[0] == "fala":
            voz = mapa.get(it[1]) or mapa.get("NARRADOR")
            if ultimo is not None and partes and not partes[-1].startswith("<break"):
                partes.append(f'<break time="{PAUSA_TROCA if voz != ultimo else PAUSA_PARAGRAFO:.2f}s"/>')
            partes.append(f"[{voz}] {it[2]}" if multi else it[2])
            ultimo = voz
    texto = "\n".join(partes)
    env = carregar_env()
    corpo = {"text": texto, "title": titulo[:80], "speed": round(1 + vel / 100, 2), "subtitle_words": 8}
    if multi:
        mv = env.get("DARKPLANNER_MULTIVOZ_ID")
        if not mv:
            raise SystemExit("Roteiro com mais de uma voz: preencha DARKPLANNER_MULTIVOZ_ID em config/.env "
                             "(o id do modo multivoz aparece em /multivoice/info da sua conta).")
        corpo.update({"voice_id": mv, "is_multivoice": True})
    else:
        corpo["voice_id"] = vozes.pop()
    try:
        uso = dp_req("/usage")
        print("   uso de hoje na sua conta:", json.dumps(uso, ensure_ascii=False)[:200])
    except SystemExit:
        pass
    r = dp_req("/generate", corpo)
    job = r.get("job_id") or (r.get("data") or {}).get("job_id")
    if not job:
        raise SystemExit("DarkPlanner não devolveu job_id: " + json.dumps(r, ensure_ascii=False)[:300])
    (pasta / "darkplanner_job.txt").write_text(job)
    t0 = time.time()
    while True:
        s = dp_req(f"/status/{job}")
        st = s.get("status") or (s.get("data") or {}).get("status")
        print(f"   {int(time.time() - t0)} s: {st}", flush=True)
        if st in ("completed", "done", "success"):
            break
        if st in ("failed", "error", "canceled", "cancelled"):
            raise SystemExit("DarkPlanner falhou: " + json.dumps(s, ensure_ascii=False)[:300])
        if time.time() - t0 > 3600:
            raise SystemExit(f"demorou demais; o job {job} ficou salvo em darkplanner_job.txt")
        time.sleep(10)
    d = dp_req(f"/download/{job}")
    urls = []

    def acha(o, k=""):
        if isinstance(o, dict):
            for kk, v in o.items():
                acha(v, kk)
        elif isinstance(o, list):
            for v in o:
                acha(v, k)
        elif isinstance(o, str) and o.startswith("http"):
            urls.append((k, o))
    acha(d)
    mp3 = srt = None
    for k, u in urls:
        ext = Path(u.split("?")[0]).suffix.lower() or (".srt" if "srt" in k else ".mp3")
        alvo = pasta / f"darkplanner_{k or 'arquivo'}{ext}"
        urllib.request.urlretrieve(u, alvo)
        if ext in (".mp3", ".wav", ".m4a") and mp3 is None:
            mp3 = alvo
        if ext == ".srt" and ("palavra" not in k and "word" not in k) and srt is None:
            srt = alvo
    if not mp3:
        raise SystemExit("Não achei o áudio no retorno do DarkPlanner.")
    return mp3, srt


# ------------------------------------------------------------------ montagem do áudio
def aparar(y, sr=SR):
    thr = 10 ** (-45 / 20)
    idx = np.where(np.abs(y) > thr)[0]
    return y[max(0, idx[0] - int(.02 * sr)): idx[-1] + int(.08 * sr)] if idx.size else y


def rms_ativo(y):
    b = int(0.05 * SR)
    if len(y) < b:
        return float(np.sqrt(np.mean(y ** 2) + 1e-12))
    blocos = np.sqrt(np.mean(y[:len(y) // b * b].reshape(-1, b) ** 2, axis=1) + 1e-12)
    ativos = blocos[blocos > 10 ** (-40 / 20)]
    return float(np.sqrt(np.mean(ativos ** 2))) if ativos.size else float(blocos.mean())


def medir_lufs(path):
    r = subprocess.run([exe("ffmpeg"), "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def nivelar(entrada, saida, alvo=-16.0):
    """ganho fixo até o alvo (sem 'bombear') + limitador de pico."""
    i = medir_lufs(entrada)
    ganho = 0.0 if i is None or i < -70 else alvo - i
    rodar([exe("ffmpeg"), "-v", "error", "-y", "-i", entrada, "-af",
           f"volume={ganho:.2f}dB,alimiter=limit=0.89:attack=5:release=50:level=disabled",
           "-ar", str(SR), "-ac", "1", saida])
    return i, ganho


def quebrar_legenda(texto, ini, fim, max_pal=8, max_chars=42):
    palavras = texto.split()
    blocos, atual = [], []
    for p in palavras:
        if atual and (len(atual) >= max_pal or len(" ".join(atual + [p])) > max_chars):
            blocos.append(" ".join(atual))
            atual = []
        atual.append(p)
        if (re.search(r"[.!?;:]$", p) and len(atual) >= 3) or (p.endswith(",") and len(atual) >= 4):
            blocos.append(" ".join(atual))
            atual = []
    if atual:
        blocos.append(" ".join(atual))
    total = sum(len(b) for b in blocos) or 1
    out, t = [], ini
    for b in blocos:
        d = (fim - ini) * len(b) / total
        out.append((t, t + d, b))
        t += d
    return out


def montar_narracao(itens, pasta, sintetizar, vel, mapa, idioma, prov):
    tmp = Path(tempfile.mkdtemp(prefix="narr_", dir=pasta))
    falas = [i for i in itens if i[0] == "fala"]
    print(f"   {len(falas)} trechos para sintetizar ({prov})", flush=True)
    audios = []
    for n, it in enumerate(falas, 1):
        voz = mapa.get(it[1]) or mapa.get("NARRADOR")
        if not voz and prov not in ("gtts",):
            raise SystemExit(f"Sem voz para o locutor {it[1]}: defina em projeto.json > voz > locutores ou use --voz.")
        arq = tmp / f"t{n:04d}{'.wav' if prov in ('kokoro', 'piper', 'gemini') else '.mp3'}"
        if prov in PRECISA_IDIOMA:
            sintetizar(it[2], voz, vel, arq, idioma=idioma)
        else:
            sintetizar(it[2], voz, vel, arq)
        audios.append(aparar(decodificar_audio(arq, SR)))
        print(f"   {n}/{len(falas)}", end="\r", flush=True)
    print()
    alvo = float(np.median([rms_ativo(a) for a in audios]))
    audios = [a * float(np.clip(alvo / max(rms_ativo(a), 1e-6), 10 ** (-4 / 20), 10 ** (4 / 20))) for a in audios]

    linha, tempos, caps, t, k = [], [], [], 0.0, 0
    pendentes = []
    ultimo = None
    for it in itens:
        if it[0] == "pausa":
            linha.append(np.zeros(int(it[1] * SR), np.float32))
            t += it[1]
        elif it[0] == "capitulo":
            pendentes.append(it[1])
        else:
            if ultimo is not None:
                p = PAUSA_TROCA if it[1] != ultimo[1] else (PAUSA_PARAGRAFO if it[3] != ultimo[3] else PAUSA_LINHA)
                linha.append(np.zeros(int(p * SR), np.float32))
                t += p
            caps += [{"titulo": c, "t": round(t, 3)} for c in pendentes]
            pendentes = []
            a = audios[k]
            k += 1
            tempos.append({"i": k, "locutor": it[1], "texto": it[2], "paragrafo": it[3],
                           "ini": round(t, 3), "fim": round(t + len(a) / SR, 3)})
            linha.append(a)
            t += len(a) / SR
            ultimo = it
    linha.append(np.zeros(int(0.8 * SR), np.float32))
    bruto = pasta / "_narracao_bruta.wav"
    salvar_wav(bruto, np.concatenate(linha), SR)
    for f in tmp.iterdir():
        f.unlink()
    tmp.rmdir()
    return bruto, tempos, caps


def alinhar_por_srt(itens, srt_itens):
    """tempos dos trechos/capítulos a partir de um SRT externo (DarkPlanner ou áudio importado)."""
    def norm(s):
        return re.sub(r"[^\w]+", " ", s.lower()).split()
    fluxo = []
    for a, b, txt in srt_itens:
        ws = norm(txt)
        for j, w in enumerate(ws):
            fluxo.append((w, a + (b - a) * j / max(1, len(ws))))
    pos, tempos, caps, k = 0, [], [], 0
    pendentes = []
    for it in itens:
        if it[0] == "capitulo":
            pendentes.append(it[1])
        elif it[0] == "fala":
            ws = norm(it[2])
            alvo = ws[:3]
            achou = pos
            for j in range(pos, min(len(fluxo), pos + 400)):
                if [w for w, _ in fluxo[j:j + len(alvo)]] == alvo:
                    achou = j
                    break
            ini = fluxo[achou][1] if achou < len(fluxo) else (fluxo[-1][1] if fluxo else 0)
            pos = min(len(fluxo) - 1, achou + len(ws)) if fluxo else 0
            fim = fluxo[pos][1] if fluxo else ini
            k += 1
            tempos.append({"i": k, "locutor": it[1], "texto": it[2], "paragrafo": it[3], "ini": round(ini, 3), "fim": round(fim, 3)})
            for c in pendentes:
                caps.append({"titulo": c, "t": round(max(0, ini - 0.3), 3)})
            pendentes = []
    return tempos, caps


# ------------------------------------------------------------------ comandos
def cmd_vozes(a):
    prov = a.provedor
    if prov == "edge":
        try:
            import edge_tts
        except ImportError:
            raise SystemExit("python -m pip install edge-tts")
        vozes = asyncio.run(edge_tts.list_voices())
        for v in sorted(vozes, key=lambda v: v["ShortName"]):
            if not a.idioma or v["Locale"].lower().startswith(a.idioma.lower()):
                print(f"{v['ShortName']:38s} {v['Gender']:7s} {', '.join(v.get('VoiceTag', {}).get('VoicePersonalities', []) or [])}")
    elif prov == "elevenlabs":
        d = json.loads(urllib.request.urlopen(urllib.request.Request(
            "https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": chave("ELEVENLABS_API_KEY", True), "User-Agent": UA})).read())
        for v in d.get("voices", []):
            print(f"{v['voice_id']}  {v['name']:28s} {json.dumps(v.get('labels', {}), ensure_ascii=False)}")
    elif prov == "darkplanner":
        d = dp_req("/voices")
        lista = d.get("voices") or d.get("data") or d
        for v in lista if isinstance(lista, list) else []:
            info = v.get("voice_info") or {}
            lang = info.get("language", "")
            if a.idioma and lang and not a.idioma.lower().startswith(lang.lower()):
                continue
            print(f"{v.get('id') or v.get('voice_id') or v.get('slug')}  {v.get('name', '')[:40]:40s} {lang} {info.get('accent', '')}")
    elif prov == "gemini":
        print("Vozes do Gemini (servem para qualquer idioma): Charon (grave, informativa), Orus (firme), Fenrir, "
              "Kore (feminina firme), Aoede, Puck, Zephyr, Leda, Algenib, Iapetus, Schedar, Gacrux, Sadaltager...")
    elif prov == "kokoro":
        print("pt-BR: pm_alex, pm_santa (masc.), pf_dora (fem.) | en-US: am_michael, am_fenrir, am_onyx, af_heart, af_bella |"
              " en-GB: bm_george, bm_fable | es: em_alex, ef_dora | fr: ff_siwis | it: im_nicola, if_sara | ja: jm_kumo")
    else:
        print("Esse provedor não tem lista: gtts usa o idioma; piper usa o arquivo .onnx da voz.")


def cmd_amostra(a):
    texto = a.texto or TEXTO_AMOSTRA.get(idioma_curto(a.idioma), TEXTO_AMOSTRA["en"])
    pasta = (projeto(a.projeto) / "02-audio" / "amostras") if a.projeto else Path("amostras_voz").resolve()
    pasta.mkdir(parents=True, exist_ok=True)
    nome = re.sub(r"[^\w.-]+", "_", f"{a.provedor}_{Path(a.voz).stem if a.voz else a.idioma}")
    if a.provedor == "darkplanner":
        raise SystemExit("Para o DarkPlanner, ouça as amostras grátis no painel da sua conta (não gaste crédito aqui).")
    bruto = pasta / f"{nome}_bruto{'.wav' if a.provedor in ('kokoro', 'piper', 'gemini') else '.mp3'}"
    f = SINTETIZADORES[a.provedor]
    f(texto, a.voz, a.velocidade, bruto, idioma=a.idioma) if a.provedor in PRECISA_IDIOMA else f(texto, a.voz, a.velocidade, bruto)
    saida = pasta / f"{nome}.mp3"
    rodar([exe("ffmpeg"), "-v", "error", "-y", "-i", bruto, "-b:a", "160k", saida])
    bruto.unlink()
    print("amostra:", saida)


def cmd_gerar(a):
    proj = projeto(a.projeto)
    pj = ler_json(proj / "projeto.json")
    rot = proj / "01-roteiro" / "roteiro_tts.txt"
    if not rot.exists():
        raise SystemExit(f"Falta {rot}. Rode antes: python ferramentas/roteiro.py extrair --projeto {proj}")
    itens = ler_roteiro(rot)
    prov = a.provedor or pj["voz"].get("provedor", "edge")
    mapa = {k.upper(): v for k, v in (pj["voz"].get("locutores") or {}).items() if v}
    if a.voz:
        mapa["NARRADOR"] = a.voz
    vel = a.velocidade if a.velocidade is not None else int(str(pj["voz"].get("velocidade", "0")).replace("%", "") or 0)
    pasta = proj / "02-audio"
    pasta.mkdir(parents=True, exist_ok=True)
    print(f"Gerando narração: provedor={prov}, vozes={mapa or '(padrão do idioma)'}, velocidade={vel:+d}%")
    if prov == "darkplanner":
        mp3, srt = gerar_darkplanner(itens, mapa, vel, pasta, pj["titulo"])
        bruto = pasta / "_narracao_bruta.wav"
        rodar([exe("ffmpeg"), "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", str(SR), bruto])
        srt_itens = ler_srt(srt) if srt else []
        tempos, caps = alinhar_por_srt(itens, srt_itens)
    else:
        if prov not in SINTETIZADORES:
            raise SystemExit(f"provedor desconhecido: {prov}")
        bruto, tempos, caps = montar_narracao(itens, pasta, SINTETIZADORES[prov], vel, mapa, pj["idioma"], prov)
        srt_itens = None
    final = pasta / "narracao.wav"
    antes, ganho = nivelar(bruto, final)
    bruto.unlink(missing_ok=True)
    if srt_itens is None:
        srt_itens = [b for tr in tempos for b in quebrar_legenda(tr["texto"], tr["ini"], tr["fim"])]
    escrever_srt(pasta / "narracao.srt", srt_itens)
    dur = len(decodificar_audio(final, SR)) / SR
    palavras = sum(len(t["texto"].split()) for t in tempos)
    salvar_json(pasta / "tempos.json", {"provedor": prov, "vozes": mapa, "duracao": round(dur, 2),
                                        "palavras": palavras, "palavras_por_minuto": round(palavras / (dur / 60), 1),
                                        "trechos": tempos, "capitulos": caps})
    pj["voz"].update({"provedor": prov, "locutores": mapa or pj["voz"].get("locutores", {})})
    pj["etapas"]["audio"] = "gerado"
    salvar_json(proj / "projeto.json", pj)
    print(f"narração: {final}  ({dur / 60:.1f} min, {palavras} palavras, {palavras / (dur / 60):.0f} pal/min; "
          f"loudness {antes} -> -16 LUFS)")
    print("Confira a pronúncia:  python ferramentas/transcrever.py --projeto", proj)


def cmd_importar(a):
    proj = projeto(a.projeto)
    pasta = proj / "02-audio"
    final = pasta / "narracao.wav"
    antes, _ = nivelar(a.arquivo, final)
    rot = proj / "01-roteiro" / "roteiro_tts.txt"
    tempos, caps = [], []
    if a.srt:
        srt_itens = ler_srt(a.srt)
        escrever_srt(pasta / "narracao.srt", srt_itens)
        if rot.exists():
            tempos, caps = alinhar_por_srt(ler_roteiro(rot), srt_itens)
    dur = len(decodificar_audio(final, SR)) / SR
    salvar_json(pasta / "tempos.json", {"provedor": "importado", "duracao": round(dur, 2), "trechos": tempos, "capitulos": caps})
    print(f"importado e nivelado: {final} ({dur / 60:.1f} min, loudness {antes} -> -16 LUFS)")
    if not a.srt:
        print("Sem SRT: gere legenda e tempos com  python ferramentas/transcrever.py --projeto", proj)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("provedores")
    v = sub.add_parser("vozes")
    v.add_argument("--provedor", default="edge")
    v.add_argument("--idioma", default="")
    m = sub.add_parser("amostra")
    m.add_argument("--provedor", default="edge")
    m.add_argument("--voz", default="")
    m.add_argument("--idioma", default="pt-BR")
    m.add_argument("--texto", default="")
    m.add_argument("--velocidade", type=int, default=0, help="porcentagem: -10 = 10%% mais lento")
    m.add_argument("--projeto", default="")
    g = sub.add_parser("gerar")
    g.add_argument("--projeto", required=True)
    g.add_argument("--provedor", default="")
    g.add_argument("--voz", default="")
    g.add_argument("--velocidade", type=int, default=None)
    i = sub.add_parser("importar")
    i.add_argument("--projeto", required=True)
    i.add_argument("--arquivo", required=True)
    i.add_argument("--srt", default="")
    a = ap.parse_args()
    if a.cmd == "provedores":
        print(__doc__.split("Provedores:")[1])
        return
    {"vozes": cmd_vozes, "amostra": cmd_amostra, "gerar": cmd_gerar, "importar": cmd_importar}[a.cmd](a)


if __name__ == "__main__":
    main()

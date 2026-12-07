"""Ouve a narração com Whisper (grátis, local): legenda por palavra e conferência da pronúncia contra o roteiro.

uso:
  python ferramentas/transcrever.py --projeto P [--modelo small] [--audio outro.wav]

Saída em P/02-audio/: palavras.json (cada palavra com início/fim), legenda.srt (blocos curtos, bons para queimar
no vídeo) e conferencia_voz.txt (trechos em que o que foi ouvido difere do roteiro = possível erro de pronúncia).
Modelos: tiny/base (rápidos, piores), small (padrão), medium, large-v3-turbo (melhor, pede placa de vídeo ou paciência).
"""
import argparse
import difflib
import re
import unicodedata

from comum import escrever_srt, ler_json, projeto, salvar_json


def norm(w):
    w = unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", w)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--modelo", default="small")
    ap.add_argument("--audio", default="")
    a = ap.parse_args()
    proj = projeto(a.projeto)
    pj = ler_json(proj / "projeto.json")
    audio = a.audio or str(proj / "02-audio" / "narracao.wav")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("Instale:  python -m pip install faster-whisper")
    try:
        modelo = WhisperModel(a.modelo, device="cuda", compute_type="float16")
        print("Whisper na placa de vídeo")
    except Exception:
        modelo = WhisperModel(a.modelo, device="cpu", compute_type="int8")
        print("Whisper no processador (pode demorar alguns minutos)")
    idioma = pj.get("idioma", "pt-BR").split("-")[0].lower()
    segs, _ = modelo.transcribe(audio, language=idioma, word_timestamps=True, vad_filter=True)
    palavras = []
    for s in segs:
        for w in s.words or []:
            palavras.append({"w": w.word.strip(), "ini": round(w.start, 3), "fim": round(w.end, 3)})
        print(f"   {s.end / 60:.1f} min", end="\r", flush=True)
    print()
    pasta = proj / "02-audio"
    salvar_json(pasta / "palavras.json", palavras)

    blocos, atual = [], []
    for p in palavras:
        if atual and (len(atual) >= 7 or len(" ".join(x["w"] for x in atual + [p])) > 40 or p["ini"] - atual[-1]["fim"] > 0.6):
            blocos.append(atual)
            atual = []
        atual.append(p)
        if re.search(r"[.!?]$", p["w"]):
            blocos.append(atual)
            atual = []
    if atual:
        blocos.append(atual)
    escrever_srt(pasta / "legenda.srt", [(b[0]["ini"], b[-1]["fim"], " ".join(x["w"] for x in b)) for b in blocos])

    rot = proj / "01-roteiro" / "roteiro_tts.txt"
    if rot.exists():
        texto = "\n".join(l for l in rot.read_text(encoding="utf-8").splitlines() if not l.startswith("#"))
        texto = re.sub(r"\(pausa[^)]*\)", " ", texto)
        texto = re.sub(r"^[A-ZÀ-Ü][A-ZÀ-Ü0-9 _-]{0,30}:\s*", "", texto, flags=re.M)
        esperado = [w for w in (norm(x) for x in texto.split()) if w]
        ouvido = [norm(p["w"]) for p in palavras]
        sm = difflib.SequenceMatcher(a=esperado, b=ouvido, autojunk=False)
        linhas = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal" or (i2 - i1 <= 1 and j2 - j1 <= 1 and op == "replace" and
                                 difflib.SequenceMatcher(a=esperado[i1], b=ouvido[j1]).ratio() > 0.75):
                continue
            t = palavras[j1]["ini"] if j1 < len(palavras) else (palavras[-1]["fim"] if palavras else 0)
            linhas.append(f"{int(t // 60):02d}:{t % 60:05.2f}  roteiro: {' '.join(esperado[i1:i2]) or '—'}  |  ouvido: "
                          f"{' '.join(ouvido[j1:j2]) or '—'}")
        taxa = sm.ratio() * 100
        rel = [f"concordância roteiro x áudio: {taxa:.1f}%",
               "(números por extenso, nomes estrangeiros e siglas costumam aparecer aqui; ouça cada trecho listado)", ""] + linhas
        (pasta / "conferencia_voz.txt").write_text("\n".join(rel), encoding="utf-8")
        print(f"concordância {taxa:.1f}% — {len(linhas)} trecho(s) para ouvir em 02-audio/conferencia_voz.txt")
    print(f"{len(palavras)} palavras -> palavras.json e legenda.srt")


if __name__ == "__main__":
    main()

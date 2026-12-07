"""Confere se o computador tem tudo para o kit funcionar (não mostra o valor de nenhuma chave).

uso:  python ferramentas/ambiente.py
"""
import importlib
import re
import shutil
import subprocess
import sys

from comum import KIT, achar_fonte, carregar_env, config, pasta_projetos

OK, FALTA, OPC = "[ok]   ", "[FALTA]", "[opc.] "


def versao_ffmpeg():
    try:
        r = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
        m = re.search(r"ffmpeg version n?(\d+)\.?(\d*)", r.stdout)
        return (int(m.group(1)), int(m.group(2) or 0)) if m else (0, 0)
    except FileNotFoundError:
        return None


def tem_modulo(nome):
    try:
        importlib.import_module(nome)
        return True
    except Exception:
        return False


def main():
    problemas = 0
    print("== Kit Vídeo Cinematográfico: conferência do ambiente ==\n")
    v = sys.version_info
    print((OK if v >= (3, 9) else FALTA), f"Python {v.major}.{v.minor} (precisa 3.9 ou mais novo)")
    problemas += v < (3, 9)

    fv = versao_ffmpeg()
    if fv is None:
        print(FALTA, "FFmpeg não encontrado -> veja LEIA-ME.md (passo 1)")
        problemas += 1
    else:
        print((OK if fv >= (5, 0) else FALTA), f"FFmpeg {fv[0]}.{fv[1]} (precisa 5.0 ou mais novo)")
        problemas += fv < (5, 0)
    print((OK if shutil.which("ffprobe") else FALTA), "ffprobe")

    print("\n-- bibliotecas Python --")
    obrig = {"numpy": "numpy", "PIL": "Pillow"}
    for mod, pacote in obrig.items():
        t = tem_modulo(mod)
        print((OK if t else FALTA), pacote)
        problemas += not t
    opcionais = {
        "edge_tts": "edge-tts      (voz GRÁTIS online, recomendada)",
        "yt_dlp": "yt-dlp        (trechos do YouTube/sites e baixar referências)",
        "faster_whisper": "faster-whisper (conferir a narração e legenda por palavra)",
        "gtts": "gTTS          (voz grátis simples, reserva)",
        "kokoro": "kokoro        (voz grátis OFFLINE, inglês/espanhol/francês/italiano/português/japonês)",
    }
    for mod, desc in opcionais.items():
        t = tem_modulo(mod) or (mod == "yt_dlp" and shutil.which("yt-dlp"))
        print((OK if t else OPC), desc)
    print((OK if shutil.which("piper") else OPC), "piper         (voz grátis OFFLINE por linha de comando)")

    print("\n-- chaves (config/.env) — só digo se está preenchida, nunca o valor --")
    env = carregar_env()
    for k, desc in [("PEXELS_API_KEY", "Pexels (vídeos e fotos grátis)"),
                    ("PIXABAY_API_KEY", "Pixabay (vídeos e fotos grátis)"),
                    ("ELEVENLABS_API_KEY", "ElevenLabs (voz; plano grátis tem limite mensal)"),
                    ("DARKPLANNER_API_KEY", "DarkPlanner (voz; só se você assina)"),
                    ("GEMINI_API_KEY", "Google AI Studio (voz Gemini; plano grátis com limite)")]:
        print((OK if env.get(k) else OPC), f"{k:22s} {desc}")
    print("        Sem chave nenhuma o kit funciona: Wikimedia Commons, NASA, Internet Archive e Openverse não pedem chave.")

    print("\n-- tipografia --")
    for fam in ("serif", "sans"):
        try:
            print(OK, f"{fam}: {achar_fonte(fam)}")
        except SystemExit as e:
            print(FALTA, fam, e)
            problemas += 1

    print("\n-- pastas --")
    print(OK, "kit:", KIT)
    print(OK, "projetos:", pasta_projetos(), "(mude em config/config.json -> pasta_projetos)")
    print(OK, "idioma padrão:", config()["idioma_padrao"])

    print()
    if problemas:
        print(f"{problemas} item(ns) obrigatório(s) faltando. Instale com:  python -m pip install -r requirements.txt")
        sys.exit(1)
    print("Tudo certo para começar. Itens [opc.] só são necessários se você for usar aquele recurso.")


if __name__ == "__main__":
    main()

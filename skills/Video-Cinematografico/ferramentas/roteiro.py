"""Ferramentas do roteiro: conferir antes de aprovar e extrair a narração limpa para a voz.

uso:
  python ferramentas/roteiro.py checar  --projeto P     (tamanho, tempo estimado, números, fontes, frases longas)
  python ferramentas/roteiro.py extrair --projeto P     (roteiro.md -> roteiro_tts.txt + roteiro_visual.json)

Formato do P/01-roteiro/roteiro.md (modelo em modelos/roteiro_modelo.md):
  ## NARRAÇÃO                      <- daqui para baixo é o texto do vídeo
  ### Capítulo 1 — Nome            <- capítulo (não é falado; vira marcador de tempo e cartão de capítulo)
  [VISUAL: o que aparece]          <- pista para a decupagem (não é falada)
  [MOTION: titulo | data | citacao | mapa | linha_tempo | numero ...]
  [SOM: impacto, whoosh...]
  [FONTE: 3]                       <- número da fonte na lista ## FONTES
  Texto da narração...             <- falado
  NOME: fala                       <- outra voz (opcional)
  ## FONTES                        <- lista numerada; daqui para baixo nada é falado
"""
import argparse
import re
from pathlib import Path

from comum import ler_json, projeto, salvar_json

PAL_MIN = {"pt": 145, "en": 150, "es": 150, "fr": 150, "it": 145, "de": 125, "pl": 125, "cs": 125, "ru": 125,
           "ja": 300, "ko": 250, "zh": 220}   # palavras/min de narração documental (ja/zh = caracteres)
ABREV = {
    "pt": [r"\ba\.C\.", r"\bd\.C\.", r"\bséc\.", r"\bsec\.", r"\bkm²?\b", r"\bkg\b", r"\bDr\.", r"\bSr\.", r"\betc\.",
           r"%", r"\bn[º°]", r"\bp\.\s?ex\.", r"\bvs\.?\b", r"\bkm/h\b", r"°C"],
    "en": [r"\bB\.?C\.?\b", r"\bA\.?D\.?\b", r"\bkm²?\b", r"\bDr\.", r"\betc\.", r"%", r"\bvs\.?\b", r"°[CF]"],
    "es": [r"\ba\.\s?C\.", r"\bd\.\s?C\.", r"\bkm²?\b", r"\bDr\.", r"\betc\.", r"%", r"°C"],
}
ABSOLUTOS = {
    "pt": ["comprovado", "comprovou", "provou", "100%", "sem dúvida", "certeza absoluta", "a verdade que escondem",
           "ninguém sabe", "a ciência não explica", "é fato que"],
    "en": ["proven", "100%", "no doubt", "they don't want you to know", "science can't explain"],
    "es": ["comprobado", "100%", "sin duda", "la ciencia no explica"],
}


def partes(md):
    txt = Path(md).read_text(encoding="utf-8")
    m = re.search(r"^##\s*NARRA[ÇC][ÃA]O.*$", txt, re.M | re.I)
    if not m:
        raise SystemExit("O roteiro.md precisa de uma linha '## NARRAÇÃO' antes do texto do vídeo (veja o modelo).")
    corpo = txt[m.end():]
    f = re.search(r"^##\s*FONTES.*$", corpo, re.M | re.I)
    fontes_txt = corpo[f.end():] if f else ""
    corpo = corpo[:f.start()] if f else corpo
    fontes = {}
    for l in fontes_txt.splitlines():
        mm = re.match(r"^\s*(\d+)[.)]\s+(.+)", l)
        if mm:
            fontes[mm.group(1)] = mm.group(2).strip()
    return corpo, fontes


def extrair(proj):
    md = proj / "01-roteiro" / "roteiro.md"
    corpo, fontes = partes(md)
    tts, visual = [], []
    pistas = {"visual": [], "motion": [], "som": [], "fonte": []}
    capitulo = ""
    paragrafo_aberto = False
    for bruta in corpo.splitlines():
        l = bruta.strip()
        if not l:
            if paragrafo_aberto:
                tts.append("")
            paragrafo_aberto = False
            continue
        if l.startswith(">") or l.startswith("<!--") or l == "---":
            continue
        mcap = re.match(r"^#{2,4}\s*(.+)$", l)
        if mcap:
            capitulo = mcap.group(1).strip()
            if tts and tts[-1] != "":
                tts.append("")
            tts += [f"# {capitulo}", ""]
            paragrafo_aberto = False
            continue
        so_pistas = True
        for tag, val in re.findall(r"\[(VISUAL|MOTION|SOM|FONTE)\s*:\s*([^\]]+)\]", l, re.I):
            pistas[tag.lower()].append(val.strip())
        resto = re.sub(r"\[[^\]]*\]", "", l).strip()
        if resto:
            so_pistas = False
        if so_pistas:
            continue
        if not paragrafo_aberto:
            visual.append({"capitulo": capitulo, "texto_inicio": " ".join(resto.split()[:10]),
                           **{k: v[:] for k, v in pistas.items()}})
            for v in pistas.values():
                v.clear()
        else:
            for k, v in pistas.items():
                visual[-1][k] += v
                v.clear()
        tts.append(re.sub(r"\s+", " ", resto.replace("**", "").replace("*", "").replace("_", " ")))
        paragrafo_aberto = True
    saida = "\n".join(tts).strip() + "\n"
    saida = re.sub(r"\n{3,}", "\n\n", saida)
    (proj / "01-roteiro" / "roteiro_tts.txt").write_text(saida, encoding="utf-8")
    salvar_json(proj / "01-roteiro" / "roteiro_visual.json", {"paragrafos": visual, "fontes": fontes})
    n = len(re.findall(r"\w+", re.sub(r"^#.*$", "", saida, flags=re.M)))
    print(f"roteiro_tts.txt: {n} palavras em {len(visual)} parágrafos; roteiro_visual.json com as pistas de imagem.")


def checar(proj):
    pj = ler_json(proj / "projeto.json")
    idi = pj.get("idioma", "pt-BR").split("-")[0].lower()
    corpo, fontes = partes(proj / "01-roteiro" / "roteiro.md")
    falado = "\n".join(re.sub(r"\[[^\]]*\]", "", l) for l in corpo.splitlines()
                       if l.strip() and not re.match(r"^\s*(#|>|<!--|---)", l))
    palavras = re.findall(r"\w+", falado)
    ppm = PAL_MIN.get(idi, 140)
    minutos = len(palavras) / ppm
    alvo = pj.get("minutos_alvo", 10)
    avisos, erros = [], []
    print(f"palavras faladas: {len(palavras)}  ->  ~{minutos:.1f} min a {ppm} pal/min (alvo {alvo} min)")
    if abs(minutos - alvo) / alvo > 0.15:
        avisos.append(f"duração estimada {minutos:.1f} min longe do alvo {alvo} min (±15%)")
    nums = sorted(set(re.findall(r"\b\d[\d.,]*\b", falado)))
    if nums:
        avisos.append("números em algarismo (escreva por extenso no texto falado para a voz não errar): " + ", ".join(nums[:25]))
    for pad in ABREV.get(idi, []):
        achados = re.findall(pad, falado)
        if achados:
            avisos.append(f"abreviação que a voz pode ler errado: {achados[0]!r} (escreva por extenso)")
    for frase in re.split(r"(?<=[.!?])\s+", falado):
        n = len(frase.split())
        if n > 35:
            avisos.append(f"frase longa ({n} palavras): {frase[:90]}...")
    baixo = falado.lower()
    for w in ABSOLUTOS.get(idi, []):
        if w in baixo:
            avisos.append(f"afirmação absoluta '{w}': confira se a fonte sustenta (ciência fala em evidência, não em certeza)")
    citadas = set(re.findall(r"\[FONTE\s*:\s*([\d,\s]+)\]", corpo, re.I))
    numeros = {x.strip() for grupo in citadas for x in grupo.split(",") if x.strip()}
    if not fontes:
        erros.append("sem lista '## FONTES' no fim do roteiro (vídeo de base científica precisa das fontes)")
    for nf in sorted(numeros - set(fontes)):
        erros.append(f"[FONTE: {nf}] citada mas não existe na lista ## FONTES")
    if fontes and not numeros:
        avisos.append("nenhum [FONTE: n] no texto: marque onde cada dado importante foi tirado")
    primeiro = next((p for p in re.split(r"\n\s*\n", falado) if p.strip()), "")
    if len(primeiro.split()) > 70:
        avisos.append(f"abertura com {len(primeiro.split())} palavras: o gancho rende mais com até ~60")
    for a in avisos:
        print("AVISO:", a)
    for e in erros:
        print("ERRO: ", e)
    print("ok" if not erros else f"{len(erros)} erro(s) para corrigir antes de aprovar")
    return not erros


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["checar", "extrair"])
    ap.add_argument("--projeto", required=True)
    a = ap.parse_args()
    proj = projeto(a.projeto)
    if a.cmd == "extrair":
        extrair(proj)
    else:
        raise SystemExit(0 if checar(proj) else 1)


if __name__ == "__main__":
    main()

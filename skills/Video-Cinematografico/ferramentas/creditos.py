"""Monta os créditos (mídia + fontes científicas) para a descrição do vídeo, só com o que foi usado de fato.

uso:  python ferramentas/creditos.py --projeto P
saída: 05-entrega/creditos.txt
"""
import argparse

from comum import ler_creditos, ler_json, projeto

NOMES = {"pexels": "Pexels", "pixabay": "Pixabay", "wikimedia": "Wikimedia Commons", "nasa": "NASA",
         "archive": "Internet Archive", "openverse": "Openverse", "youtube": "YouTube (Creative Commons)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    a = ap.parse_args()
    proj = projeto(a.projeto)
    pj = ler_json(proj / "projeto.json")
    dec = ler_json(proj / "04-montagem" / "decupagem.json", {"tomadas": [], "audio": {}})
    usados = {t.get("fonte") for t in dec["tomadas"] if t.get("fonte")}
    usados |= {s.get("arquivo") for t in dec["tomadas"] for s in t.get("sobreposicoes", []) if s.get("arquivo")}
    if dec.get("audio", {}).get("musica"):
        usados.add(dec["audio"]["musica"])
    por_fonte, vistos = {}, set()
    for c in ler_creditos(proj):
        if c["arquivo"] not in usados or (c["fonte"], c["id"]) in vistos:
            continue
        vistos.add((c["fonte"], c["id"]))
        por_fonte.setdefault(c["fonte"], []).append(c)
    pt = pj.get("idioma", "pt-BR").startswith("pt")
    L = [("FONTES E REFERÊNCIAS" if pt else "SOURCES AND REFERENCES"), ""]
    fontes = ler_json(proj / "01-roteiro" / "roteiro_visual.json", {"fontes": {}}).get("fontes", {})
    for n, ref in sorted(fontes.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 999):
        L.append(f"[{n}] {ref}")
    L += ["", "IMAGENS E VÍDEOS" if pt else "FOOTAGE AND IMAGES"]
    for fonte, itens in sorted(por_fonte.items()):
        nome = NOMES.get(fonte.split(":")[0], NOMES.get("youtube") if fonte.startswith("youtube") else fonte)
        precisa_atrib = fonte not in ("pexels", "pixabay")
        if not precisa_atrib:
            autores = sorted({c["autor"] for c in itens if c["autor"]})
            L.append(f"- {nome}: {', '.join(autores[:40])}")
        else:
            L.append(f"- {nome}:")
            for c in itens:
                L.append(f"    \"{c['titulo'][:70]}\" — {c['autor'] or 's/ autor'} — {c['licenca']} — {c['url_pagina']}")
    musica = dec.get("audio", {}).get("musica", "")
    if musica:
        L += ["", ("MÚSICA: " if pt else "MUSIC: ") + (
            "trilha sintetizada pelo próprio autor" if "drone_" in musica else "<preencha título/autor/licença da trilha>")]
    destino = proj / "05-entrega" / "creditos.txt"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print("\n->", destino)


if __name__ == "__main__":
    main()

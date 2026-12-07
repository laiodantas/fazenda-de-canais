"""Apaga os temporários de um projeto depois da entrega (render em cache, folhas de candidatos, amostras de voz).
NÃO apaga mídia escolhida, narração, roteiro nem o vídeo final.

uso:  python ferramentas/limpar.py --projeto P [--sim]     (sem --sim só mostra o que seria apagado)
"""
import argparse
import shutil

from comum import projeto


def tamanho(p):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else (p.stat().st_size if p.exists() else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--sim", action="store_true")
    a = ap.parse_args()
    proj = projeto(a.projeto)
    alvos = [proj / "04-montagem" / "_render", proj / "03-midia" / "candidatos", proj / "02-audio" / "amostras",
             proj / "03-midia" / "motion" / "_galeria", proj / "05-entrega" / "_conferencia"]
    alvos += list((proj / "05-entrega").glob("*_previa*.mp4")) + list((proj / "05-entrega").glob("*_trecho*.mp4"))
    total = 0
    for p in alvos:
        if p.exists():
            t = tamanho(p)
            total += t
            print(f"{'apagando' if a.sim else 'apagaria'}: {p.relative_to(proj)}  ({t / 1e6:.1f} MB)")
            if a.sim:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    print(f"total: {total / 1e6:.1f} MB" + ("" if a.sim else "  — rode com --sim para apagar"))


if __name__ == "__main__":
    main()

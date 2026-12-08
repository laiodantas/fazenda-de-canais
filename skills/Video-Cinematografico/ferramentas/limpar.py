"""Envia temporários de um projeto para a Lixeira depois da entrega (render em cache, folhas de candidatos, amostras de voz).
NÃO apaga mídia escolhida, narração, roteiro nem o vídeo final.

uso:  python ferramentas/limpar.py --projeto P [--apagar]  (sem --apagar ou com --sim apenas simula)
"""
import argparse
import shutil
from datetime import datetime
from pathlib import Path

from comum import projeto


def tamanho(p):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else (p.stat().st_size if p.exists() else 0)


def enviar_lixeira_seguro(p: Path) -> str:
    try:
        from send2trash import send2trash
        send2trash(str(p))
        return "lixeira do sistema"
    except Exception:
        dest_root = p.parents[1] / "_lixeira_local" / datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_root.mkdir(parents=True, exist_ok=True)
        dest = dest_root / p.name
        shutil.move(str(p), str(dest))
        return f"movido para {dest}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--apagar", action="store_true", help="Envia temporários listados para a Lixeira")
    ap.add_argument("--sim", action="store_true", help="Apenas simula (dry-run); use --apagar para executar")
    a = ap.parse_args()
    executar = bool(a.apagar and not a.sim)
    proj = projeto(a.projeto)
    alvos = [proj / "04-montagem" / "_render", proj / "03-midia" / "candidatos", proj / "02-audio" / "amostras",
             proj / "03-midia" / "motion" / "_galeria", proj / "05-entrega" / "_conferencia"]
    alvos += list((proj / "05-entrega").glob("*_previa*.mp4")) + list((proj / "05-entrega").glob("*_trecho*.mp4"))
    total = 0
    for p in alvos:
        if p.exists():
            t = tamanho(p)
            total += t
            if executar:
                destino = enviar_lixeira_seguro(p)
                print(f"enviado ({destino}): {p.relative_to(proj)}  ({t / 1e6:.1f} MB)")
            else:
                print(f"simulação (lixeira): {p.relative_to(proj)}  ({t / 1e6:.1f} MB)")
    print(f"total: {total / 1e6:.1f} MB" + ("" if executar else "  — rode com --apagar para enviar à Lixeira"))


if __name__ == "__main__":
    main()

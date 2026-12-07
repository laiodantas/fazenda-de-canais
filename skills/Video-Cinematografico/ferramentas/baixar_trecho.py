"""Trechos de vídeos do YouTube e de outros sites (Vimeo, Dailymotion, Internet Archive, sites de museus/universidades...)
usando yt-dlp, com verificação de licença e registro em 03-midia/creditos.csv.

uso:
  python ferramentas/baixar_trecho.py buscar "roman colosseum drone" [--n 10] [--todos]
        (padrão: só vídeos marcados como Creative Commons no YouTube)
  python ferramentas/baixar_trecho.py info  <URL>
  python ferramentas/baixar_trecho.py trecho <URL> --inicio 1:10 --fim 1:18 --projeto P [--tomada 5]
                                      [--permissao "autorizado por e-mail em 20/11"]

REGRAS (o kit cobra isso na conferência):
  - YouTube: use só vídeos com licença Creative Commons (CC BY) — e dê o crédito — ou material SEU / com autorização
    escrita. "Uso justo" não é garantia: trecho de canal alheio pode gerar reivindicação e derrubar a monetização.
  - Sites oficiais (NASA, ESA, museus, universidades): leia a página de termos; muitos liberam com crédito.
  - Nunca use trechos de filmes, séries, telejornais ou documentários comerciais.
  - Pause entre downloads (o kit espera alguns segundos sozinho) para não ser bloqueado.
"""
import argparse
import json
import subprocess
import sys
import time

from comum import exe, ler_json, projeto, registrar_credito, salvar_json, seg, slug

CC_FILTRO = "EgIwAQ%253D%253D"   # filtro "Creative Commons" da busca do YouTube


def ytdlp(*args, capturar=True):
    cmd = [sys.executable, "-m", "yt_dlp", "--no-warnings", *args]
    r = subprocess.run(cmd, capture_output=capturar, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        if "No module named yt_dlp" in (r.stderr or ""):
            raise SystemExit("Instale:  python -m pip install -U yt-dlp")
        raise SystemExit("yt-dlp falhou:\n" + (r.stderr or "")[-1500:])
    return r.stdout


def info(url):
    d = json.loads(ytdlp("-J", "--no-playlist", url))
    return {"titulo": d.get("title", ""), "canal": d.get("channel") or d.get("uploader", ""),
            "licenca": d.get("license") or "", "duracao": d.get("duration") or 0, "url": d.get("webpage_url", url),
            "id": d.get("id", ""), "site": d.get("extractor_key", "")}


def eh_cc(lic):
    return "creative commons" in (lic or "").lower() or "cc by" in (lic or "").lower()


def cmd_buscar(a):
    termo = a.termo.replace(" ", "+")
    url = f"https://www.youtube.com/results?search_query={termo}" + ("" if a.todos else f"&sp={CC_FILTRO}")
    d = json.loads(ytdlp("-J", "--flat-playlist", "--playlist-end", str(a.n), url))
    print(("Resultados (TODOS — confira a licença de cada um com 'info')" if a.todos
           else "Resultados marcados como Creative Commons (confirme com 'info' antes de usar)") + ":")
    for i, e in enumerate(d.get("entries", []) or [], 1):
        dur = e.get("duration") or 0
        print(f"{i:2d}. {e.get('title', '')[:70]}  [{e.get('channel') or e.get('uploader') or ''}]  "
              f"{int(dur // 60)}:{int(dur % 60):02d}  https://www.youtube.com/watch?v={e.get('id')}")


def cmd_info(a):
    i = info(a.url)
    print(json.dumps(i, ensure_ascii=False, indent=1))
    if i["site"].lower().startswith("youtube"):
        print("LICENÇA OK (Creative Commons) — use com crédito." if eh_cc(i["licenca"])
              else "ATENÇÃO: licença padrão do YouTube. Só use com autorização escrita do dono.")


def cmd_trecho(a):
    proj = projeto(a.projeto)
    i = info(a.url)
    youtube = i["site"].lower().startswith("youtube")
    if youtube and not eh_cc(i["licenca"]) and not a.permissao:
        raise SystemExit(f"'{i['titulo']}' NÃO é Creative Commons (licença: {i['licenca'] or 'padrão do YouTube'}).\n"
                         "Escolha outro vídeo ou, se você tem autorização escrita do dono, rode de novo com "
                         "--permissao \"como e quando foi autorizado\".")
    ini, fim = seg(a.inicio), seg(a.fim)
    if fim <= ini:
        raise SystemExit("--fim precisa ser depois de --inicio")
    pasta = proj / "03-midia" / "video"
    pasta.mkdir(parents=True, exist_ok=True)
    nome = f"{slug(i['site'], 12)}_{slug(i['id'], 20)}_{int(ini)}-{int(fim)}"
    destino = pasta / f"{nome}.mp4"
    if not destino.exists():
        ytdlp("-f", "bv*[height<=1080][ext=mp4]+ba/bv*[height<=1080]+ba/b", "--merge-output-format", "mp4",
              "--download-sections", f"*{ini}-{fim}", "--force-keyframes-at-cuts", "--no-playlist",
              "-o", str(pasta / f"{nome}.%(ext)s"), a.url, capturar=False)
        time.sleep(4)                                   # respeita o site
    if not destino.exists():
        achados = list(pasta.glob(nome + ".*"))
        if not achados:
            raise SystemExit("download não gerou arquivo")
        subprocess.run([exe("ffmpeg"), "-v", "error", "-y", "-i", str(achados[0]), "-c:v", "libx264", "-crf", "18",
                        "-an", str(destino)], check=True)
        achados[0].unlink()
    rel = destino.relative_to(proj).as_posix()
    registrar_credito(proj, arquivo=rel, fonte=i["site"].lower(), id=i["id"], titulo=i["titulo"], autor=i["canal"],
                      licenca=i["licenca"] or ("autorização: " + a.permissao if a.permissao else "ver página"),
                      url_pagina=i["url"], url_arquivo="", tomada=a.tomada or "",
                      obs=f"trecho {a.inicio}-{a.fim}" + (f"; permissão: {a.permissao}" if a.permissao else ""))
    print("trecho salvo:", rel)
    if a.tomada:
        arq = proj / "04-montagem" / "decupagem.json"
        if arq.exists():
            dec = ler_json(arq)
            for t in dec["tomadas"]:
                if t["id"] == a.tomada:
                    t["fonte"], t["tipo"], t["de"] = rel, "video", 0.0
            salvar_json(arq, dec)
            print(f"tomada {a.tomada} agora usa {rel}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("termo")
    b.add_argument("--n", type=int, default=10)
    b.add_argument("--todos", action="store_true")
    i = sub.add_parser("info")
    i.add_argument("url")
    t = sub.add_parser("trecho")
    t.add_argument("url")
    t.add_argument("--inicio", required=True)
    t.add_argument("--fim", required=True)
    t.add_argument("--projeto", required=True)
    t.add_argument("--tomada", type=int)
    t.add_argument("--permissao", default="")
    a = ap.parse_args()
    {"buscar": cmd_buscar, "info": cmd_info, "trecho": cmd_trecho}[a.cmd](a)


if __name__ == "__main__":
    main()

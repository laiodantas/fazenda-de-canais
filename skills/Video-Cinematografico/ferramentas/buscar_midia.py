"""Busca e baixa vídeos/imagens de bancos gratuitos, sempre registrando fonte e licença em 03-midia/creditos.csv.

uso:
  python ferramentas/buscar_midia.py buscar --projeto P --termo "ancient egypt pyramid" [--tipo video|imagem|tudo]
                                     [--fontes pexels,pixabay,wikimedia,nasa,archive,openverse] [--n 6] [--tomada 12]
      -> 03-midia/candidatos/<termo>.json + <termo>.png (folha numerada: a IA ABRE a imagem e escolhe)
  python ferramentas/buscar_midia.py baixar --projeto P --candidatos <termo> --escolha 3 [--tomada 12]
                                     [--inicio 0 --dur 20]   (trecho, para filmes longos do Internet Archive)
  python ferramentas/buscar_midia.py lote --projeto P [--auto] [--n 6]
      -> para cada tomada da decupagem com 'busca' e sem 'fonte': busca e faz a folha.
         Com --auto baixa o melhor candidato ainda não usado e grava a 'fonte' na tomada (depois CONFIRA a folha).

Fontes (chave em config/.env só para Pexels e Pixabay; as outras são abertas):
  pexels     vídeo e foto, licença Pexels (uso livre, sem atribuição obrigatória)          PEXELS_API_KEY
  pixabay    vídeo e foto, Pixabay Content License                                        PIXABAY_API_KEY
  wikimedia  Wikimedia Commons: mapas, artefatos, museus, sítios arqueológicos (CC/domínio público; ATRIBUIR)
  nasa       NASA Image and Video Library (geralmente domínio público)
  archive    Internet Archive: filmes antigos/domínio público e Creative Commons (confira a licença do item)
  openverse  imagens Creative Commons de vários acervos (ATRIBUIR conforme a licença)
Dica: busque em INGLÊS (os acervos respondem muito melhor).
"""
import argparse
import html
import re
import subprocess
import time
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from comum import (achar_fonte, baixar_arquivo, baixar_json, carregar_env, exe, ler_json, licenca_comercial_ok,
                   projeto, q, registrar_credito, ler_creditos, salvar_json, slug, user_agent)

TODAS = ["pexels", "pixabay", "wikimedia", "nasa", "archive", "openverse"]
FALHAS = {}


def limpar_html(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


# ------------------------------------------------------------------ fontes
def b_pexels(termo, tipo, n, orient):
    k = carregar_env().get("PEXELS_API_KEY")
    if not k:
        return []
    out = []
    h = {"Authorization": k}
    if tipo in ("video", "tudo"):
        d = baixar_json(f"https://api.pexels.com/videos/search?query={q(termo)}&per_page={n}&orientation={orient}", h)
        for v in d.get("videos", []):
            arqs = sorted([f for f in v.get("video_files", []) if f.get("width") and f.get("link")],
                          key=lambda f: (abs(f["width"] - 1920), -f["width"]))
            if not arqs:
                continue
            out.append({"fonte": "pexels", "tipo": "video", "id": str(v["id"]), "titulo": v.get("url", "").rstrip("/").split("/")[-1],
                        "autor": (v.get("user") or {}).get("name", ""), "licenca": "Pexels License",
                        "url_pagina": v.get("url", ""), "url_arquivo": arqs[0]["link"], "miniatura": v.get("image", ""),
                        "w": arqs[0]["width"], "h": arqs[0]["height"], "dur": v.get("duration", 0)})
    if tipo in ("imagem", "tudo"):
        d = baixar_json(f"https://api.pexels.com/v1/search?query={q(termo)}&per_page={n}&orientation={orient}", h)
        for p in d.get("photos", []):
            out.append({"fonte": "pexels", "tipo": "imagem", "id": str(p["id"]), "titulo": p.get("alt", "")[:80],
                        "autor": p.get("photographer", ""), "licenca": "Pexels License", "url_pagina": p.get("url", ""),
                        "url_arquivo": p["src"].get("original"), "miniatura": p["src"].get("medium"),
                        "w": p.get("width", 0), "h": p.get("height", 0), "dur": 0})
    return out


def b_pixabay(termo, tipo, n, orient):
    k = carregar_env().get("PIXABAY_API_KEY")
    if not k:
        return []
    out = []
    n = max(3, min(200, n))
    if tipo in ("video", "tudo"):
        d = baixar_json(f"https://pixabay.com/api/videos/?key={k}&q={q(termo)}&per_page={n}&safesearch=true")
        for v in d.get("hits", []):
            vs = v.get("videos", {})
            esc = vs.get("large") if (vs.get("large") or {}).get("url") else vs.get("medium", {})
            if not esc or not esc.get("url"):
                continue
            mini = esc.get("thumbnail") or (vs.get("medium") or {}).get("thumbnail") or \
                (f"https://i.vimeocdn.com/video/{v['picture_id']}_640x360.jpg" if v.get("picture_id") else "")
            out.append({"fonte": "pixabay", "tipo": "video", "id": str(v["id"]), "titulo": v.get("tags", "")[:80],
                        "autor": v.get("user", ""), "licenca": "Pixabay Content License", "url_pagina": v.get("pageURL", ""),
                        "url_arquivo": esc["url"], "miniatura": mini, "w": esc.get("width", 0), "h": esc.get("height", 0),
                        "dur": v.get("duration", 0)})
    if tipo in ("imagem", "tudo"):
        ori = {"landscape": "horizontal", "portrait": "vertical"}.get(orient, "all")
        d = baixar_json(f"https://pixabay.com/api/?key={k}&q={q(termo)}&per_page={n}&image_type=photo&orientation={ori}&safesearch=true")
        for p in d.get("hits", []):
            out.append({"fonte": "pixabay", "tipo": "imagem", "id": str(p["id"]), "titulo": p.get("tags", "")[:80],
                        "autor": p.get("user", ""), "licenca": "Pixabay Content License", "url_pagina": p.get("pageURL", ""),
                        "url_arquivo": p.get("largeImageURL"), "miniatura": p.get("webformatURL"),
                        "w": p.get("imageWidth", 0), "h": p.get("imageHeight", 0), "dur": 0})
    return out


def b_wikimedia(termo, tipo, n, orient):
    out = []
    filtros = {"imagem": ["filetype:bitmap"], "video": ["filetype:video"], "tudo": ["filetype:bitmap", "filetype:video"]}[tipo]
    for ft in filtros:
        url = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
               f"&gsrlimit={n}&gsrsearch={q(termo + ' ' + ft)}&prop=imageinfo&iiprop=url|size|extmetadata|mime&iiurlwidth=500")
        d = baixar_json(url)
        for pg in (d.get("query", {}).get("pages", {}) or {}).values():
            ii = (pg.get("imageinfo") or [{}])[0]
            meta = ii.get("extmetadata", {})
            mime = ii.get("mime", "")
            eh_video = mime.startswith("video")
            url_arq = ii.get("url", "")
            larg = ii.get("width") or 0
            passo = next((p_ for p_ in (3840, 1920, 1280, 960, 500) if larg >= p_), 0)
            if not eh_video and passo and ii.get("thumburl") and re.search(r"/\d+px-", ii["thumburl"]):
                # o Wikimedia recusa (429) original direto e tamanho fora do padrão: usa o maior passo padrão que cabe
                url_arq = re.sub(r"/\d+px-", f"/{passo}px-", ii["thumburl"])
            out.append({"fonte": "wikimedia", "tipo": "video" if eh_video else "imagem", "id": str(pg.get("pageid")),
                        "titulo": pg.get("title", "").replace("File:", "")[:90],
                        "autor": limpar_html(meta.get("Artist", {}).get("value", ""))[:80],
                        "licenca": meta.get("LicenseShortName", {}).get("value", "ver página"),
                        "url_pagina": ii.get("descriptionurl", ""), "url_arquivo": url_arq,
                        "miniatura": ii.get("thumburl", ""), "w": ii.get("width", 0), "h": ii.get("height", 0),
                        "dur": float(ii.get("duration", 0) or 0)})
    return out


def b_nasa(termo, tipo, n, orient):
    out = []
    tipos = {"imagem": "image", "video": "video", "tudo": "image,video"}[tipo]
    d = baixar_json(f"https://images-api.nasa.gov/search?q={q(termo)}&media_type={tipos}&page_size={n}")
    for it in d.get("collection", {}).get("items", [])[:n * 2]:
        dados = (it.get("data") or [{}])[0]
        mini = next((l["href"] for l in it.get("links", []) if l.get("rel") == "preview"), "")
        out.append({"fonte": "nasa", "tipo": "video" if dados.get("media_type") == "video" else "imagem",
                    "id": dados.get("nasa_id", ""), "titulo": dados.get("title", "")[:90],
                    "autor": dados.get("photographer") or dados.get("center", "NASA"),
                    "licenca": "NASA (geralmente domínio público; não sugira endosso da NASA)",
                    "url_pagina": f"https://images.nasa.gov/details/{q(dados.get('nasa_id', ''))}",
                    "url_arquivo": it.get("href", ""), "miniatura": mini, "w": 0, "h": 0, "dur": 0})
    return out


def b_archive(termo, tipo, n, orient):
    if tipo == "imagem":
        mt = "image"
    else:
        mt = "movies"
    consulta = (f'({termo}) AND mediatype:({mt}) AND (licenseurl:*publicdomain* OR licenseurl:*creativecommons*) '
                'AND NOT licenseurl:*nc* AND NOT licenseurl:*nd*')
    d = baixar_json("https://archive.org/advancedsearch.php?q=" + q(consulta) +
                    f"&fl[]=identifier&fl[]=title&fl[]=licenseurl&fl[]=creator&rows={n}&output=json")
    out = []
    for doc in d.get("response", {}).get("docs", []):
        ident = doc["identifier"]
        cri = doc.get("creator", "")
        out.append({"fonte": "archive", "tipo": "video" if mt == "movies" else "imagem", "id": ident,
                    "titulo": str(doc.get("title", ""))[:90], "autor": cri if isinstance(cri, str) else ", ".join(cri),
                    "licenca": doc.get("licenseurl", ""), "url_pagina": f"https://archive.org/details/{ident}",
                    "url_arquivo": "", "miniatura": f"https://archive.org/services/img/{ident}", "w": 0, "h": 0, "dur": 0})
    return out


def b_openverse(termo, tipo, n, orient):
    if tipo == "video":
        return []
    d = baixar_json(f"https://api.openverse.org/v1/images/?q={q(termo)}&page_size={n}&mature=false"
                    "&license_type=commercial,modification", timeout=25)
    out = []
    for r in d.get("results", []):
        out.append({"fonte": "openverse", "tipo": "imagem", "id": r.get("id", ""), "titulo": (r.get("title") or "")[:90],
                    "autor": r.get("creator") or "", "licenca": f"CC {r.get('license', '').upper()} {r.get('license_version', '')}".strip(),
                    "url_pagina": r.get("foreign_landing_url", ""), "url_arquivo": r.get("url", ""),
                    "miniatura": r.get("thumbnail") or r.get("url", ""), "w": r.get("width") or 0, "h": r.get("height") or 0, "dur": 0})
    return out


BUSCADORES = {"pexels": b_pexels, "pixabay": b_pixabay, "wikimedia": b_wikimedia, "nasa": b_nasa,
              "archive": b_archive, "openverse": b_openverse}


# ------------------------------------------------------------------ folha de candidatos
def fonte_pil(t):
    try:
        return ImageFont.truetype(achar_fonte("sans"), t)
    except Exception:
        return ImageFont.load_default()


def miniatura(url):
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": user_agent()}), timeout=20) as r:
            return Image.open(BytesIO(r.read())).convert("RGB")
    except Exception:
        return None


def folha(cands, destino, titulo):
    cols, lw, lh = 4, 360, 203
    linhas = (len(cands) + cols - 1) // cols
    im = Image.new("RGB", (cols * lw, linhas * (lh + 46) + 36), (18, 18, 20))
    d = ImageDraw.Draw(im)
    ft, fg = fonte_pil(14), fonte_pil(22)
    d.text((8, 6), titulo[:110], fill=(240, 240, 240), font=fonte_pil(18))
    for i, c in enumerate(cands):
        x, y = (i % cols) * lw, 36 + (i // cols) * (lh + 46)
        m = miniatura(c["miniatura"]) if c.get("miniatura") else None
        if m:
            m.thumbnail((lw - 6, lh))
            im.paste(m, (x + (lw - m.width) // 2, y))
        d.rectangle([x + 4, y + 4, x + 40, y + 34], fill=(0, 0, 0))
        d.text((x + 10, y + 6), str(i + 1), fill=(255, 210, 90), font=fg)
        info = ("[NC/ND NAO USAR] " if not c.get("licenca_ok", True) else "") + f"{c['fonte']} {c['tipo']}" + (f" {c['dur']:.0f}s" if c.get("dur") else "") + \
               (f" {c['w']}x{c['h']}" if c.get("w") else "")
        d.text((x + 4, y + lh + 3), info, fill=(220, 220, 220), font=ft)
        d.text((x + 4, y + lh + 22), (c.get("titulo") or "")[:46], fill=(160, 160, 160), font=ft)
    im.save(destino)


def buscar(proj, termo, tipo, fontes, n, tomada=None, orient="landscape", silencioso=False):
    cands = []
    for f in fontes:
        if FALHAS.get(f, 0) >= 2:
            continue                                 # fonte fora do ar nesta rodada: não perde tempo
        try:
            achados = BUSCADORES[f](termo, tipo, n, orient)
            cands += achados[:n]
            FALHAS[f] = 0
        except Exception as e:
            FALHAS[f] = FALHAS.get(f, 0) + 1
            print(f"   {f}: falhou ({str(e)[:120]})")
    for c in cands:
        c["licenca_ok"] = licenca_comercial_ok(c.get("licenca"))
    usados = {(c["fonte"], c["id"]) for c in ler_creditos(proj)}
    for c in cands:
        c["ja_usado"] = (c["fonte"], c["id"]) in usados
    pasta = proj / "03-midia" / "candidatos"
    pasta.mkdir(parents=True, exist_ok=True)
    nome = slug(termo, 50) + (f"_t{tomada}" if tomada else "")
    salvar_json(pasta / f"{nome}.json", {"termo": termo, "tipo": tipo, "tomada": tomada, "candidatos": cands})
    if cands:
        folha(cands, pasta / f"{nome}.png", f"'{termo}'" + (f"  (tomada {tomada})" if tomada else "") +
              "  — números = --escolha;  * = já usado neste vídeo")
    if not silencioso:
        print(f"{len(cands)} candidatos -> {pasta / (nome + '.png')}")
        for i, c in enumerate(cands, 1):
            print(f"  {i:2d}. [{c['fonte']}/{c['tipo']}] {c.get('titulo', '')[:60]}  {c.get('dur') or ''}"
                  f"{'  *já usado' if c['ja_usado'] else ''}{'  (licença NC/ND: não usar)' if not c['licenca_ok'] else ''}")
    return nome, cands


# ------------------------------------------------------------------ download
def resolver_url(c):
    if c["fonte"] == "nasa" and c["url_arquivo"].endswith("collection.json"):
        lista = baixar_json(c["url_arquivo"])
        pref = ["~orig.mp4", "~large.mp4", "~medium.mp4", "~orig.jpg", "~large.jpg", "~medium.jpg"] if c["tipo"] == "video" \
            else ["~orig.jpg", "~large.jpg", "~medium.jpg", "~orig.png"]
        for p in pref:
            for u in lista:
                if u.endswith(p):
                    return u.replace("http://", "https://")
        return lista[0]
    if c["fonte"] == "archive" and not c["url_arquivo"]:
        meta = baixar_json(f"https://archive.org/metadata/{c['id']}")
        arqs = meta.get("files", [])
        if c["tipo"] == "video":
            boas = [f for f in arqs if f.get("name", "").lower().endswith(".mp4")]
            boas.sort(key=lambda f: ("512kb" in f["name"].lower(), -int(f.get("size", 0) or 0)))
        else:
            boas = [f for f in arqs if f.get("name", "").lower().endswith((".jpg", ".jpeg", ".png"))]
        if not boas:
            raise SystemExit("Esse item do Internet Archive não tem MP4/JPG direto. Use baixar_trecho.py com a página.")
        return f"https://archive.org/download/{c['id']}/{q(boas[0]['name'])}"
    return c["url_arquivo"]


def baixar(proj, nome, escolha, tomada=None, inicio=0.0, dur=0.0, aceitar_licenca=False):
    dados = ler_json(proj / "03-midia" / "candidatos" / f"{nome}.json")
    c = dados["candidatos"][escolha - 1]
    if not licenca_comercial_ok(c.get("licenca")) and not aceitar_licenca:
        raise SystemExit(f"Licença '{c.get('licenca')}' proíbe uso comercial ou alteração (NC/ND). Escolha outro.")
    url = resolver_url(c)
    ext = Path(url.split("?")[0]).suffix.lower() or (".mp4" if c["tipo"] == "video" else ".jpg")
    if ext not in (".mp4", ".mov", ".webm", ".ogv", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"):
        ext = ".mp4" if c["tipo"] == "video" else ".jpg"
    pasta = proj / "03-midia" / ("video" if c["tipo"] == "video" else "imagem")
    destino = pasta / f"{c['fonte']}_{slug(c['id'], 40)}{ext}"
    if c["fonte"] == "archive" and c["tipo"] == "video":   # filmes longos: só o trecho
        dur = dur or 25
        destino = destino.with_name(destino.stem + f"_{int(inicio)}s.mp4")
        subprocess.run([exe("ffmpeg"), "-v", "error", "-y", "-ss", str(inicio), "-i", url, "-t", str(dur), "-an",
                        "-c:v", "libx264", "-crf", "18", "-preset", "fast", str(destino)], check=True)
    elif not destino.exists():
        for tentativa in range(3):
            try:
                baixar_arquivo(url, destino, headers={"Referer": c.get("url_pagina", "")} if c["fonte"] == "pixabay" else None)
                break
            except Exception as e:
                if "429" in str(e) and tentativa < 2:
                    espera = 8 * (tentativa + 1)
                    print(f"   acervo pediu calma (429); esperando {espera} s...")
                    time.sleep(espera)
                    continue
                raise
        if c["fonte"] == "wikimedia":
            time.sleep(1.5)                          # política do Wikimedia: sem rajadas
    if ext in (".webm", ".ogv", ".tif", ".tiff") and c["tipo"] == "video":
        mp4 = destino.with_suffix(".mp4")
        subprocess.run([exe("ffmpeg"), "-v", "error", "-y", "-i", str(destino), "-an", "-c:v", "libx264", "-crf", "18",
                        "-preset", "fast", "-pix_fmt", "yuv420p", str(mp4)], check=True)
        destino.unlink()
        destino = mp4
    rel = destino.relative_to(proj).as_posix()
    registrar_credito(proj, arquivo=rel, fonte=c["fonte"], id=c["id"], titulo=c.get("titulo", ""), autor=c.get("autor", ""),
                      licenca=c.get("licenca", ""), url_pagina=c.get("url_pagina", ""), url_arquivo=url,
                      tomada=tomada or "", obs=f"trecho {inicio}+{dur}s" if c["fonte"] == "archive" and c["tipo"] == "video" else "")
    print("baixado:", rel, f"({c['licenca']})")
    return rel, c


# ------------------------------------------------------------------ lote pela decupagem
def lote(proj, auto, n, fontes, tipo_padrao):
    arq = proj / "04-montagem" / "decupagem.json"
    dec = ler_json(arq)
    W, H = dec["formato"]["largura"], dec["formato"]["altura"]
    orient = "portrait" if H > W else "landscape"
    usados = {r["arquivo"] for r in ler_creditos(proj)} | {t["fonte"] for t in dec["tomadas"] if t.get("fonte")}
    feitos = 0
    for t in dec["tomadas"]:
        if t.get("fonte") or not t.get("busca") or t.get("tipo") == "motion":
            continue
        tipo = t.get("tipo") or tipo_padrao
        nome, cands = buscar(proj, t["busca"], tipo, fontes, n, tomada=t["id"], orient=orient, silencioso=True)
        print(f"tomada {t['id']}: '{t['busca']}' -> {len(cands)} candidatos")
        if auto and cands:
            precisa = (t["fim"] - t["inicio"]) + 1.0
            ordem = sorted([i for i in range(len(cands)) if cands[i]["licenca_ok"]], key=lambda i: (
                cands[i]["ja_usado"],
                cands[i]["tipo"] != (t.get("tipo") or "video"),
                cands[i]["tipo"] == "video" and 0 < (cands[i].get("dur") or 99) < precisa,
                (cands[i].get("w") or 1920) < min(1280, W * 0.66),
                i))
            for i in ordem:
                try:
                    rel, c = baixar(proj, nome, i + 1, tomada=t["id"])
                except Exception as e:
                    print(f"   falhou candidato {i + 1}: {str(e)[:100]}")
                    continue
                if rel in usados:
                    continue
                usados.add(rel)
                t["fonte"], t["tipo"] = rel, c["tipo"]
                t["obs"] = (t.get("obs", "") + " | auto: confira a folha " + nome + ".png").strip(" |")
                break
        feitos += 1
        salvar_json(arq, dec)
        time.sleep(0.4)
    print(f"{feitos} tomada(s) processada(s).", "Abra as folhas em 03-midia/candidatos/ e troque o que não casar com a fala."
          if auto else "Abra as folhas em 03-midia/candidatos/ e baixe com: buscar_midia.py baixar --candidatos <nome> --escolha N --tomada ID")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("buscar")
    b.add_argument("--projeto", required=True)
    b.add_argument("--termo", required=True)
    b.add_argument("--tipo", default="tudo", choices=["video", "imagem", "tudo"])
    b.add_argument("--fontes", default=",".join(TODAS))
    b.add_argument("--n", type=int, default=6)
    b.add_argument("--tomada", type=int)
    d = sub.add_parser("baixar")
    d.add_argument("--projeto", required=True)
    d.add_argument("--candidatos", required=True)
    d.add_argument("--escolha", type=int, required=True)
    d.add_argument("--tomada", type=int)
    d.add_argument("--inicio", type=float, default=0.0)
    d.add_argument("--dur", type=float, default=0.0)
    d.add_argument("--aceitar-licenca", action="store_true", help="só para material com autorização própria")
    lt = sub.add_parser("lote")
    lt.add_argument("--projeto", required=True)
    lt.add_argument("--auto", action="store_true")
    lt.add_argument("--n", type=int, default=6)
    lt.add_argument("--fontes", default="pexels,pixabay,wikimedia")
    lt.add_argument("--tipo", default="video", choices=["video", "imagem", "tudo"])
    a = ap.parse_args()
    proj = projeto(a.projeto)
    if a.cmd == "buscar":
        buscar(proj, a.termo, a.tipo, [f.strip() for f in a.fontes.split(",") if f.strip()], a.n, a.tomada)
    elif a.cmd == "baixar":
        rel, _ = baixar(proj, a.candidatos.replace(".json", "").replace(".png", ""), a.escolha, a.tomada, a.inicio, a.dur,
                        a.aceitar_licenca)
        if a.tomada:
            arq = proj / "04-montagem" / "decupagem.json"
            if arq.exists():
                dec = ler_json(arq)
                for t in dec["tomadas"]:
                    if t["id"] == a.tomada:
                        t["fonte"], t["tipo"] = rel, ("imagem" if Path(rel).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff") else "video")
                salvar_json(arq, dec)
                print(f"tomada {a.tomada} agora usa {rel}")
    else:
        lote(proj, a.auto, a.n, [f.strip() for f in a.fontes.split(",") if f.strip()], a.tipo)


if __name__ == "__main__":
    main()

"""Coleta real de vídeos outliers dos canais de referência via yt-dlp (custo zero de tokens)."""
from __future__ import annotations

import json
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any

import pipeline_hibrido
from storage import BASE_DIR, CANAIS_DIR, DADOS_DIR, now_iso, safe_slug, write_json

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def normalizar_url_canal(url: str) -> str:
    """Garante que links de canal apontem para a aba /videos quando aplicável."""
    u = (url or "").strip().rstrip("/")
    if not u:
        return ""
    if "youtube.com/" in u and "/watch" not in u and "/playlist" not in u and not u.endswith(("/videos", "/shorts", "/streams")):
        return u + "/videos"
    return u


def calcular_outliers(videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Calcula score outlier (views / mediana do canal) e ordena os destaques."""
    por_canal: dict[str, list[int]] = {}
    for v in videos:
        ch = v.get("canal") or "desconhecido"
        views = int(v.get("views") or 0)
        por_canal.setdefault(ch, []).append(views)

    medianas = {ch: max(1, int(statistics.median(vs))) for ch, vs in por_canal.items() if vs}
    enriquecidos = []
    for v in videos:
        ch = v.get("canal") or "desconhecido"
        views = int(v.get("views") or 0)
        med = medianas.get(ch, 1)
        score = round(views / med, 2) if views > 0 else 0.0
        enriquecidos.append({**v, "mediana_canal": med, "outlier_score": score})

    enriquecidos.sort(key=lambda x: (x["outlier_score"], x["views"]), reverse=True)
    return enriquecidos


def coletar_outliers_canais(urls: list[str], casa_slug: str, limite_por_canal: int = 12) -> dict[str, Any]:
    """Extrai metadados recentes via yt-dlp --flat-playlist e salva JSON + Markdown."""
    slug = safe_slug(casa_slug or "geral")
    limpas = [normalizar_url_canal(u) for u in urls if (u or "").strip()]
    if not limpas:
        return {"ok": False, "erro": "Cadastre ao menos 1 link de canal de referência no Pauteiro."}

    todos: list[dict[str, Any]] = []
    erros: list[str] = []
    canais_lidos = 0

    ytdlp = pipeline_hibrido.resolve_cli_prefix("yt-dlp")
    if not ytdlp:
        return {"ok": False, "erro": "yt-dlp não encontrado no PATH."}

    for url in limpas[:10]:
        cmd = ytdlp + [
            "--flat-playlist",
            "--dump-json",
            "--no-warnings",
            "--playlist-end",
            str(max(3, min(30, int(limite_por_canal)))),
            url,
        ]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=CREATE_NO_WINDOW,
                timeout=25,
            )
            achou = 0
            for line in (proc.stdout or "").splitlines():
                s = line.strip()
                if not s.startswith("{"):
                    continue
                try:
                    ev = json.loads(s)
                except json.JSONDecodeError:
                    continue
                title = ev.get("title") or ""
                if not title:
                    continue
                vid = ev.get("id") or ""
                link = ev.get("webpage_url") or ev.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else "")
                if link and not link.startswith("http") and vid:
                    link = f"https://www.youtube.com/watch?v={vid}"
                todos.append(
                    {
                        "titulo": title,
                        "url": link,
                        "views": int(ev.get("view_count") or 0),
                        "duracao_s": int(ev.get("duration") or 0),
                        "canal": ev.get("channel") or ev.get("uploader") or url.split("/")[-2],
                    }
                )
                achou += 1
            if achou > 0:
                canais_lidos += 1
            elif proc.returncode != 0:
                erros.append(f"{url}: {(proc.stderr or 'sem retorno').strip()[:140]}")
        except FileNotFoundError:
            return {"ok": False, "erro": "yt-dlp não encontrado no PATH."}
        except subprocess.TimeoutExpired:
            erros.append(f"{url}: tempo esgotado (25s).")
        except Exception as exc:
            erros.append(f"{url}: {exc}")

    ordenados = calcular_outliers(todos)
    top = ordenados[:15]

    analise_dir = DADOS_DIR / "analise" / slug
    analise_dir.mkdir(parents=True, exist_ok=True)
    json_path = analise_dir / "outliers_referencias.json"
    payload = {
        "atualizado": now_iso(),
        "casa": slug,
        "canais_lidos": canais_lidos,
        "total_videos": len(ordenados),
        "erros": erros,
        "top_outliers": top,
    }
    write_json(json_path, payload)

    md_dir = CANAIS_DIR / slug / "01-Roteiro"
    md_dir.mkdir(parents=True, exist_ok=True)
    md_path = md_dir / "outliers_referencias.md"
    linhas = [
        f"# Outliers Coletados via yt-dlp ({slug})",
        f"- Atualizado: {payload['atualizado']}",
        f"- Canais lidos: {canais_lidos}/{len(limpas)} · Vídeos analisados: {len(ordenados)}",
        "",
        "| Score | Views | Canal | Título | Link |",
        "|---:|---:|---|---|---|",
    ]
    for item in top:
        linhas.append(
            f"| {item['outlier_score']}x | {item['views']:,} | {item['canal']} | {item['titulo'].replace('|', '/')} | {item['url']} |"
        )
    md_path.write_text("\n".join(linhas) + "\n", encoding="utf-8")

    return {
        "ok": True,
        "canais_lidos": canais_lidos,
        "total_videos": len(ordenados),
        "erros": erros,
        "top_outliers": top,
        "arquivo_md": str(md_path.relative_to(BASE_DIR)).replace("\\", "/"),
    }

"""Cria o rascunho da decupagem (lista de tomadas) a partir da narração, no ritmo do estilo escolhido.

uso:
  python ferramentas/decupar.py --projeto P [--alvo 3.5] [--forcar]

Lê: 02-audio/tempos.json (+ palavras.json se existir), 01-roteiro/roteiro_visual.json e o perfil de estilo
    (00-referencias/analise/perfil_estilo.json, ou conhecimento/estilos/<estilo do projeto>.json).
Escreve: 04-montagem/decupagem.json — cada tomada já com início/fim casados com a fala, a pista visual do roteiro,
         transição e movimento sugeridos. A IA completa 'busca' (palavras-chave em inglês), 'tipo' e 'fonte'.
"""
import argparse
import random
import re
import unicodedata

from comum import KIT, ler_json, projeto, salvar_json

MAPA_TRANS = {"dissolver": "dissolver", "mergulho_preto": "preto", "flash_branco": "branco", "chicote_esq": "chicote_esq",
              "chicote_dir": "chicote_dir", "zoom_transicao": "zoom", "efeito": "dissolver", "corte": "corte"}
MOV_IMAGEM = ["push_in", "pan_dir", "pull_out", "pan_esq", "push_in", "tilt_cima"]


def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


def carregar_perfil(proj, pj):
    for p in (proj / "00-referencias" / "analise" / "perfil_estilo.json",
              KIT / "conhecimento" / "estilos" / f"{pj.get('estilo', '')}.json",
              KIT / "conhecimento" / "estilos" / "documentario_epico.json"):
        if p.exists():
            return ler_json(p), p
    return {"sugestao_montagem": {"tomada_alvo_s": 3.5, "tomada_min_s": 2.0, "tomada_max_s": 6.0,
                                  "transicao_principal": "dissolver", "proporcao_cortes_secos": 0.85,
                                  "movimentos_preferidos": ["push_in", "pan_dir"], "grade": "cinematico",
                                  "letterbox": None, "grao": 6, "vinheta": 0.35}}, None


def linha_de_palavras(proj, tempos):
    """palavras do ROTEIRO com os tempos do Whisper (se houver palavras.json) ou proporcionais ao texto."""
    roteiro = []
    for tr in tempos["trechos"]:
        ws = tr["texto"].split()
        total = sum(len(w) + 1 for w in ws) or 1
        t = tr["ini"]
        for w in ws:
            d = (tr["fim"] - tr["ini"]) * (len(w) + 1) / total
            roteiro.append([w, t, t + d])
            t += d
    arq = proj / "02-audio" / "palavras.json"
    if not arq.exists() or not roteiro:
        return [tuple(x) for x in roteiro]
    ouvidas = ler_json(arq)
    import difflib
    a = ["".join(norm(w[0])) for w in roteiro]
    b = ["".join(norm(p["w"])) for p in ouvidas]
    casou = [False] * len(roteiro)
    for bloco in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_matching_blocks():
        for k in range(bloco.size):
            roteiro[bloco.a + k][1] = ouvidas[bloco.b + k]["ini"]
            roteiro[bloco.a + k][2] = ouvidas[bloco.b + k]["fim"]
            casou[bloco.a + k] = True
    # palavras sem par (números, nomes): interpola entre as vizinhas que casaram
    i = 0
    while i < len(roteiro):
        if casou[i]:
            i += 1
            continue
        j = i
        while j < len(roteiro) and not casou[j]:
            j += 1
        t0 = roteiro[i - 1][2] if i > 0 else roteiro[i][1]
        t1 = roteiro[j][1] if j < len(roteiro) else roteiro[j - 1][2]
        passo = (t1 - t0) / max(1, j - i)
        for k in range(i, j):
            roteiro[k][1], roteiro[k][2] = t0 + passo * (k - i), t0 + passo * (k - i + 1)
        i = j
    return [tuple(x) for x in roteiro]


def parse_motion(txt):
    p = [x.strip() for x in re.split(r"\|", txt)]
    preset = p[0].split(":")[0].strip().lower()
    return {"motion": preset, "texto": p[1] if len(p) > 1 else "", "sub": p[2] if len(p) > 2 else "", "em": 0.3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--alvo", type=float, default=0, help="duração alvo da tomada em s (padrão: do perfil)")
    ap.add_argument("--forcar", action="store_true", help="sobrescreve uma decupagem existente")
    a = ap.parse_args()
    proj = projeto(a.projeto)
    destino = proj / "04-montagem" / "decupagem.json"
    if destino.exists() and not a.forcar:
        raise SystemExit(f"Já existe {destino}. Use --forcar para recriar (as escolhas de mídia feitas nele se perdem).")
    pj = ler_json(proj / "projeto.json")
    tempos = ler_json(proj / "02-audio" / "tempos.json")
    perfil, origem = carregar_perfil(proj, pj)
    sm = perfil["sugestao_montagem"]
    alvo = a.alvo or sm["tomada_alvo_s"]
    tmin = min(sm.get("tomada_min_s", alvo * 0.6), alvo * 0.8)
    tmax = max(sm.get("tomada_max_s", alvo * 1.8), alvo * 1.3)
    rnd = random.Random(7)
    palavras = linha_de_palavras(proj, tempos)
    dur_audio = tempos["duracao"]
    if not palavras:
        raise SystemExit("Sem palavras com tempo: gere a narração (gerar_audio.py) ou rode transcrever.py.")

    # inícios de parágrafo e de capítulo (para preferir cortar ali)
    inicios_par = {round(tr["ini"], 2) for tr in tempos["trechos"]}
    caps = sorted(tempos.get("capitulos", []), key=lambda c: c["t"])

    # --- corta a fala em tomadas
    tomadas, ini, atual_alvo, fala = [], 0.0, alvo, []
    for i, (w, wi, wf) in enumerate(palavras):
        prox_ini = palavras[i + 1][1] if i + 1 < len(palavras) else dur_audio
        novo_par = any(wf - 0.1 <= p <= prox_ini + 0.4 for p in inicios_par)
        novo_cap = any(wf - 0.1 <= c["t"] <= prox_ini + 0.4 for c in caps)
        fala.append(w)
        dur = wf - ini
        pontuacao = bool(re.search(r"[.!?;:,]$", w))
        cortar = (dur >= tmax or (dur >= atual_alvo and (pontuacao or dur >= atual_alvo * 1.25))
                  or (dur >= max(1.2, tmin * 0.6) and (novo_par or novo_cap)) or (dur >= tmin and pontuacao and re.search(r"[.!?]$", w)
                                                                   and dur >= atual_alvo * 0.75))
        if cortar and i + 1 < len(palavras):
            corte = (wf + prox_ini) / 2 if prox_ini - wf < 0.8 else wf + 0.25
            tomadas.append({"inicio": round(ini, 3), "fim": round(corte, 3), "fala": " ".join(fala),
                            "novo_paragrafo_depois": novo_par, "capitulo_depois": novo_cap})
            ini, fala = corte, []
            atual_alvo = alvo * rnd.uniform(0.8, 1.2)
    cauda = 1.5
    tomadas.append({"inicio": round(ini, 3), "fim": round(dur_audio + cauda, 3), "fala": " ".join(fala),
                    "novo_paragrafo_depois": False, "capitulo_depois": False})

    # --- pistas visuais do roteiro por parágrafo
    visual = ler_json(proj / "01-roteiro" / "roteiro_visual.json", {"paragrafos": []})["paragrafos"]
    inicio_par_t = []
    for vp in visual:
        alvo_ws = norm(vp["texto_inicio"])[:4]
        achado = None
        for tr in tempos["trechos"]:
            if norm(tr["texto"])[:4] == alvo_ws:
                achado = tr["ini"]
                break
        inicio_par_t.append((achado, vp))

    principal = MAPA_TRANS.get(sm.get("transicao_principal", "dissolver"), "dissolver")
    secos = sm.get("proporcao_cortes_secos", 0.85)
    dur_trans = float(perfil.get("transicao_gradual_dur_s", 0.6) or 0.6)
    k_mov = 0
    saida = []
    for n, tm in enumerate(tomadas, 1):
        anterior = tomadas[n - 2] if n > 1 else None
        if n == 1:
            trans = "abre_preto"
        elif anterior["capitulo_depois"]:
            trans = "preto"
        elif anterior["novo_paragrafo_depois"] and secos < 0.97:
            trans = principal
        else:
            trans = "corte"
        cap = ""
        for c in caps:
            if tm["inicio"] - 0.5 <= c["t"] <= tm["fim"]:
                cap = c["titulo"]
        vis, mot, som, fon = [], [], [], []
        for t0, vp in inicio_par_t:
            if t0 is not None and tm["inicio"] - 0.3 <= t0 < tm["fim"] - 0.3:
                vis += vp.get("visual", [])
                mot += [parse_motion(x) for x in vp.get("motion", [])]
                som += vp.get("som", [])
                fon += vp.get("fonte", [])
        if cap and not re.match(r"^(abertura|introdu|intro|gancho|conclus|encerramento|final|outro|opening|hook|ending)", cap, re.I):
            partes = re.split(r"\s+[—–-]\s+", cap, maxsplit=1)
            texto, sub = (partes[1], partes[0]) if len(partes) == 2 else (cap, "")
            mot.insert(0, {"motion": "capitulo", "texto": texto, "sub": sub, "em": 0.2})
        saida.append({
            "id": n, "inicio": tm["inicio"], "fim": tm["fim"], "fala": tm["fala"], "capitulo": cap,
            "visual_sugerido": "; ".join(vis), "busca": "", "tipo": "", "fonte": "", "de": 0.0,
            "movimento": MOV_IMAGEM[k_mov % len(MOV_IMAGEM)], "velocidade": 1.0,
            "transicao": trans, "dur_transicao": round(min(dur_trans, (tm["fim"] - tm["inicio"]) * 0.4), 2) if trans != "corte" else 0.0,
            "sobreposicoes": mot, "efeitos": [{"som": s, "em": 0.0} for s in som], "fonte_cientifica": fon, "obs": "",
        })
        k_mov += 1
    # um motion por vez: o excedente vai para a próxima tomada livre (nunca dois textos na tela juntos)
    for i, t in enumerate(saida):
        while len(t["sobreposicoes"]) > 1:
            extra = t["sobreposicoes"].pop()
            livre = next((u for u in saida[i + 1:i + 4] if not u["sobreposicoes"]), None)
            if livre is None:
                t["obs"] = (t["obs"] + f" | motion '{extra['motion']}' sem tomada livre: encaixe manualmente").strip(" |")
                break
            extra["em"] = 0.3
            livre["sobreposicoes"].append(extra)
    # visual das tomadas sem pista herda a do parágrafo (para a IA não ficar sem norte)
    ultimo = ""
    for t in saida:
        if t["visual_sugerido"]:
            ultimo = t["visual_sugerido"]
        elif ultimo:
            t["visual_sugerido"] = "(continua) " + ultimo

    W, H = pj["formato"]["largura"], pj["formato"]["altura"]
    salvar_json(destino, {
        "titulo": pj["titulo"], "estilo": perfil.get("nome", pj.get("estilo")),
        "formato": {"largura": W, "altura": H, "fps": pj["formato"]["fps"]},
        "acabamento": {"grade": sm.get("grade", "cinematico"), "lut": "", "grao": sm.get("grao", 6),
                       "vinheta": sm.get("vinheta", 0.35), "letterbox": sm.get("letterbox"),
                       "abrir_do_preto": 0.8, "fechar_no_preto": 1.5, "legenda_queimada": False},
        "audio": {"narracao": "02-audio/narracao.wav", "musica": "", "musica_db": -20, "ducking": True,
                  "efeitos_nas_transicoes": True, "efeitos_db": -14, "alvo_lufs": -14},
        "tomadas": saida,
    })
    durs = [t["fim"] - t["inicio"] for t in saida]
    print(f"{len(saida)} tomadas (média {sum(durs) / len(durs):.1f} s, alvo {alvo:.1f} s) -> {destino}")
    print("Perfil usado:", origem or "padrão interno")
    print("Agora a IA preenche em cada tomada: 'busca' (inglês), 'tipo' e 'fonte' (buscar_midia.py / baixar_trecho.py / motions.py).")


if __name__ == "__main__":
    main()

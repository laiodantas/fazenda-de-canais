"""Cria a pasta de um vídeo novo com a estrutura padrão.

uso:
  python ferramentas/novo_projeto.py "Título do vídeo" --idioma pt-BR [--minutos 10] [--formato 16:9]
                                      [--nicho "história antiga com base científica"] [--estilo documentario_epico]

Estrutura criada (dentro de pasta_projetos/<slug-do-titulo>):
  00-referencias/   vídeos/motions de referência e o resultado da análise
  01-roteiro/       roteiro.md (mestre) -> roteiro_tts.txt (só a narração) + fontes
  02-audio/         narração, legendas, trilha e efeitos
  03-midia/         video/, imagem/, motion/, candidatos/ e creditos.csv
  04-montagem/      decupagem.json e arquivos temporários de render
  05-entrega/       MP4 final, SRT, créditos, título/descrição
"""
import argparse
import datetime
import shutil
from pathlib import Path

from comum import KIT, config, pasta_projetos, salvar_json, slug

PASTAS = ["00-referencias", "01-roteiro", "02-audio/efeitos", "02-audio/trilha", "03-midia/video",
          "03-midia/imagem", "03-midia/motion", "03-midia/candidatos", "04-montagem", "05-entrega"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("titulo")
    ap.add_argument("--idioma", default=config()["idioma_padrao"])
    ap.add_argument("--minutos", type=float, default=10)
    ap.add_argument("--formato", default="16:9", choices=["16:9", "9:16", "1:1"])
    ap.add_argument("--nicho", default="")
    ap.add_argument("--estilo", default="documentario_epico",
                    help="nome de um perfil em conhecimento/estilos/ (ou o que a análise criar)")
    ap.add_argument("--pasta", default="", help="pasta onde criar (padrão: pasta_projetos do config)")
    a = ap.parse_args()

    base = Path(a.pasta) if a.pasta else pasta_projetos()
    proj = base / slug(a.titulo)
    if proj.exists() and any(proj.iterdir()):
        raise SystemExit(f"Já existe um projeto em {proj}. Use outro título ou apague a pasta antiga.")
    for p in PASTAS:
        (proj / p).mkdir(parents=True, exist_ok=True)

    w, h = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}[a.formato]
    salvar_json(proj / "projeto.json", {
        "titulo": a.titulo,
        "slug": slug(a.titulo),
        "idioma": a.idioma,
        "minutos_alvo": a.minutos,
        "formato": {"largura": w, "altura": h, "fps": config()["fps"]},
        "nicho": a.nicho,
        "estilo": a.estilo,
        "voz": {"provedor": config()["provedor_voz"], "locutores": {"NARRADOR": ""}, "velocidade": "+0%"},
        "identidade": {
            "cor_destaque": "#C9A45C", "cor_texto": "#F3EEE4", "cor_fundo": "#0B0B0D",
            "fonte_titulo": "serif", "fonte_texto": "sans",
            "obs": "a IA ajusta depois da análise das referências; nunca copie a identidade de um canal existente"
        },
        "criado_em": datetime.date.today().isoformat(),
        "etapas": {"referencias": "pendente", "roteiro": "pendente", "audio": "pendente", "decupagem": "pendente",
                   "midia": "pendente", "previa": "pendente", "final": "pendente"},
    })
    modelo = KIT / "modelos" / "roteiro_modelo.md"
    if modelo.exists():
        shutil.copy(modelo, proj / "01-roteiro" / "roteiro.md")
    print("Projeto criado:", proj)
    print("Próximo passo: análise das referências (se houver) ->  python ferramentas/analisar_motions.py <pasta> --projeto", proj)


if __name__ == "__main__":
    main()

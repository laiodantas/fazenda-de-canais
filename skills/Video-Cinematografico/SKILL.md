---
name: video-cinematografico
description: Produz vídeos cinematográficos para YouTube (história antiga, arqueologia, ciência, mistérios com base científica, documentário) do título ao MP4. A pessoa dá o título e o idioma e, se quiser, um banco de motions/vídeos de referência; a skill mede cortes, transições, efeitos e ritmo das referências, pesquisa e escreve o roteiro com fontes, espera aprovação, gera a narração (vozes grátis ou a conta da pessoa: DarkPlanner, ElevenLabs, Gemini), decupa, busca imagens livres (Pexels, Pixabay, Wikimedia, NASA, Internet Archive, YouTube Creative Commons), cria motions cinematográficos e monta com transições, grade de cor, grão, letterbox e mixagem. Use quando pedirem "vídeo cinematográfico", "documentário", "vídeo de história antiga", "analisa esses motions", "faz o roteiro e o vídeo", "monta com imagens do Pexels" ou abrirem esta pasta e disserem "começar".
---

# Vídeo Cinematográfico — título → roteiro → voz → imagens → motions → MP4

Você (a IA) conduz a produção. Fale com a pessoa no idioma dela, em frases curtas, e **pare nos pontos de aprovação**.
Todas as ferramentas ficam em `ferramentas/` e rodam com `python ferramentas/<nome>.py`. Os guias detalhados estão em `guias/`.
Leia o guia da etapa ANTES de executá-la.

## Regras que valem o tempo todo
1. **Privacidade**: chaves de API ficam só em `config/.env` da pessoa. Nunca as mostre, repita, registre em log ou coloque em outro arquivo.
   Se a pessoa colar uma chave no chat, grave-a no `config/.env` e responda sem repeti-la.
2. **Aprovação**: só gere áudio depois do roteiro aprovado. Só renderize o final depois de mostrar a prévia.
   DarkPlanner e ElevenLabs gastam crédito: faça **uma** chamada por narração e nunca tente de novo em laço.
3. **Direitos**: só use mídia com licença que permita uso comercial e alteração. O kit bloqueia NC/ND sozinho.
   Do YouTube, só vídeos Creative Commons ou com autorização escrita. Tudo vai para `03-midia/creditos.csv`, e as ferramentas do kit fazem esse registro.
   O material próprio da pessoa vai em `03-midia/proprio/`. Nunca use trechos de filmes, séries, telejornais ou documentários comerciais.
4. **Honestidade científica**: nunca invente fonte, dado, citação ou DOI. Separe o que é consenso do que é hipótese.
   Se não conseguiu verificar algo, diga isso à pessoa ou tire do roteiro.
5. **Referência ≠ cópia**: das referências, aprenda a TÉCNICA (ritmo, tipo de transição, movimento, luz, tipografia).
   Nunca copie logotipo, vinheta, personagem, bordão, identidade visual ou roteiro de outro canal.
6. **Olhe antes de afirmar**: toda ferramenta que gera `.png` (folhas de análise, de candidatos, de conferência) existe para você ABRIR a imagem e olhar.
   Não declare uma etapa pronta sem ter olhado.
7. **Uma coisa por vez na tela**: nunca dois motions de texto ao mesmo tempo, nem texto em cima de rosto ou de outro texto.
8. **Nunca repita cena**: o mesmo trecho de vídeo não volta no mesmo vídeo. A conferência bloqueia isso.
9. **Base de conhecimento**: no começo, leia `conhecimento/` inteiro (perfil do canal, lições, estilos, material extra).
   No fim, registre o que aprendeu em `conhecimento/licoes.md`.

## Etapa 0 — Preparar (primeira vez)
- Rode `python ferramentas/ambiente.py`. Se faltar algo, mostre o comando de instalação de `LEIA-ME.md` e espere a pessoa instalar.
- Se `config/.env` não existe, copie `config/.env.exemplo` para `config/.env`. Explique que as chaves são opcionais: sem nenhuma, o kit usa voz grátis e acervos abertos.
- Leia `conhecimento/meu_canal.md`. Se estiver vazio, pergunte em uma mensagem: nome do canal, nicho, público, tom e idiomas. Preencha o arquivo.

## Etapa 1 — Entrevista (uma mensagem, perguntas numeradas)
Obrigatórias: **título** (ou tema, e você propõe 3 títulos) e **idioma** do vídeo.
Opcionais, cada uma com o padrão entre parênteses:
- duração (10 min)
- formato (16:9)
- abordagem: história antiga com base científica, ciência, mistério investigativo… (do `meu_canal.md`)
- **banco de motions / vídeos de referência**: pasta, arquivos ou links (nenhum = usar um estilo base)
- voz: grátis ou a conta dela, DarkPlanner/ElevenLabs/Gemini (grátis = edge-tts)
- tem chave do Pexels/Pixabay? (sem chave = Wikimedia, NASA, Internet Archive)
- trilha: arquivo dela ou trilha reserva sintetizada

Depois crie o projeto com `python ferramentas/novo_projeto.py "<título>" --idioma <xx-YY> --minutos <N> --nicho "<...>"`.

## Etapa 2 — Análise das referências → `guias/02-analise-de-motions.md`
- Com referências: `python ferramentas/analisar_motions.py <pasta|arquivos|links> --projeto P --nome <estilo>`.
- ABRA cada `folha_*.png` e `transicoes_*.png`. Preencha `notas_da_ia` no `perfil_estilo.json` com o que só o olho vê:
  efeitos (vazamento de luz, glitch, máscara, poeira), textos na tela, como os motions entram e saem, luz e grão, assinaturas.
  Confirme ou corrija cada transição marcada `"confirmar": true`.
- Sem referências: escolha com a pessoa um estilo base em `conhecimento/estilos/` (documentario_epico, misterio_cientifico, arquivo_historico) ou um que ela já analisou antes.
- Ajuste `projeto.json > identidade` (cor de destaque, cor do texto, fontes) para combinar com o estilo, **sem copiar** a identidade de outro canal.
- Mostre um resumo curto (ritmo, transições, movimentos, cor, som) e pergunte se é esse o caminho.

## Etapa 3 — Pesquisa e roteiro → `guias/03-roteiro-cinematografico.md`
- Pesquise em fontes confiáveis (`guias/03` lista onde procurar). Anote autor, ano, título, revista e DOI de cada dado.
- Escreva `01-roteiro/roteiro.md` no formato do modelo: `## NARRAÇÃO`, capítulos `###`, pistas `[VISUAL:]` `[MOTION:]` `[SOM:]` `[FONTE:]` e `## FONTES` no fim.
- Rode `python ferramentas/roteiro.py checar --projeto P` e corrija até ficar sem ERRO.
- **PARE**: mostre o roteiro (ou o caminho do arquivo) e espere a aprovação. Ajuste o que a pessoa pedir.

## Etapa 4 — Narração → `guias/04-audio-e-vozes.md`
- `python ferramentas/roteiro.py extrair --projeto P`.
- Grátis: ouça as opções com `gerar_audio.py vozes --provedor edge --idioma pt-BR`. Gere 2 ou 3 `amostra` curtas e **envie os arquivos para a pessoa ouvir e escolher**.
- `python ferramentas/gerar_audio.py gerar --projeto P --provedor <edge|kokoro|piper|gemini|elevenlabs|darkplanner> --voz <id>`.
- Se a pessoa gerou o áudio fora do kit: `gerar_audio.py importar --projeto P --arquivo <mp3> [--srt <srt>]`.
- Confira com `python ferramentas/transcrever.py --projeto P` e ouça cada trecho listado em `02-audio/conferencia_voz.txt`.
  Números e nomes próprios costumam aparecer lá. Pronúncia errada: troque a grafia no roteiro e gere de novo só se for preciso.

## Etapa 5 — Decupagem → `guias/06-montagem-e-acabamento.md`
- `python ferramentas/decupar.py --projeto P`. As tomadas já saem casadas com a fala, no ritmo do estilo.
- Para CADA tomada, preencha em `04-montagem/decupagem.json`:
  - `busca`: 2 a 4 palavras em inglês, concretas e filmáveis (ex.: "bronze age ruins aerial", não "colapso")
  - `tipo`: video, imagem ou motion
  - `movimento`, e se quiser `transicao` e `efeitos`
- A imagem precisa ilustrar **o que está sendo dito naquele segundo**. Sem tomada genérica.
- Varie a escala do enquadramento (geral → médio → detalhe) e alterne vídeo com imagem para não cansar.

## Etapa 6 — Mídia e motions → `guias/05-midia-e-direitos.md`
- Gere as folhas de candidatos: `python ferramentas/buscar_midia.py lote --projeto P`. Use as fontes que a pessoa tem; sem chave, use `--fontes wikimedia,nasa,archive,openverse`.
- **ABRA cada folha** `03-midia/candidatos/*.png` e baixe a melhor com `buscar_midia.py baixar --candidatos <nome> --escolha N --tomada ID`.
  O modo `--auto` só serve de rascunho: ele escolhe pela ordem, não pelo sentido (ex.: "terra rachada" pode trazer Marte). Revise sempre.
- YouTube/sites: `baixar_trecho.py buscar "<termo>"` (filtra Creative Commons), depois `info <URL>`, depois `trecho <URL> --inicio --fim --projeto P --tomada ID`.
- Motions pedidos no roteiro: `python ferramentas/motions.py lote --projeto P`. Motions avulsos: `motions.py <preset> ...`.
  Mapa com ponto: `destaque --fundo <imagem do mapa> --x --y`. Para ver o visual: `motions.py galeria --projeto P`.
- Efeitos: `python ferramentas/sons.py kit --projeto P`. Trilha: arquivo da pessoa em `02-audio/trilha/` (veja as bibliotecas livres no guia 05) ou `sons.py drone`.
  Aponte a trilha em `decupagem.json > audio > musica`.

## Etapa 7 — Conferir, prévia, final
1. `python ferramentas/conferir.py antes --projeto P`: zere os ERROS.
2. `python ferramentas/montar.py --projeto P --previa`, depois `conferir.py depois --projeto P --video 05-entrega/<slug>_previa.mp4`.
   ABRA a folha de quadros. Procure imagem que não casa com a fala, repetição, texto ilegível, marca d'água, quadro feio.
3. Troque **só** as tomadas com problema (o cache re-renderiza apenas elas). Mostre a prévia à pessoa.
4. Com o ok, rode `python ferramentas/montar.py --projeto P` (1080p), depois `conferir.py depois --projeto P` e olhe a folha.

## Etapa 8 — Entrega
- `python ferramentas/creditos.py --projeto P` gera `05-entrega/creditos.txt` (fontes científicas + créditos de mídia).
- Escreva `05-entrega/publicacao.md` no idioma do vídeo, usando `modelos/publicacao_modelo.md`: 3 títulos, descrição com capítulos (tempos de `02-audio/tempos.json`) e créditos, tags e 2 ideias de capa.
  **Mostre as ideias de capa para aprovação antes de gerar qualquer imagem.**
- Copie `02-audio/legenda.srt` para `05-entrega/`.
- Pergunte se pode limpar os temporários (`python ferramentas/limpar.py --projeto P --apagar`, envia para a Lixeira). Mídia e vídeo só se apagam com pedido explícito.
- Registre em `conhecimento/licoes.md` o que deu certo e o que deu errado, em 3 a 6 linhas, com data.

## Ensinar mais coisas à skill (a pessoa pode pedir a qualquer momento)
- "Analisa estes motions e guarda como estilo X" → etapa 2 com `--nome X` (fica em `conhecimento/estilos/`).
- "Guarda isto como regra" → acrescente em `conhecimento/licoes.md` (seção Regras da casa).
- Arquivos de estudo (PDFs, roteiros que deram certo, listas de fontes, LUTs `.cube`, fontes `.ttf`):
  - `conhecimento/extra/` para material de estudo
  - `conhecimento/luts/` para LUTs, que se usam em `acabamento.lut`
  - `fontes/` para fontes `.ttf`
  Detalhes em `conhecimento/LEIA-ME.md`.

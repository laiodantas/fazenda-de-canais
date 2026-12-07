# Guia 02 — Análise de motions e vídeos de referência

## O que a pessoa pode trazer
- Uma **pasta** com motions (vinhetas, transições, aberturas, trechos de vídeos que ela admira)
- **Arquivos** soltos (.mp4, .mov, .webm…)
- **Links** (YouTube, Vimeo…). O kit baixa em 720p **só para estudo**. Esse material nunca entra no vídeo.

Exemplo de comando:
```
python ferramentas/analisar_motions.py "C:/minhas referencias" https://youtu.be/xxxx --projeto P --nome epico_escuro --max-min 6
```
`--max-min` analisa só os primeiros N minutos de cada vídeo. Para identificar o estilo, 3 a 6 minutos bastam.

## O que a ferramenta MEDE (números confiáveis)
| Medida | Como usar |
|---|---|
| tomada típica (mediana, p10, p90) | vira `tomada_alvo_s` da decupagem |
| trocas por minuto | ritmo geral do vídeo |
| corte seco, dissolver, mergulho no preto, flash branco, chicote | proporção de cada transição |
| abre/fecha no preto | aberturas e finais |
| movimento por tomada (push-in, pull-out, pan, tilt, parado, movimento interno) | movimentos preferidos |
| paleta (k-means), brilho, contraste, saturação, temperatura | sugere a `grade` de cor |
| letterbox | detecta tarjas pretas (2.39, 2.0…) |
| loudness e "cortes no tempo do som" | se os cortes caem nas batidas ou efeitos |

## O que só o OLHO pega (a IA preenche em `notas_da_ia`)
Abra `folha_<video>.png` (1 quadro por tomada) e `transicoes_<video>.png` (5 quadros de cada transição).
Transições marcadas `"confirmar": true` (tipo `zoom_transicao` ou `efeito`) podem ser uma transição de verdade ou só câmera rápida na mesma cena. Decida olhando a tira.

Responda em `perfil_estilo.json > notas_da_ia`:
- **transicoes**: que efeitos aparecem? (vazamento de luz, desfoque, máscara por objeto, zoom com borrão, glitch, tinta, papel)
- **efeitos**: poeira, partículas, grão forte, aberração cromática, vinheta, flares
- **tipografia_e_textos**: serifada ou sem serifa? caixa alta? como o texto entra (fade, máquina de escrever, letra por letra, deslizando)? onde fica?
- **motions**: mapas? linhas do tempo? documentos em 3D? contadores? como entram e saem?
- **som**: impacto nas viradas? silêncio antes de revelação? whoosh nas transições?
- **assinaturas**: o que torna o estilo reconhecível (ex.: "toda virada de capítulo = preto + impacto + título serifado")
- **o_que_NAO_copiar**: logotipo, vinheta, personagem, bordão, paleta exclusiva da marca

## Do perfil para a produção
- `decupar.py` lê `sugestao_montagem`: duração alvo, transição principal, movimentos, grade, letterbox, grão e vinheta.
- Você pode editar `sugestao_montagem` à mão se a pessoa quiser algo diferente.
- `motions.py` usa `projeto.json > identidade`. Ajuste cores e fontes inspiradas no estilo, mas próprias.
- O perfil também fica salvo em `conhecimento/estilos/<nome>.json` e serve para os próximos vídeos com `--estilo <nome>`.

## Mapa: efeito visto na referência → como fazer no kit
| Visto na referência | No kit |
|---|---|
| dissolve lento entre blocos | `transicao: dissolver`, `dur_transicao: 0.8–1.2` |
| preto entre capítulos + impacto | `transicao: preto` (o kit põe o impacto sozinho) |
| clarão branco | `transicao: branco` ou `luz` |
| chicote/whip pan | `transicao: chicote_esq` / `chicote_dir` (com whoosh) |
| zoom de transição | `transicao: zoom` |
| desfoque de transição | `transicao: desfoque` |
| Ken Burns em foto | `movimento: push_in`, `pull_out`, `pan_*`, `tilt_*` (`intensidade` 0.5–2) |
| câmera lenta | `velocidade: 0.5` (vídeo) |
| tarjas de cinema | `acabamento.letterbox: 2.39` |
| filme antigo / grão | `acabamento.grao: 8–14`, `grade: antigo` |
| look teal & orange | `grade: cinematico` (ou um LUT `.cube` em `acabamento.lut`) |
| carimbo de data/lugar | motion `data` |
| citação de estudo na tela | motion `citacao` |
| mapa com ponto pulsando | motion `destaque --fundo mapa.jpg --x --y` |
| linha do tempo | motion `linha_tempo` |
| título de capítulo | motion `capitulo` (automático pelos `###` do roteiro) |

Se a referência usa algo que o kit não tem (ex.: partículas 3D, rotoscopia), diga isso com honestidade e proponha o equivalente mais próximo.
Se a IA da pessoa tiver ferramentas de motion avançadas (HyperFrames, Remotion, After Effects, Blender), elas podem gerar `.mov` com transparência, que entra igual em `sobreposicoes`.

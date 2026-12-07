# Base de conhecimento — como ensinar mais coisas ao kit

A IA lê esta pasta inteira no começo de cada vídeo. Quanto mais você alimenta, mais o kit fica com a sua cara.

| O que | Onde | Como |
|---|---|---|
| Perfil do canal (nicho, público, tom, idiomas) | `meu_canal.md` | preencha ou peça para a IA preencher na primeira conversa |
| Regras da casa e lições aprendidas | `licoes.md` | diga à IA "guarda isso como regra"; ela também registra lições ao fim de cada vídeo |
| Estilos de edição | `estilos/*.json` | "analisa estes motions e guarda como estilo X" (`analisar_motions.py --nome X`) |
| Material de estudo | `extra/` | PDFs, roteiros bons, listas de fontes, anotações |
| LUTs de cor | `luts/*.cube` | use em `acabamento.lut` |
| Efeitos sonoros próprios | `sons/*.wav` | use pelo nome nos `efeitos` da decupagem |
| Fontes tipográficas | `../fontes/*.ttf` | o kit escolhe pela família ou pelo caminho na identidade |

## Estilos que já vêm no kit
- `documentario_epico`: tomadas de ~3,6 s, dissolve nos blocos, preto entre capítulos, teal & orange, letterbox 2.39
- `misterio_cientifico`: ~2,4 s, cortes na batida, chicotes, grade fria, vinheta forte, sem letterbox
- `arquivo_historico`: ~5 s, Ken Burns lento, dissolves longos, grade antiga, grão forte

Um estilo é só um JSON: dá para copiar um, renomear e ajustar os números de `sugestao_montagem` à mão.

## Boas práticas
- Escreva lições curtas e acionáveis: "nunca usar foto de museu com reflexo de vidro", não "cuidado com as fotos".
- Se uma regra deixar de valer, apague a linha. Regra velha confunde a IA.
- Não coloque chaves de API nem dados pessoais aqui (se você distribuir o kit, esta pasta vai junto).

# Guia 06 — Decupagem, montagem e acabamento cinematográfico

## A decupagem (`04-montagem/decupagem.json`)
`decupar.py` corta a narração em tomadas no ritmo do estilo:
- O corte cai em fim de frase ou vírgula, sempre em fim de parágrafo, e sempre em capítulo (com transição `preto`).
- Cada tomada já vem com `fala`, `visual_sugerido` (das pistas `[VISUAL:]`), motions (`[MOTION:]` e cartões de capítulo) e efeitos (`[SOM:]`).
- Os tempos vêm do Whisper (`palavras.json`) quando existe, mas o texto é sempre o do roteiro.

Exemplo de tomada completa:
```json
{
  "id": 12, "inicio": 41.2, "fim": 45.0,
  "fala": "Sedimentos de lagos antigos mostram que a chuva diminuiu...",
  "busca": "lake sediment core laboratory",
  "tipo": "video",
  "fonte": "03-midia/video/pexels_123456.mp4",
  "de": 3.5,
  "velocidade": 1.0,
  "movimento": "push_leve",
  "intensidade": 1.0,
  "transicao": "corte",
  "dur_transicao": 0,
  "sobreposicoes": [{"motion": "citacao", "texto": "...", "sub": "Kaniewski et al., 2013 — PLOS ONE", "arquivo": "03-midia/motion/citacao_t12.mov", "em": 0.3}],
  "efeitos": [{"som": "tique", "em": 0.5, "db": -16}]
}
```

## Linguagem cinematográfica (o que faz parecer cinema e não slideshow)
1. **A câmera nunca está morta**: foto sempre com movimento (push/pan lento). Em vídeo já movimentado, use `nenhum` ou `push_leve`.
2. **Varie o tamanho do plano**: geral (lugar) → médio (ação) → detalhe (objeto, mão, textura). Três gerais seguidos cansam.
3. **Alterne o sentido**: depois de um `pan_dir`, use `pan_esq`, `push_in` ou `pull_out`. O kit já alterna; ajuste se ficar estranho.
4. **Transição tem significado**:
   - corte seco = continuidade (a maioria)
   - dissolver = passagem de tempo ou de ideia
   - preto = fim de capítulo
   - branco/luz = revelação ou memória
   - chicote = energia, mudança brusca
   Não use transição chamativa em toda troca: 80–90% de cortes secos é o normal.
5. **Câmera lenta** (`velocidade 0.5–0.7`) em imagens contemplativas (mar, fogo, poeira, multidão) dá peso.
6. **Respiro**: antes de uma revelação, uma tomada um pouco mais longa e silêncio na trilha (abaixe `musica_db` ou deixe uma `(pausa)` no roteiro).
7. **Texto na tela é pontual**: data, lugar, citação, número-chave. Um por vez, legível, longe de rostos.
8. **Fidelidade**: se a fala diz "pólen", a tomada mostra pólen, lama, microscópio ou lago, e não uma paisagem qualquer.

## Acabamento (`decupagem.json > acabamento`)
| Campo | Valores | Efeito |
|---|---|---|
| `grade` | neutro, cinematico (teal&orange), frio, quente, epico, antigo, dessaturado, pb, nenhum | correção de cor geral |
| `lut` | caminho de um `.cube` (ex.: `conhecimento/luts/meu.cube`) | look personalizado por cima da grade |
| `grao` | 0–15 (6 = sutil) | textura de película |
| `vinheta` | 0–1 (0.35 = sutil) | escurece as bordas |
| `letterbox` | 2.39, 2.0, 1.85 ou null | tarjas de cinema (só 16:9) |
| `abrir_do_preto` / `fechar_no_preto` | segundos | fade de entrada e saída |
| `legenda_queimada` | true/false | grava a legenda no vídeo (para Shorts/Reels; no YouTube prefira enviar o .srt) |

## Áudio (`decupagem.json > audio`)
| Campo | Padrão | Efeito |
|---|---|---|
| `narracao` | 02-audio/narracao.wav | |
| `musica` | "" | caminho da trilha |
| `musica_db` | −20 | volume base da trilha (−16 a −24) |
| `ducking` | true | trilha abaixa sob a voz |
| `efeitos_nas_transicoes` | true | whoosh e impacto automáticos |
| `efeitos_db` | −14 | volume dos efeitos |
| `alvo_lufs` | −14 | loudness final (padrão do YouTube) |

## Render
- `montar.py --projeto P --previa` gera meia resolução e é rápido. Tomada sem mídia vira um cartão cinza com o que falta (bom para ver o ritmo cedo).
- `montar.py --projeto P --previa --de 120 --ate 180` renderiza só um trecho.
- `montar.py --projeto P` gera o final em 1080p. Fica bloqueado se faltar mídia.
- Cache: cada tomada vira um clipe em `04-montagem/_render/`. Mudou uma tomada, só ela é refeita. `--paralelo N` controla quantas renderizam juntas.
- Tempo de render: o final em 1080p leva algumas vezes a duração do vídeo, dependendo do computador. Rode e avise a pessoa.

## Conferência (obrigatória)
- `conferir.py antes` verifica buracos ou sobreposição na linha do tempo, mídia faltando, **cena repetida**, crédito ou licença faltando, licença NC/ND, YouTube sem CC, motions não renderizados, decupagem mais curta que a narração.
- `conferir.py depois` verifica duração, telas pretas não planejadas, imagem congelada e loudness, e gera a **folha de quadros**. Abra a folha e olhe.
- Problema numa tomada: troque só ela (nova `fonte`, `de` ou `movimento`) e renderize de novo. Nunca refaça tudo por causa de uma tomada.

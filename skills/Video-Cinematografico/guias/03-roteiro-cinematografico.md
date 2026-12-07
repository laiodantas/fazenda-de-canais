# Guia 03 — Pesquisa e roteiro cinematográfico com base científica

## 1. Pesquisa (antes de escrever uma linha)
Onde procurar, por ordem de confiança:
- **Artigos revisados por pares**: Google Scholar, PubMed, Semantic Scholar, JSTOR (parte aberta), arXiv, PLOS ONE, Nature, Science, PNAS, Antiquity, Journal of Archaeological Science.
- **Instituições**: museus (British Museum, Met, Louvre), universidades, NASA/ESA, serviços geológicos, UNESCO.
- **Livros de especialistas** e reportagens de divulgação séria (que citam o estudo original).
- Wikipédia serve só como **mapa**: vá às referências dela e cite a fonte original.

Para cada dado importante anote **autor, ano, título, revista e DOI/link**, e se é **consenso, evidência forte, hipótese ou especulação**.
Se a IA não tiver acesso à internet, avise a pessoa e peça as fontes. **Nunca invente referência.**

## 2. Estrutura que segura o espectador (documentário cinematográfico)
| Bloco | % do tempo | Função |
|---|---|---|
| Gancho | 0–5% (≤ 60 palavras) | uma cena concreta + a pergunta central. Nada de "olá, pessoal". |
| Promessa | 5–8% | por que importa e o que a ciência descobriu, sem entregar a resposta |
| Contexto | 8–25% | onde, quando, quem; detalhes sensoriais; 1 fato surpreendente |
| Investigação | 25–75% | evidências em ordem crescente de força; cada capítulo abre uma pergunta nova |
| Virada | 75–85% | a evidência que muda a leitura |
| Resposta | 85–95% | o que sabemos x o que ainda é debate, com honestidade |
| Fecho | 95–100% | volta à imagem do gancho; chamada curta e natural |

Técnicas:
- **Loop aberto**: anuncie algo que só será resolvido mais à frente ("e é aí que entra um detalhe que ninguém esperava…").
- **Concreto antes do abstrato**: "um jarro de cerâmica rachado em Ugarit" antes de "colapso sistêmico".
- **Escala humana**: traduza números ("três séculos de seca, mais ou menos dez gerações").
- **Ritmo da frase**: alterne frases curtas e médias. Frase longa demais (> 35 palavras) cansa na voz.
- **Um capítulo a cada 1,5–3 min**, cada um com um nome forte (vira cartão na tela).
- **Mostre o método**: "os pesquisadores analisaram pólen preso em camadas de lama do fundo de um lago". A ciência fica concreta e filmável.

## 3. Honestidade científica (o que dá credibilidade e protege o canal)
- Use o vocabulário certo: "as evidências indicam", "a hipótese mais aceita", "ainda há debate".
- Nunca escreva "provou definitivamente", "a ciência não explica" ou "o que escondem de você" (o `checar` avisa).
- Teorias alternativas sem evidência podem aparecer **como o que são**, e nunca como verdade.
- Datas: diga o método e a margem quando importar ("datado por radiocarbono em cerca de…").

## 4. Escrever para a VOZ
- Números, datas e siglas **por extenso** no texto falado: "mil cento e setenta e sete antes de Cristo".
  O `checar` lista os números que faltam. Na tela (motions) pode usar algarismos.
- Nomes estrangeiros difíceis: escreva como se pronuncia, se a voz errar (teste com uma amostra).
- Pontuação é respiração: vírgula = pausa curta, ponto = pausa média, parágrafo = pausa longa (0,55 s).
- `(pausa 1.5s)` numa linha sozinha cria silêncio dramático, antes de uma revelação por exemplo.

## 5. Pistas para a montagem (dentro do roteiro)
- `[VISUAL: ...]` antes do parágrafo: o que deve aparecer. Seja filmável: "ruínas de Hattusa vistas de cima", não "a decadência".
- `[MOTION: data | Mil cento e setenta e sete antes de Cristo | Mediterrâneo Oriental]`
- `[MOTION: citacao | frase curta do estudo | Autor et al., ano — Revista]`
- `[MOTION: numero | 0 | 3200]` → depois ajuste `de`/`ate` na decupagem. `[MOTION: linha_tempo]` → preencha `itens`.
- `[SOM: impacto]` em viradas fortes (use pouco: no máximo uma a cada 1–2 min).
- `[FONTE: 2]` logo depois do dado.

## 6. Tamanho
Ritmo de narração documental: pt/es/fr/en ≈ 140–150 palavras/min, de/pl/cs ≈ 120–130.
10 minutos ≈ 1.400–1.500 palavras em português. O `checar` estima e avisa se passar de ±15%.

## 7. Idiomas
- Escreva **direto no idioma do vídeo** (não traduza palavra por palavra). Adapte exemplos e unidades ao público: km x milhas, "antes de Cristo" x "BC/BCE", "a.C.".
- Se o vídeo não for em português, mostre também um resumo em português para a pessoa aprovar.
- Termos de busca de imagem são sempre em inglês, qualquer que seja o idioma.

## 8. Antes de pedir aprovação
`python ferramentas/roteiro.py checar --projeto P` sem ERRO. Mostre à pessoa:
- duração estimada
- os 3 pontos mais fortes
- o que é hipótese
- a lista de fontes

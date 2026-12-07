# Guia 05 — Imagens, vídeos, trilha e direitos autorais

## Fontes de imagem e vídeo
| Fonte | Chave | Bom para | Licença | Crédito |
|---|---|---|---|---|
| Pexels | `PEXELS_API_KEY` (grátis em pexels.com/api) | paisagens, natureza, pessoas, drone, texturas | Pexels License | opcional (o kit credita) |
| Pixabay | `PIXABAY_API_KEY` (grátis em pixabay.com/api/docs) | idem + ilustrações | Pixabay Content License | opcional |
| Wikimedia Commons | não | **artefatos, sítios arqueológicos, mapas históricos, gravuras, museus** | CC BY / BY-SA / domínio público | **obrigatório** |
| NASA | não | espaço, Terra vista de cima, clima | geralmente domínio público | recomendado; não sugerir endosso |
| Internet Archive | não | filmes antigos, cinejornais em domínio público | varia por item (o kit filtra NC/ND) | conforme licença |
| Openverse | não | fotos CC de muitos acervos | CC (o kit pede só uso comercial) | **obrigatório** |
| YouTube / sites | não | drone de lugares específicos, palestras CC, acervos oficiais | só **Creative Commons** ou autorização escrita | **obrigatório** |

Dicas de busca:
- **Em inglês** e concreto: "Mycenae Lion Gate", "Hattusa ruins aerial", "cuneiform tablet museum", "dry cracked earth drought".
- Pexels/Pixabay para atmosfera (mar, céu, fogo, tempestade, deserto). Wikimedia para "a coisa real" (o artefato, o lugar, o mapa).
- Para história antiga, busque também pelo nome do museu ou do sítio ("British Museum Assyrian relief").
- Evite imagem com marca d'água, texto em outra língua, gente olhando para a câmera em contexto errado, coisas modernas em cena antiga (carros, prédios, celulares) e lugar errado (templo japonês ilustrando o Mediterrâneo).

## Fluxo no kit
1. `buscar_midia.py lote --projeto P [--fontes pexels,pixabay,wikimedia]` gera uma folha numerada por tomada em `03-midia/candidatos/`.
2. **Abra a folha**, escolha pelo sentido da fala e baixe: `buscar_midia.py baixar --projeto P --candidatos <nome> --escolha N --tomada ID`.
3. Candidatos marcados `[NC/ND NAO USAR]` têm licença não comercial ou sem alteração. O download é recusado.
4. Tudo baixado pelo kit vai para `03-midia/creditos.csv`. Material da própria pessoa (fotos, filmagens, gravações de tela) vai em `03-midia/proprio/` e não precisa de registro.
5. Filmes longos do Internet Archive: `baixar ... --inicio 120 --dur 20` baixa só o trecho.
6. O Wikimedia limita downloads. O kit usa os tamanhos padrão (1920/3840 px) e faz pausas.
   Se aparecer erro 429, espere alguns minutos. A pessoa pode pôr um contato próprio em `CONTATO_USER_AGENT` no `.env`, como pede a política do Wikimedia.

## YouTube e outros sites (yt-dlp)
```
python ferramentas/baixar_trecho.py buscar "hattusa drone" --n 10          (só Creative Commons)
python ferramentas/baixar_trecho.py info https://www.youtube.com/watch?v=...
python ferramentas/baixar_trecho.py trecho <URL> --inicio 1:10 --fim 1:18 --projeto P --tomada 12
```
- Vídeo com licença padrão do YouTube: o kit **recusa**, a menos que a pessoa tenha autorização escrita (`--permissao "e-mail de 20/11 do canal X"`).
- "Uso justo" (fair use) **não é garantia**: trecho alheio pode gerar reivindicação de direitos e derrubar a monetização. Na dúvida, não use.
- Proibido sempre: filmes, séries, novelas, telejornais, documentários comerciais (Netflix, History, NatGeo…), transmissões esportivas.
- Faça poucos downloads por vez. O kit espera alguns segundos entre um e outro para não ser bloqueado.

## Trilha musical (não vem no kit, por direitos)
Bibliotecas livres para canal monetizado:
- **YouTube Audio Library** (Estúdio do YouTube → Biblioteca de áudio). Algumas faixas pedem crédito.
- **Pixabay Music**. Licença Pixabay; músicas com Content ID podem gerar aviso, que se resolve com a licença da página.
- **Free Music Archive** (só faixas CC BY ou CC0, nunca NC).
- **Incompetech** (Kevin MacLeod, CC BY, crédito obrigatório).
- Bibliotecas pagas (Artlist, Epidemic, Envato), se a pessoa assinar.

Coloque o arquivo em `02-audio/trilha/` e aponte em `decupagem.json > audio > musica`. O volume fica em `musica_db` (−18 a −22).
A música abaixa sozinha quando há voz (ducking). Registre título/autor/licença da trilha em `05-entrega/creditos.txt`.
Sem trilha: `python ferramentas/sons.py drone --projeto P --dur <segundos> --tom D --clima sombrio|epico|misterio` gera uma cama tonal própria (sem direitos).

## Efeitos sonoros
`python ferramentas/sons.py kit --projeto P` sintetiza whoosh, whoosh_curto, impacto, riser, tique e pulso. São gerados na hora, sem direitos de ninguém.
O montador coloca whoosh nas transições e impacto nos mergulhos no preto (`audio.efeitos_nas_transicoes`).
Efeitos manuais: `"efeitos": [{"som": "impacto", "em": 0.0, "db": -12}]` na tomada.
Efeitos próprios da pessoa: arquivos `.wav` em `02-audio/efeitos/` (use o nome sem extensão) ou em `conhecimento/sons/` (valem para todos os projetos).
Regra de ouro: efeito sob a fala bem mais baixo que a voz (`efeitos_db` −14 ou menos). Impacto no máximo a cada 1–2 minutos.

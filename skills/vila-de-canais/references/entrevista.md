# Entrevista (nesta ordem)

Antes: confira o computador (SO, espaço livre, Python 3.10+, FFmpeg/FFprobe, Node opcional, `claude --version` e login do CLI, `codex --version` opcional). Mostre "tem / falta" e peça licença para instalar.
Lembrete: o `claude` do terminal tem login próprio, separado do app de desktop, e expira se ficar parado.

| # | Pergunta | Grava em `config.json` |
|---|---|---|
| 1 | Nome da vila | `nome` |
| 2 | Tema visual (lista em temas-visuais.md), dia/noite/ciclo, paleta, estilo dos bonecos, som de aviso | `tema`, `ciclo`, `paleta`, `bonecos`, `aviso_sonoro` |
| 3 | Canais: nome/apelido, link, nicho, idioma, país, público, formato (longo/Shorts), duração, estilo visual, vozes, pasta, vídeos por semana | `casas[]` |
| 4 | IA de áudio: Edge TTS (grátis), Kokoro/Piper (local), ElevenLabs, Gemini/Google TTS, OpenAI TTS, outra paga, voz própria | `audio.motor`, `audio.vozes` por casa/papel |
| 5 | IA de imagem: Codex (`codex exec ... -i ref.png`), Google Flow/ImageFX pelo navegador (só cliques reais, devagar), API (Gemini/Imagen, OpenAI, Stability, Leonardo, Ideogram), local (ComfyUI), nenhuma | `imagem.motor` |
| 6 | Baixar mídia online com a IA? Fontes: Pexels, Pixabay, Coverr, Mixkit, Wikimedia, NASA, Internet Archive, YouTube só CC, banco pago pelo navegador da pessoa | `midia.ligado`, `midia.fontes` |
| 7 | Motor de vídeo: FFmpeg, HTML+HyperFrames, Remotion, Blender/three.js, skill video-cinematografico; legenda, música, efeitos | `video.motor`, `video.legenda`, `video.musica` |
| 8 | Plano da IA e dia/hora do reset semanal; teto diário (padrão 1/7 ≈ 14 %) e reserva (padrão 2 %) | `energia` |
| 9 | Paradas de aprovação (tema, roteiro, vozes novas, texto da capa, entrega), horário de trabalho, modo automático por casa, casas em paralelo | `aprovacoes`, `horario_producao`, `vagas_operario` |
| 10 | Grava a tela? → modo "esconder nomes" ligado por padrão | `modo_gravacao` |
| 11 | Análise com dados do YouTube? (Data API pública, Analytics por OAuth feito pela pessoa, prints do Studio) | `analise` |

Teste de voz: 1 frase por voz escolhida, entregue o arquivo para a pessoa ouvir. Serviço pago: avise o custo; uma chamada por narração.
Sem canal ainda: crie uma casa fictícia "Teste" e ofereça o Observatório para achar nicho.
Fim: resumo de tudo + "ok" para construir.

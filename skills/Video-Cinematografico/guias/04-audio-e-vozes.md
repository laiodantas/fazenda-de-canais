# Guia 04 — Narração: vozes grátis e pagas

## Escolha do provedor
| Provedor | Custo | Precisa | Qualidade | Idiomas | Observação |
|---|---|---|---|---|---|
| **edge** (padrão) | grátis | internet, `pip install edge-tts` | muito boa | ~70 | vozes neurais da Microsoft; sem chave |
| **kokoro** | grátis | `pip install kokoro soundfile` (baixa o modelo na 1ª vez) | boa | en, es, fr, it, pt-BR, ja, zh, hi | roda OFFLINE no computador |
| **piper** | grátis | programa `piper` + arquivo `.onnx` da voz | média/boa | dezenas | OFFLINE e leve |
| **gtts** | grátis | `pip install gTTS` | simples | muitos | reserva, para emergência |
| **gemini** | plano grátis com limite diário | `GEMINI_API_KEY` (aistudio.google.com) | muito boa, expressiva | multilíngue | limite por minuto: o kit espera sozinho |
| **elevenlabs** | plano grátis com limite mensal | `ELEVENLABS_API_KEY` | excelente | multilíngue | gasta caracteres; voz no `--voz <voice_id>` |
| **darkplanner** | assinatura da pessoa | `DARKPLANNER_API_KEY` + `DARKPLANNER_BASE` | excelente, multivoz | multilíngue | **uma chamada por narração**: cada chamada conta no limite diário |
| fora do kit | — | o arquivo de áudio | — | — | `gerar_audio.py importar --arquivo narracao.mp3 [--srt]` |

Outras opções grátis que a pessoa pode usar por conta própria e depois importar: CapCut (texto para fala), Clipchamp, TTSMaker, Google AI Studio (aba de fala).

## Vozes edge recomendadas para documentário (teste antes)
- pt-BR: `pt-BR-AntonioNeural` (grave e firme), `pt-BR-FranciscaNeural`, `pt-BR-ThalitaMultilingualNeural`
- pt-PT: `pt-PT-DuarteNeural`
- en-US: `en-US-AndrewMultilingualNeural`, `en-US-ChristopherNeural`, `en-US-GuyNeural` · en-GB: `en-GB-RyanNeural`
- es: `es-ES-AlvaroNeural`, `es-MX-JorgeNeural` · fr: `fr-FR-HenriNeural`, `fr-FR-RemyMultilingualNeural`
- de: `de-DE-ConradNeural`, `de-DE-FlorianMultilingualNeural` · it: `it-IT-DiegoNeural`
- pl: `pl-PL-MarekNeural` · cs: `cs-CZ-AntoninNeural` · ru: `ru-RU-DmitryNeural` · ja: `ja-JP-KeitaNeural`

Lista completa: `python ferramentas/gerar_audio.py vozes --provedor edge --idioma pt-BR`

## Passo a passo
1. `python ferramentas/roteiro.py extrair --projeto P` cria `01-roteiro/roteiro_tts.txt` (só o que é falado + marcadores de capítulo).
2. Faça 2 ou 3 amostras e **envie os arquivos para a pessoa escolher**:
   `python ferramentas/gerar_audio.py amostra --provedor edge --voz pt-BR-AntonioNeural --projeto P`
3. Gere: `python ferramentas/gerar_audio.py gerar --projeto P --provedor edge --voz pt-BR-AntonioNeural --velocidade -5`
   - `--velocidade -5` = 5% mais lenta (documentário costuma ficar melhor entre -10 e 0).
   - Várias vozes: no roteiro use `NOME: fala` e mapeie em `projeto.json > voz > locutores`, ex. `{"NARRADOR": "pt-BR-AntonioNeural", "ESPECIALISTA": "pt-BR-FranciscaNeural"}`.
4. O kit corta o silêncio das pontas de cada trecho e iguala o volume entre eles.
   Depois põe pausas naturais (troca de locutor 0,35 s, parágrafo 0,55 s), nivela em −16 LUFS e gera `narracao.wav`, `narracao.srt` e `tempos.json`.
5. Confira: `python ferramentas/transcrever.py --projeto P` (Whisper grátis, local).
   - `palavras.json` alimenta a decupagem com tempo por palavra.
   - `legenda.srt` traz blocos curtos para legenda.
   - `conferencia_voz.txt` lista onde o ouvido difere do roteiro. Números escritos em algarismo pelo Whisper ("3 000" x "três mil") são normais. Nomes trocados não são.

## DarkPlanner (para quem assina)
- Em `config/.env`: `DARKPLANNER_API_KEY` e `DARKPLANNER_BASE` (endereço da API no painel da conta). Para roteiro com várias vozes, também `DARKPLANNER_MULTIVOZ_ID`.
- Vozes: `gerar_audio.py vozes --provedor darkplanner --idioma pt`. Ouça as prévias grátis no painel, sem gastar crédito.
- O kit manda a narração inteira em **uma** chamada, com pausas `<break time="…s"/>` e multivoz automática. Antes, mostra o uso do dia.
- Se der erro, **não tente de novo em laço**: leia a mensagem e corrija.

## ElevenLabs / Gemini
- ElevenLabs: crie a chave em elevenlabs.io → Profile → API Keys. `--voz` recebe o voice_id (liste com `vozes --provedor elevenlabs`).
- Gemini: chave grátis em aistudio.google.com. Vozes: Charon (grave, informativa), Orus, Fenrir, Kore…
  O modelo pode ser trocado em `GEMINI_TTS_MODEL` no `.env` se o Google lançar outro.

## Corrigir um trecho
- Erro de pronúncia: mude a grafia no `roteiro.md` (ex.: escreva o nome como se fala), rode `extrair` e gere de novo.
  Com voz grátis não há custo. Com voz paga, gere só se a pessoa autorizar.
- A narração precisa ser aprovada de ouvido pela pessoa antes da montagem.

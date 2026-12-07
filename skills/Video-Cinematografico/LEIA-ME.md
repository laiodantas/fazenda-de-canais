# Vídeo Cinematográfico — kit de produção com IA

**Um kit WebDark** · material para alunos

Do **título** ao **MP4**: pesquisa com fontes científicas, roteiro, narração (voz grátis ou a sua conta), análise dos
seus motions de referência, busca de imagens livres, motions cinematográficos, montagem com transições, cor, grão,
letterbox e mixagem. Funciona com **Claude Code**, **Codex / ChatGPT** e **Antigravity / Gemini**.

> Nada de pessoal vem no kit: sem chaves, sem canal, sem identidade visual de ninguém. Suas chaves ficam só no seu
> computador, em `config/.env`.

---

## Passo 1 — Instalar os programas (uma vez só)

**Windows** (PowerShell):
```powershell
winget install Python.Python.3.12
```
```powershell
winget install Gyan.FFmpeg
```
Feche e abra o terminal. Depois, dentro da pasta do kit:
```powershell
powershell -ExecutionPolicy Bypass -File instalar.ps1
```

**Mac / Linux**:
```bash
brew install python ffmpeg        # Mac (no Linux: sudo apt install python3-pip ffmpeg)
bash instalar.sh
```

Para conferir se ficou tudo certo, rode `python ferramentas/ambiente.py`.

## Passo 2 — Chaves (opcional)
Copie `config/.env.exemplo` para `config/.env` e preencha **só** o que tiver:
- `PEXELS_API_KEY`, `PIXABAY_API_KEY`: grátis em pexels.com/api e pixabay.com/api/docs (muito recomendadas)
- `ELEVENLABS_API_KEY`, `GEMINI_API_KEY`, `DARKPLANNER_API_KEY`: só se for usar essas vozes

Sem chave nenhuma o kit funciona com voz grátis (edge-tts) e acervos abertos (Wikimedia, NASA, Internet Archive, Openverse).
**Nunca mande seu `.env` para ninguém.**

## Passo 3 — Abrir na sua IA

### Claude Code (terminal, VS Code ou app)
- **Opção A, recomendada**: abra a pasta do kit no Claude Code e diga **"começar"**. A skill é carregada pela pasta `.claude/skills/`.
- **Opção B, para usar em qualquer pasta**: rode `powershell -ExecutionPolicy Bypass -File instalar_skill_claude.ps1` no Windows ou `bash instalar_skill_claude.sh` no Mac/Linux.
  Isso registra a skill `video-cinematografico` no seu usuário. Depois é só pedir "faz um vídeo cinematográfico sobre…".

### Codex (ChatGPT) — app, extensão ou terminal
Abra a pasta do kit como projeto e diga **"começar"**. O Codex lê o `AGENTS.md`, que manda seguir o `SKILL.md`.
> O ChatGPT do navegador (sem Codex) não roda os programas do kit no seu computador. Ali dá para fazer o roteiro e a
> análise escrita, mas o vídeo precisa do Codex ou de outra IA com terminal.

### Antigravity (Google) / Gemini CLI
Abra a pasta do kit como workspace e diga **"começar"**. O agente lê o `GEMINI.md` e `.agent/rules/`.

### Outras IAs com terminal (Cursor, Windsurf, Cline…)
Abra a pasta e peça: "leia o SKILL.md e siga as etapas".

## Passo 4 — Usar
Diga à IA o **título** (ou só o tema) e o **idioma**. Se quiser, aponte uma **pasta com motions ou vídeos de referência**.
A IA vai:
1. analisar as referências (cortes, transições, efeitos, ritmo, cor) e mostrar um resumo
2. pesquisar e escrever o roteiro com fontes, e **esperar a sua aprovação**
3. gerar amostras de voz para você escolher e depois a narração completa
4. decupar, buscar imagens e vídeos livres e criar os motions
5. mostrar a prévia e, com o seu ok, renderizar o vídeo final em `projetos/<nome>/05-entrega/`

## Ensinar mais coisas ao kit
Veja `conhecimento/LEIA-ME.md`. Dá para ensinar:
- novos estilos (analisando outros motions)
- regras da casa
- material de estudo
- LUTs de cor (`.cube`)
- fontes `.ttf`
- efeitos sonoros próprios

## Estrutura
```
SKILL.md              instruções da IA (o "cérebro" do kit)
AGENTS.md / CLAUDE.md / GEMINI.md   entradas para cada IA
guias/                guias detalhados por etapa
ferramentas/          programas em Python (análise, voz, busca, motions, montagem, conferência)
conhecimento/         estilos, lições, perfil do canal e material extra (cresce com o uso)
modelos/              modelos de roteiro e publicação
config/               .env (suas chaves) e config.json (preferências)
fontes/               coloque aqui fontes .ttf (opcional)
projetos/             seus vídeos (criados pelo kit)
```

## Problemas comuns
| Sintoma | Solução |
|---|---|
| "Não achei o ffmpeg" | instale o FFmpeg (passo 1) e **abra um terminal novo** |
| erro 429 no Wikimedia | espere uns minutos; ponha um contato seu em `CONTATO_USER_AGENT` no `.env` |
| voz grátis falhou | precisa de internet; tente de novo ou use `--provedor kokoro` (offline) |
| render lento | use `--previa` enquanto ajusta; o final 1080p leva algumas vezes a duração do vídeo |
| vídeo do YouTube recusado | não é Creative Commons; escolha outro (proteção da sua monetização) |

## Uso responsável
Use só mídia com licença que permita uso comercial (o kit confere) e dê os créditos (`creditos.txt` sai pronto).
Fontes científicas nunca são inventadas: se a IA não conseguir verificar, ela avisa.

---
Criado por **WebDark** para os alunos inscritos.

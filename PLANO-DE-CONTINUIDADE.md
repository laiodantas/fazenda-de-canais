# Vila dos Canais · MarineFord — Análise e Plano de Continuidade

> **Para que serve este arquivo:** reunir o diagnóstico completo do projeto, o plano de correções priorizado e um passo a passo para continuar o desenvolvimento no computador de casa, já criando a estrutura de pastas onde ficarão os vídeos.
>
> **Data da análise:** 07/12/2026
> **Estado do repositório:** 2 commits na `main`, sem alterações pendentes.
> **Veredito:** protótipo funcional e original, pronto para simulação; **não ligar o modo real antes de corrigir os 7 itens críticos** da seção 6.
>
> **Atualização 08/12/2026:** as correções de pasta de vídeo, reset semanal, `parcial`, aprovação duplicada, watchdog/lock de fila, `Host`/`Origin`, dependências e o redesign do mapa/personagens foram aplicados. Veja [MELHORIAS-APLICADAS.md](MELHORIAS-APLICADAS.md). O item P0-7 (sandbox/allowlist dos agentes) continua aberto.

---

## Sumário

1. [Visão geral](#1-visão-geral)
2. [Como o projeto funciona](#2-como-o-projeto-funciona)
3. [Estrutura de pastas](#3-estrutura-de-pastas)
4. [Preparar o PC de casa](#4-preparar-o-pc-de-casa)
5. [Migrar o estado atual](#5-migrar-o-estado-atual)
6. [Bugs confirmados e correções](#6-bugs-confirmados-e-correções)
7. [Gargalos de desempenho](#7-gargalos-de-desempenho)
8. [Segurança](#8-segurança)
9. [Design e experiência](#9-design-e-experiência)
10. [Produto e conteúdo](#10-produto-e-conteúdo)
11. [Plano de execução com checkboxes](#11-plano-de-execução-com-checkboxes)
12. [Testes a criar](#12-testes-a-criar)
13. [Processo de desenvolvimento](#13-processo-de-desenvolvimento)
14. [Comandos úteis](#14-comandos-úteis)
15. [Solução de problemas](#15-solução-de-problemas)
16. [O que não foi testado](#16-o-que-não-foi-testado)
17. [Próximos passos](#17-próximos-passos)

---

## 1. Visão geral

A Vila dos Canais é um painel local em formato de vila 2D, feito para operar vários canais de vídeo com agentes de IA. Cada casa é um canal; cada bonequinho é um funcionário (pauteiro, roteirista, narrador, editor, designer, auditor, carteiro etc.). O operário pega tarefas de uma fila e executa o CLI escolhido (OpenCode, Codex ou Claude).

**Stack atual:**

- Servidor: Python com biblioteca padrão (`http.server`, `json`, `threading`), em `127.0.0.1:4790`.
- Painel: HTML, CSS e JavaScript puro, com o mapa em SVG.
- Estado: arquivos JSON em `dados/`, com trava de arquivo e escrita atômica.
- Conteúdo: pastas em `canais/`, `memoria/`, `correio/` e `relatorios/`.
- Motor de vídeo: kit `skills/Video-Cinematografico` (FFmpeg, Pillow, edge-tts, yt-dlp).
- Motores de IA: OpenCode Go, Codex e Claude Code (opcional).

**Pontos fortes:**

- Originalidade visual e identidade própria; o mapa em SVG não parece um dashboard genérico.
- Censura para gravação de tela.
- Modo simulação antes do modo real.
- Lixeira em vez de exclusão definitiva.
- Loop do auditor com limite de devoluções.
- Pipeline híbrido de voz (Edge TTS local, 0 tokens).
- Coleta real de outliers via yt-dlp.
- Log ao vivo das tarefas.
- Contrato de saída estruturado (`=== RELATORIO VILA ===`).
- Aprovação humana nas etapas críticas.

**Fragilidades principais:**

- O modo real ainda não tem robustez de produção (timeout, idempotência, instância única).
- O modelo de dados em JSON não escala e cresce sem retenção.
- O frontend não tem estados de carregamento/erro em vários pontos.
- A acessibilidade e o contraste precisam de atenção.
- Não há testes automatizados nem CI.
- O agente tem permissões amplas (`--auto`) e acesso à raiz do projeto, incluindo o `.env`.

**Avaliação qualitativa (opinião técnica, não uma métrica):**

| Área | Nota | Comentário |
|---|---:|---|
| Ideia e originalidade | 9/10 | O conceito de vila operacional é forte e memorável. |
| Backend | 7/10 | Organizado, mas monolítico e sem robustez de produção. |
| Frontend | 7/10 | Bonito e funcional, mas sem acessibilidade/estado. |
| Operação | 6/10 | Fluxo claro, mas frágil em falhas e concorrência. |
| Segurança | 5/10 | Local, porém agentes com `--auto` e segredos acessíveis. |
| Desempenho | 6/10 | Ok com 1 casa; escala mal. |
| Testes | 2/10 | Praticamente inexistentes. |

---

## 2. Como o projeto funciona

### Fluxo de um vídeo

```text
Pauteiro → tema aprovado → Roteirista → roteiro aprovado
        → Narrador (voz) + Designer (thumb) em paralelo
        → Editor (montagem) → Auditor (nota)
        → Carteiro (pacote no Correio) → pessoa posta e marca "Postei"
```

- O **Grande Cérebro** conversa sobre estratégia com memória isolada por canal e pode enviar pedidos ao Pauteiro, ao Shorteiro ou ao Consultório.
- O **Consultório (SUS)** agenda lotes para casas que estiverem livres.
- O **Organizador** prepara agendamento, SEO, playlists, comunidade e comentário fixado.
- O **Shorteiro** cria de 1 a 30 Shorts.
- O **Analista** dá nota semanal S–E.
- O **Demolidor** arquiva a casa e manda as pastas para a Lixeira.

### Contrato de saída dos agentes

Todo funcionário deve terminar com:

```text
=== RELATORIO VILA ===
status: feito | aguardando_aprovacao | falhou | parcial
nota: <opcional 0 a 10, para o Auditor>
devolver_para: <opcional: editor|narrador|roteirista|designer>
resumo: <1 a 3 frases para a pessoa>
arquivos: <caminhos separados por ; ou vazio>
proximo: <papel do próximo funcionário ou 'dono' ou 'nenhum'>
pergunta: <uma decisão que trava o seu trabalho, ou vazio>
=== FIM ===
```

O operário lê esse bloco com regex. Sem o bloco, a tarefa é tratada como `parcial`.

### Modos de execução

- **Simulação:** não chama CLIs de IA; grava artefatos de exemplo e avança o fluxo. Custo zero.
- **Real:** chama OpenCode, Codex ou Claude; consome cota/tokens.
- **Pipeline híbrido:** quando o narrador usa Edge TTS, a narração e o SRT são gerados em Python, sem tokens.

### Energia

- `teto_dia_pct` (padrão 14,3%) e `reserva_pct` (padrão 2%).
- O painel **não lê o uso real da conta**. Você calibra digitando a porcentagem que vê no painel da IA; o sistema soma uma estimativa por tarefa.
- Há rodízio para o motor reserva quando o principal passa de 95%.
- **O reset semanal automático ainda não está implementado** (ver item 2 dos bugs).

---

## 3. Estrutura de pastas

### Estrutura completa

```text
VilaDeCanais/
├─ Abrir MarineFord.bat
├─ LEIA-ME.md
├─ ENTREVISTA.md
├─ PLANO-DE-CONTINUIDADE.md      ← este arquivo
├─ config.json                    (configuração sem chaves)
├─ .env                           (chaves — NUNCA versionar)
├─ .env.example                   (modelo de chaves)
├─ .gitignore
├─ preparar_casa.ps1              (script sugerido na seção 4)
│
├─ app/
│  ├─ index.html
│  ├─ app.css
│  └─ app.js
│
├─ funcionarios/
│  ├─ _regras_comuns.md
│  ├─ catalogo.json
│  ├─ pauteiro.md
│  ├─ roteirista.md
│  ├─ narrador.md
│  ├─ editor.md
│  ├─ designer.md
│  ├─ auditor.md
│  ├─ carteiro.md
│  ├─ shorteiro.md
│  ├─ organizador.md
│  ├─ analista.md
│  ├─ cacador.md
│  ├─ viabilidade.md
│  ├─ estrategista.md
│  ├─ pedreiro.md
│  ├─ demolidor.md
│  └─ bibliotecario.md
│
├─ dados/
│  ├─ vila.json                   (casas/canais)
│  ├─ fila.json                   (tarefas)
│  ├─ mensagens.json              (diário da vila)
│  ├─ consultorio.json            (agendamentos)
│  ├─ energia.json                (cotas e livro-caixa)
│  ├─ tarefas/
│  │  ├─ T-AAAAMMDD-0001.md
│  │  ├─ T-AAAAMMDD-0001.live.log
│  │  ├─ T-AAAAMMDD-0001_prompt.md
│  │  └─ T-AAAAMMDD-0001_out.txt
│  ├─ analise/
│  │  └─ <slug>/
│  │     └─ outliers_referencias.json
│  └─ cerebro/
│     └─ <slug>.json
│
├─ memoria/
│  └─ <slug>/
│     ├─ CANAL.txt
│     ├─ PUBLICO.txt
│     ├─ ESTILO.txt
│     ├─ HISTORICO.txt
│     ├─ LICOES.txt
│     ├─ PERFIL_CANAL.md
│     └─ PLANO_30_DIAS.md
│
├─ canais/
│  └─ <slug>/
│     ├─ 01-Roteiro/
│     ├─ 02-Audio/
│     ├─ 03-Postar/
│     ├─ 04-Material/
│     └─ AAAA-MM/
│        └─ 001/
│           ├─ 01-Roteiro/
│           ├─ 02-Audio/
│           ├─ 03-Postar/
│           └─ 04-Material/
│
├─ correio/
│  └─ <slug>/
│     └─ <video>/
│        ├─ PACOTE.md
│        ├─ (MP4, SRT, capas)
│        └─ .postado
│
├─ relatorios/
│  └─ *.md
│
└─ skills/
   ├─ Video-Cinematografico/
   │  ├─ SKILL.md
   │  ├─ AGENTS.md
   │  ├─ guias/
   │  ├─ ferramentas/
   │  ├─ conhecimento/
   │  ├─ config/
   │  │  ├─ config.json
   │  │  └─ .env              (chaves do kit — NUNCA versionar)
   │  └─ projetos/
   └─ vila-de-canais/
      ├─ SKILL.md
      └─ references/
```

### Regras de organização

- `dados/`, `canais/`, `correio/` e `relatorios/` são **estado de operação**; não devem ir para o git.
- `memoria/` também é estado de operação e deve ser ignorada (hoje ela está versionada — ver item 13).
- `.env` e `skills/Video-Cinematografico/config/.env` contêm segredos e nunca devem ser versionados nem enviados por chat/e-mail.
- Cada canal tem sua própria pasta e sua própria memória; nada se mistura entre canais.
- Cada vídeo deve ter sua própria pasta `AAAA-MM/NNN`; o bug 1 faz todos caírem em `001`.

---

## 4. Preparar o PC de casa

### 4.1 Pré-requisitos

Instale, nesta ordem:

1. **Git** — para clonar/versionar.
2. **Python 3.11 ou superior** — marque “Add Python to PATH”.
3. **Node.js LTS** — necessário para OpenCode/Codex.
4. **FFmpeg e ffprobe** — o kit de vídeo usa.
5. **yt-dlp** — coleta de outliers e downloads.
6. **OpenCode** e **Codex** — instale e faça login na sua conta.
7. **Claude Code** (opcional).
8. **Editor** de sua preferência (VS Code, Cursor etc.).

Comandos sugeridos no Windows (PowerShell):

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Gyan.FFmpeg -e
python -m pip install -U yt-dlp
```

> O nome do pacote do Node pode variar. Se `winget` não encontrar, baixe do site oficial.
> Para o `yt-dlp`, se instalar via `pip`, ele pode ficar como `yt-dlp.exe` em `%LOCALAPPDATA%\Programs\Python\Python312\Scripts`. Confirme com `where yt-dlp`.

### 4.2 Copiar ou clonar o projeto

**Opção A — começar limpo em casa (recomendado se o estado atual é só teste):**

```powershell
cd C:\
git clone <URL-DO-REPOSITORIO> VilaDeCanais
cd VilaDeCanais
```

**Opção B — levar o estado atual (canal de teste, fila, memória):**

1. No PC antigo, feche o servidor.
2. Compacte a pasta `VilaDeCanais` em um `.zip`.
3. **Não inclua** `.env`, `__pycache__`, `*.pyc` e, se for usar git, a pasta `.git`.
4. No PC novo, extraia em `C:\VilaDeCanais`.

> Para continuar a operação, o zip deve incluir `dados/`, `memoria/`, `canais/`, `correio/` e `relatorios/`. Essas pastas não estão no git.

### 4.3 Script para criar a estrutura de pastas

Salve o conteúdo abaixo como **`preparar_casa.ps1`** na raiz do projeto e execute uma vez no PowerShell:

```powershell
# preparar_casa.ps1
# Cria a estrutura base da Vila dos Canais no PC de casa.
# Nao sobrescreve arquivos existentes.

$ErrorActionPreference = "Stop"
$raiz = if ($PSScriptRoot) { $PSScriptRoot } else { Get-Location }
Set-Location $raiz

Write-Host "== Preparando a Vila em $raiz ==" -ForegroundColor Cyan

$pastas = @(
    "app",
    "funcionarios",
    "dados",
    "dados/tarefas",
    "dados/analise",
    "dados/cerebro",
    "memoria",
    "canais",
    "correio",
    "relatorios",
    "skills"
)
foreach ($p in $pastas) {
    New-Item -ItemType Directory -Force -Path (Join-Path $raiz $p) | Out-Null
    Write-Host "  pasta ok: $p"
}

$jsons = [ordered]@{
    "dados/vila.json"         = '{"casas":[]}'
    "dados/fila.json"         = '{"tarefas":[]}'
    "dados/mensagens.json"    = '{"mensagens":[]}'
    "dados/consultorio.json"  = '{"agendamentos":[]}'
    "dados/energia.json"      = '{"ultimo_reset":"","motores":{},"livro_caixa":[]}'
}
foreach ($k in $jsons.Keys) {
    $alvo = Join-Path $raiz $k
    if (-not (Test-Path $alvo)) {
        Set-Content -Path $alvo -Value $jsons[$k] -Encoding UTF8
        Write-Host "  json criado: $k"
    } else {
        Write-Host "  json mantido: $k"
    }
}

# .env inicial a partir do exemplo (nunca copie segredos de outro PC por chat)
$envExemplo = Join-Path $raiz ".env.example"
$envAlvo = Join-Path $raiz ".env"
if ((-not (Test-Path $envAlvo)) -and (Test-Path $envExemplo)) {
    Copy-Item $envExemplo $envAlvo
    Write-Host "  .env criado a partir de .env.example - preencha com suas chaves." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Estrutura pronta." -ForegroundColor Green
Write-Host "Proximos passos:"
Write-Host "  1) python -m venv .venv"
Write-Host "  2) .\.venv\Scripts\Activate.ps1"
Write-Host "  3) python -m pip install --upgrade pip"
Write-Host "  4) python -m pip install edge-tts send2trash"
Write-Host "  5) python vila.py --check"
Write-Host "  6) python vila.py"
```

Se o PowerShell bloquear a execução:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\preparar_casa.ps1
```

### 4.4 Criar o ambiente Python e instalar dependências

Recomendado: um `venv` dentro do projeto.

```powershell
cd C:\VilaDeCanais
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install edge-tts send2trash
```

Dependências do kit de vídeo:

```powershell
python -m pip install -r skills\Video-Cinematografico\requirements.txt
```

> `edge-tts` é essencial para o pipeline híbrido. `send2trash` é opcional (há fallback para a Lixeira do Windows), mas recomendado. `pywebview` é opcional.

> Se você usa `venv`, o `Abrir MarineFord.bat` atual chama `python` do PATH. Ative o venv antes de rodar ou ajuste o `.bat` para usar `.venv\Scripts\python.exe`.

### 4.5 Configurar as chaves

1. Abra o `.env` na raiz.
2. Preencha apenas o que for usar:
   - `PEXELS_API_KEY`, `PIXABAY_API_KEY` — mídia grátis.
   - `CONTATO_USER_AGENT` — contato para o Wikimedia.
   - `ELEVENLABS_API_KEY`, `GEMINI_API_KEY`, `DARKPLANNER_API_KEY` — vozes.
   - `YOUTUBE_API_KEY`, `OPENAI_API_KEY` — atualmente não usados pelo código; podem ficar vazios.
3. O sistema copia automaticamente as chaves do kit para `skills/Video-Cinematografico/config/.env` quando você salva pelo painel.
4. **Nunca** copie o `.env` do PC antigo por WhatsApp, e-mail ou chat. Recrie no PC novo.

### 4.6 Validar e abrir

```powershell
python vila.py --check
python vila.py
```

Acesse `http://127.0.0.1:4790`.

### 4.7 Primeiro teste no PC de casa

1. O painel abre em **SIMULAÇÃO**.
2. Clique em **+ Canal** e crie uma casa de teste.
3. Abra o **Pauteiro**, pesquise 5 temas e aprove um.
4. Rode **1 Ciclo** no topo.
5. Aprove o roteiro, a voz, a capa e a entrega.
6. Veja o pacote no **Correio**.
7. Só depois mude para **REAL**, com orçamento baixo.

---

## 5. Migrar o estado atual

### O que copiar

| Item | Copiar? | Observação |
|---|---|---|
| `*.py`, `app/`, `funcionarios/`, `skills/`, `config.json` | Sim | Código e configuração. |
| `.env` | **Não** | Recrie no PC novo; não transporte segredos. |
| `dados/` | Se quiser continuar | Casas, fila, energia, tarefas, cérebro. |
| `memoria/` | Se quiser continuar | Memória dos canais. |
| `canais/` | Se quiser continuar | Roteiros, áudios, material. |
| `correio/` | Se quiser continuar | Pacotes prontos. |
| `relatorios/` | Opcional | Histórico de relatórios. |
| `__pycache__/`, `*.pyc` | Não | Lixo de execução. |
| `.git/` | Depende | Se for clonar, não copie; se for continuar o histórico, copie. |
| `skills/Video-Cinematografico/config/.env` | **Não** | Recrie com as chaves. |
| `skills/Video-Cinematografico/projetos/` | Opcional | Projetos de vídeo do kit. |

### Checklist de migração

- [ ] Fechar o servidor no PC antigo.
- [ ] Fazer backup do estado (`dados/`, `memoria/`, `canais/`, `correio/`, `relatorios/`).
- [ ] Zipar o projeto sem `.env` e sem caches.
- [ ] No PC novo, extrair/clonar.
- [ ] Rodar `preparar_casa.ps1`.
- [ ] Criar o `venv` e instalar dependências.
- [ ] Recriar o `.env` com as chaves.
- [ ] Rodar `python vila.py --check`.
- [ ] Abrir o painel e confirmar que a casa de teste aparece.
- [ ] Rodar 1 ciclo em simulação.
- [ ] Fazer um backup do estado novo antes de mudar para REAL.

---

## 6. Bugs confirmados e correções

### 6.1 Críticos — bloquear o modo real até corrigir

#### Bug 1 — Todos os vídeos do mês caem na pasta `001`

- **Onde:** `operario.py:130` lê `casa["ultimo_video"]`; `vila.py:395` define `"001"` e ninguém incrementa.
- **Impacto:** o segundo vídeo sobrescreve roteiro, áudio e material do primeiro; o Correio usa `001` como nome do pacote e colide.
- **Correção:** calcular o próximo número livre de forma atômica, persistir `ultimo_video` e usar um identificador único por vídeo.
- **Critério de aceite:** criar dois vídeos na mesma casa e verificar as pastas `001` e `002`, com pacotes separados no Correio.

#### Bug 2 — Reset semanal de energia não existe

- **Onde:** `energia.py:86` apenas exibe `reset_dia`/`reset_hora`; `pct_semana` nunca zera.
- **Impacto:** o painel diz “renova dom 21:00”, mas o operário fica bloqueado indefinidamente até calibrar à mão.
- **Correção:** implementar `_normalize_week_counters` com `ultimo_reset`, fuso e regra de domingo 21:00; gravar o reset.
- **Critério de aceite:** com `ultimo_reset` antigo e `pct_semana: 80`, após a normalização o valor deve ser `0`.

#### Bug 3 — Tarefa `parcial` avança o pipeline

- **Onde:** `operario.py:831-839` dispara a próxima etapa para `feito` e `parcial`; `operario.py:659-662` sempre cria narrador+designer para o roteirista, ignorando o `proximo`.
- **Impacto:** conteúdo incompleto avança e gasta tokens em narração/capa.
- **Correção:** só disparar em `feito`; em `parcial`, deixar para decisão humana; no roteirista, respeitar status e `proximo`.
- **Critério de aceite:** forçar `parcial` com `proximo: nenhum` e confirmar que nenhuma tarefa é criada.

#### Bug 4 — Aprovar duas vezes duplica a produção

- **Onde:** `vila.py:423-486` não verifica se a tarefa está `aguardando_aprovacao`.
- **Impacto:** clique duplo, duas abas ou retry criam dois narradores e dois designers.
- **Correção:** aceitar apenas `aguardando_aprovacao`, responder 409 se já processada e desabilitar o botão após o clique.
- **Critério de aceite:** aprovar duas vezes e confirmar que a segunda chamada não cria tarefas.

#### Bug 5 — Timeout e cancelamento não são confiáveis

- **Onde:** `operario.py:256-294` só verifica o timeout quando chega uma linha; `terminate()` não mata a árvore de processos no Windows; `processar_tarefa` não tem `try/finally`.
- **Impacto:** CLI travado em silêncio trava a tarefa e a vaga; filhos (ffmpeg/yt-dlp) ficam órfãos; tarefa fica `fazendo` até reiniciar.
- **Correção:** watchdog independente, `taskkill /T` ou Job Object, `try/finally` para resetar o estado e timeouts por papel.
- **Critério de aceite:** processo que dorme 60 s com timeout 5 s deve ser encerrado em ~5 s; a tarefa não pode ficar `fazendo`.

#### Bug 6 — Dois operários podem rodar ao mesmo tempo

- **Onde:** `vila.py:48` cria o `MANAGER` no import; `operario.py:886` roda `recuperar_travadas` ali; não há lock de instância.
- **Impacto:** subir a vila com `operario.py --loop` aberto pode resetar tarefas `fazendo` do outro processo, causando execução duplicada.
- **Correção:** lock de instância por arquivo/PID e um único dono da fila; `recuperar_travadas` só no boot do processo que vai operar.
- **Critério de aceite:** subir os dois e confirmar que o segundo não inicia ou que a fila tem um único dono.

#### Bug 7 — Risco de execução nos agentes

- **Onde:** `operario.py:318-327` usa `opencode run --auto`; `operario.py:346-350` dá `--add-dir BASE_DIR` ao Codex; o catálogo lista ferramentas por papel, mas isso não é aplicado.
- **Impacto:** prompt injection vindo de páginas/transcrições/memória pode induzir `Bash`/`Write`; o `.env` está na raiz acessível.
- **Correção:** sandbox/container/worktree isolado, allowlist de ferramentas por papel, negar leitura de `.env`, remover `--auto` ou usar permissões restritas.
- **Critério de aceite:** rodar um agente com prompt malicioso em sandbox e confirmar que ele não acessa `.env` nem fora do worktree.

### 6.2 Altos — quebram funcionalidade prometida

| # | Problema | Onde | Correção |
|---|---|---|---|
| 8 | Demolir casa não limpa `correio/`, `dados/analise/` e `dados/cerebro/`. | `vila.py:1089-1112` | Mover tudo para a Lixeira e limpar índices. |
| 9 | Operações longas bloqueiam o HTTP (`rodar_uma`, `coletar_outliers`, `testar_motores`, `cerebro/mensagem`). | `vila.py:741, 753, 878, 922` | Responder 202, rodar em background e acompanhar por polling/SSE. |
| 10 | Validação fraca: JSON `null` → 500; casa/papel não validados; `/api/correio/postei` aceita qualquer diretório; modal não exige 3 referências. | `vila.py:618-623, 766-773, 973-985` | Schema de entrada, 400 claro, validar casa/papel/pacote e referências. |
| 11 | `energia.json` é reescrito a cada `GET /api/estado` (a cada 3 s). | `energia.py:64` | Separar leitura de normalização; gravar só quando o dia/reset mudar; cache. |
| 12 | `.env` não é carregado no processo; `OPENAI_API_KEY` e `YOUTUBE_API_KEY` não são usados. | `vila.py:51-130` | Carregar no boot e documentar/implementar cada chave; remover as mortas. |
| 13 | `memoria/` está versionada no git. | `.gitignore` | Ignorar `memoria/` e versionar um exemplo sanitizado. |
| 14 | Sem `requirements.txt` na raiz; `edge-tts`/`send2trash` não documentados no `.bat`. | raiz | Criar `requirements.txt` e `doctor.py`; atualizar o `.bat`. |
| 15 | `yt-dlp` é chamado direto, sem `resolve_cli_prefix`. | `pesquisador.py:59` | Usar o resolvedor; instalar como `.exe` no Windows. |
| 16 | MP4 é lido inteiro sem `Range`; `Range` inválido pode dar 500. | `vila.py:1122-1152` | Streaming em chunks, `HEAD`, validar `Range`, ETag. |

### 6.3 Médios — experiência e manutenção

| # | Problema | Onde | Correção |
|---|---|---|---|
| 17 | Censura vaza slug no Cérebro e máscara da chave no drawer de energia. | `app.js:1194, 973` | Aplicar `maskText` em tudo; ocultar a máscara na censura. |
| 18 | Consultório sem limite real de 10; `estado.fila` corta em 140; `total_funcionarios` é `10 + casas × 6`. | `vila.py:315, 321, 325` | Limitar de verdade, paginar e calcular do catálogo. |
| 19 | UI sem `try/catch` em `brain-send`, `openWidgetDrawer`, `loadBrainHistory`; input limpo antes da resposta; sem loading. | `app.js:1155, 1183-1204, 1721-1733` | Wrapper único de API com toast, loading/disabled e manter o texto até sucesso. |
| 20 | Chat do Cérebro não inclui o histórico da conversa no prompt e não tem “nova conversa”. | `vila.py:536-558`, `app.js:1183-1204` | Incluir as últimas mensagens, botão de nova conversa e gerenciamento. |
| 21 | `aprovacoes.vozes_novas`, `ciclo`, `midia.fontes`, `imagem.motor`, `video.motor` e `ferramentas` do catálogo não são aplicados. | config/catálogo | Implementar ou remover da UI/docs. |
| 22 | `limpar.py --sim` apaga de verdade com `rmtree`. | `skills/Video-Cinematografico/ferramentas/limpar.py:19-33` | Renomear para `--apagar`; `--sim` deve ser dry-run; usar Lixeira. |
| 23 | Catálogo de referência sem `organizador` e divergente do vivo. | `skills/vila-de-canais/references/funcionarios/catalogo.json` | Gerar a cópia a partir do catálogo vivo. |
| 24 | Primeira carga anima entregas antigas. | `app.js:30, 590-605` | Semear `seenDeliverIds` com as mensagens atuais. |
| 25 | `parse_relatorio` pega o primeiro bloco; `_extract_opencode_text` concatena tudo. | `operario.py:209-253, 297-315` | Pegar o último bloco ou usar nonce; filtrar a última mensagem. |
| 26 | Aprovação grava comentário de aprovação em `LICOES.txt` e marca ajuste como `feito`. | `vila.py:436-457` | Separar lição de comentário; criar estado `ajustada`. |
| 27 | Aprovação manual não propaga `tentativa_auditoria`. | `vila.py:461-475` | Propagar para o loop do auditor não reiniciar. |
| 28 | `claude` sem permissões explícitas pode travar em headless. | `operario.py:362-394` | Configurar permissões ou manter desativado com aviso. |
| 29 | `cérebro` não passa pelo controle de energia nem registra custo. | `vila.py:536-558` | Aplicar `pode_executar` e `registrar_uso`. |
| 30 | `_criar_casa` inicia pauta por padrão, sem aviso. | `vila.py:418` | Default `false` ou checkbox explícito. |
| 31 | Sem validação de `Host`/`Origin`; DNS rebinding pode acessar a API local. | `vila.py:590-624` | Checar `Host`/`Origin` e token CSRF. |

---

## 7. Gargalos de desempenho

1. **Polling de 3 s + estado O(n).** `montar_estado` varre memória, tarefas, cérebro, correio, relatórios e thumbs a cada chamada. Medi ~25 ms com 1 casa e 1 tarefa; o custo cresce com o número de casas, arquivos e tarefas.
2. **Escrita de `energia.json` a cada poll.** `status_energia` chama `update_json`; o frontend chama `/api/estado` a cada 3 s. São ~20 escritas por minuto.
3. **`fila.json` cresce para sempre.** Cada tarefa é reescrita inteira; o arquivo nunca é podado. Depois de meses, cada escrita fica O(n).
4. **Logs ao vivo.** `_append_live_log` abre/fecha o arquivo a cada linha; `/api/tarefa/progresso` lê o arquivo inteiro e corta os últimos 5 KB a cada 1,2 s.
5. **Re-render do SVG a cada 3 s.** `renderHouses`/`renderCivicRow` reescrevem o `innerHTML`; hover/foco se perdem e a tela pisca. `animateCars` reescreve a camada de carros a 60 fps sem delta-time.
6. **Requisições longas no handler.** `coletar_outliers` pode levar até 250 s (10 canais × 25 s).
7. **Sem cache** de config/catálogo/correio/cérebro; tudo é lido do disco a cada 3 s.
8. **Frontend sem reentrância.** O `setInterval` pode disparar uma nova requisição antes da anterior terminar; não há `AbortController` nem pausa com `document.hidden`.

### Metas sugeridas

| Métrica | Hoje | Meta |
|---|---|---|
| `GET /api/estado` com 10 casas | ~25 ms × fator de crescimento | < 50 ms |
| Payload do estado | ~14 KB com 1 casa | < 100 KB com 20 casas |
| Log ao vivo | leitura completa a cada 1,2 s | leitura incremental (seek) |
| `fila.json` | cresce sem limite | arquivamento + SQLite |
| Render do mapa | a cada 3 s | só o que mudou |

---

## 8. Segurança

### Riscos atuais

- **Agentes com `--auto`:** o OpenCode autoaprova permissões; um prompt injection pode executar comandos.
- **Acesso ao `.env`:** o Codex recebe `--add-dir BASE_DIR`; o OpenCode roda dentro do repo. O `.env` está na raiz.
- **API local sem Host/Origin:** DNS rebinding pode acessar `/api/memoria/exportar`, `/api/chaves` e outras rotas.
- **Chaves em texto puro:** `.env` no disco, sem ACL restrita.
- **Censura apenas visual:** o DOM e o JSON ainda contêm os nomes reais.

### Recomendações

1. Rodar agentes em container/VM/worktree isolado.
2. Allowlist de ferramentas por papel; negar `Read` de `.env` e de `skills/**/config/.env`.
3. Remover `--auto` em produção ou usar um agente dedicado com permissões mínimas.
4. Mover segredos para o keyring do sistema ou para um diretório fora do repo.
5. Validar `Host` (`127.0.0.1:4790`/`localhost:4790`) e `Origin`; adicionar token CSRF nos POSTs.
6. Na censura, mascarar também slugs, IDs, nomes de arquivos e máscaras de chave.
7. Nunca colar chaves em chat, issue, log ou print.

---

## 9. Design e experiência

### O que está bom

- A vila em SVG é original, memorável e comunica o domínio.
- A censura para gravação é um diferencial.
- O modo simulação antes do real é a decisão de produto mais importante.
- A Lixeira, o loop do auditor e o pipeline híbrido mostram maturidade.
- O contrato de relatório e a esteira de aprovação são boas bases.

### O que mudar

1. **Contraste dos cabeçalhos das casas.** Texto branco sobre `#f59e0b`, `#22c55e` ou `#0ea5e9` falha em WCAG AA. Calcule a luminância e escolha texto preto ou branco; ou use uma faixa escura atrás do título.
2. **Tipografia mínima.** Há textos de 7,5 px e 8,5 px no SVG e 11 px na UI. Suba para 12 px (texto) e 14 px (títulos); use fonte pixel só em títulos grandes.
3. **Alvos de clique.** WCAG 2.2 AA pede 24×24 px; o ideal é 44×44. NPCs, monitores e `.mini-btn` estão abaixo. Aumente a área clicável com um retângulo transparente.
4. **Layout responsivo.** Sidebar de 228 px + drawer de 360 px consomem 588 px. Em 1366 px, o mapa fica apertado. Sidebar colapsável, drawer em overlay em telas menores, modo foco e minimapa.
5. **Hierarquia do HUD.** Oito botões competem. Agrupe em “Operação”, “Config” e “Ajuda”; mantenha “Aprovações” e “Operário” visíveis.
6. **Estados de carregamento e erro.** Toda ação assíncrona deve desabilitar o botão, mostrar spinner e tratar falha. Erros devem ser persistentes, não um toast de 4 s.
7. **Chat do Cérebro.** Markdown sanitizado, “pensando…”, streaming, “Nova conversa”, busca no histórico, exportar e citar mensagem anterior.
8. **Legenda de status.** “z z”, “ocioso”, “dormindo”, “fazendo”, “aguardando” precisam de legenda ou tooltip.
9. **Custo no HUD.** Mostre custo estimado do dia e saldo por motor; hoje só há “% de energia”.
10. **Censura completa.** Slugs, máscaras de chave e nomes de arquivos também.
11. **Ciclo dia/noite.** O config promete ciclo automático, mas só existe o botão “Luzes”. Implemente por horário ou remova a promessa.
12. **Acessibilidade.** `role="dialog"`, `aria-modal`, foco preso e ESC nos modais; `tabindex`/`role="button"` nos nós do SVG; navegação por teclado; `aria-label` nos ícones; `prefers-reduced-motion`.
13. **Onboarding.** Um tour curto do fluxo reduz a curva de aprendizado.
14. **Empty states.** Ações contextuais nos vazios (“Nenhum pacote no Correio. Rode o Auditor para liberar.”).
15. **Kanban por vídeo.** A esteira agrega por papel; mostre uma linha do tempo por vídeo no drawer da casa.

---

## 10. Produto e conteúdo

- **Métricas reais.** O `YOUTUBE_API_KEY` existe no `.env.example`, mas não é usado. O Analista dá nota semanal olhando apenas entregas. Integre YouTube Data/Analytics ou importe CSV do Studio para CTR, retenção e tempo de exibição.
- **Direitos no pacote.** O kit registra `creditos.csv`, mas o `PACOTE.md` não inclui créditos/licenças. Inclua e faça o Auditor checar.
- **URL de publicação.** O “Postei” grava apenas a data. Peça a URL e registre no histórico; isso alimenta o Analista.
- **Outliers mais justos.** O score é `views / mediana do canal`; favorece vídeos antigos e virais. Normalize por idade, inscritos e formato; filtre Shorts.
- **Capa determinística.** O Designer depende do agente para gerar a arte. Crie um `capa.py` com templates, tipografia e aprovação de texto.
- **Pipeline híbrido além do narrador.** Conversão de áudio, SRT, normalização, cortes simples e capas podem ser Python/FFmpeg determinístico.
- **Checklist de “pronto”.** Critérios objetivos por etapa (duração, loudness, SRT, licenças, capa, título); o agente só para o subjetivo.
- **Orçamento por casa.** Limite semanal por canal para um não consumir a cota dos outros.
- **Feedback loop.** Sem métricas reais, o ciclo não aprende com CTR/retenção. Esse é o maior ganho de produto a médio prazo.

---

## 11. Plano de execução com checkboxes

### P0 — antes de qualquer uso real

- [ ] **P0-1** Corrigir a pasta única `001` e persistir `ultimo_video`.
- [ ] **P0-2** Implementar o reset semanal de energia.
- [ ] **P0-3** Só disparar a próxima etapa em `feito`; tratar `parcial` como pendência.
- [ ] **P0-4** Tornar a aprovação idempotente (409 na segunda tentativa).
- [ ] **P0-5** Watchdog de subprocessos + `kill` da árvore + `try/finally`.
- [ ] **P0-6** Lock de instância única e um único dono da fila.
- [ ] **P0-7** Sandbox/allowlist dos agentes; negar `.env`.
- [ ] **P0-8** Testes de regressão para P0-1 a P0-7.

### P1 — estabilidade e operação

- [ ] **P1-1** Trocar a fila JSON por SQLite (tarefas, eventos, custos).
- [ ] **P1-2** Cache de estado com invalidação por mtime; separar estado rápido do lento.
- [ ] **P1-3** SSE para log e estado em tempo real.
- [ ] **P1-4** Limpar `correio/`, `dados/analise/` e `dados/cerebro/` ao demolir.
- [ ] **P1-5** 202 + background para operações longas.
- [ ] **P1-6** Validação de entrada (schema, casa, papel, pacote, referências).
- [ ] **P1-7** Carregar `.env` no boot; documentar/implementar chaves.
- [ ] **P1-8** `requirements.txt` + `doctor.py` + `.gitignore` de `memoria/`.
- [ ] **P1-9** Streaming de MP4 com `Range`/ETag.
- [ ] **P1-10** Retenção de logs e tarefas antigas; backup diário.

### P2 — qualidade e escala

- [ ] **P2-1** Contrato de saída em JSON Schema; fallback para o bloco de texto.
- [ ] **P2-2** Auditoria objetiva (duração, loudness, SRT, direitos) em Python.
- [ ] **P2-3** Orçamento por tarefa/vídeo/dia com alerta e bloqueio.
- [ ] **P2-4** Retry com backoff e “dead letter”.
- [ ] **P2-5** Logging estruturado e `metricas.jsonl`.
- [ ] **P2-6** Pipeline híbrido para mais etapas (áudio, SRT, capa, cortes).
- [ ] **P2-7** Integração com métricas reais do YouTube.

### P3 — design e produto

- [ ] **P3-1** Contraste automático dos cabeçalhos.
- [ ] **P3-2** Tipografia mínima e alvos de clique.
- [ ] **P3-3** Sidebar colapsável, drawer overlay e modo foco.
- [ ] **P3-4** Loading/erro persistentes em todas as ações.
- [ ] **P3-5** Chat com Markdown, streaming e nova conversa.
- [ ] **P3-6** Legenda de status, custo no HUD e censura completa.
- [ ] **P3-7** Ciclo dia/noite automático.
- [ ] **P3-8** Acessibilidade (ARIA, teclado, foco, reduced motion).
- [ ] **P3-9** Onboarding, empty states e kanban por vídeo.

### Ordem recomendada

1. P0-1, P0-2, P0-3 e P0-4 (perda de trabalho e custo duplicado).
2. P0-5 e P0-6 (travamento e concorrência).
3. P0-7 (segurança).
4. P1-1 a P1-5 (estrutura).
5. P3-1 a P3-4 (design que mais impacta o uso diário).
6. O restante.

### Definition of Done

Uma tarefa só está pronta quando:

- O comportamento novo tem teste automatizado (ou justificativa registrada).
- `python -m py_compile` e `node --check` passam.
- O fluxo de simulação continua funcionando.
- Não há regressão de path traversal, Lixeira ou aprovação.
- O README/plano foi atualizado quando a mudança afeta o uso.

---

## 12. Testes a criar

### Unitários

- `safe_slug`, `is_within`, `read_json`/`write_json`/`update_json`.
- `parse_relatorio`: bloco ausente, status inválido, nota com vírgula, campos extras.
- `calcular_outliers`: canal com 1 vídeo, views zero, empate.
- `energia`: reset, teto diário, reserva, rodízio, calibração.
- `_aprovar_tarefa`: aprovação, ajuste, duplicação, tarefa inexistente.
- `_pick`: uma tarefa por papel, pausadas, bloqueio do editor, vagas.
- `_aprovar_temas_pauteiro`: seleção vazia, IDs inválidos, reprocurar.

### Integração

- Servidor em porta efêmera: `GET /api/estado`, criação de casa, tarefa, aprovação.
- Path traversal em `/arquivo`, `/api/relatorio`, `/api/tarefa/log`.
- Corpo JSON inválido, `null`, array, `Content-Length` inválido.
- Cancelamento de tarefa em fila e em execução.
- Demolir casa e conferir que `correio/`, `dados/analise/` e `dados/cerebro/` foram limpos.

### E2E (Playwright)

- Abrir o painel, criar casa, rodar 1 ciclo em simulação.
- Aprovar roteiro, voz, capa e entrega.
- Ver o pacote no Correio e marcar “Postei”.
- Abrir o Cérebro, enviar mensagem, criar nova conversa.
- Censura: ativar e conferir que nomes/mídias estão ocultos.

### Caos

- Matar o processo no meio de uma tarefa e reiniciar.
- Dois operários simultâneos.
- Corromper `fila.json` e verificar recuperação/aviso.
- Disco cheio ou sem permissão de escrita.
- CLI que não responde e CLI que sai com erro no meio.

### CI

- Windows e Linux.
- `ruff`, `pytest`, `node --check`, `eslint`.
- Cache de dependências; rodar em PR e em `main`.

---

## 13. Processo de desenvolvimento

- **Branches e PRs:** não commitar direto na `main`; usar `feat/`, `fix/`, `chore/`.
- **Commits convencionais:** o projeto já usa `feat:`; manter.
- **Changelog:** registrar mudanças que afetam o uso.
- **Versionamento do kit:** o `Video-Cinematografico` é vendorizado; se atualizar, pode sobrescrever customizações. Use submódulo, pacote com versão ou registre a versão no config.
- **Backup:** diário de `dados/`, `memoria/`, `canais/`, `correio/`; testar a restauração uma vez.
- **Logs:** `logging` com rotação e `metricas.jsonl` por tarefa.
- **Revisão:** para mudanças em fila/energia/agentes, exigir teste de regressão.
- **Documentação:** manter `LEIA-ME.md`, este plano e o `CHANGELOG.md` atualizados.
- **Segurança:** nunca commitar `.env`, nunca colar chaves em issue/log, revisar permissões dos agentes a cada mudança.

---

## 14. Comandos úteis

```powershell
# Abrir o painel
cd C:\VilaDeCanais
python vila.py

# Validar o estado sem abrir o servidor
python vila.py --check

# Rodar em outra porta
python vila.py --port 4791 --no-browser

# Operário: um ciclo
python operario.py --once

# Operário: loop contínuo
python operario.py --loop

# Sintaxe Python
python -m py_compile vila.py operario.py storage.py energia.py pipeline_hibrido.py pesquisador.py lixeira.py

# Sintaxe do frontend
node --check app\app.js

# Ambiente do kit
python skills\Video-Cinematografico\ferramentas\ambiente.py

# Instalar dependências do painel
python -m pip install edge-tts send2trash

# Instalar dependências do kit
python -m pip install -r skills\Video-Cinematografico\requirements.txt

# Ver o que está versionado
git ls-files

# Ver o que está ignorado
git status --ignored
```

---

## 15. Solução de problemas

| Sintoma | Causa provável | Solução |
|---|---|---|
| `OSError: [WinError 10048]` ao abrir | Porta 4790 ocupada | Feche o processo antigo ou use `--port 4791`. |
| `CLI opencode não encontrado` | PATH ou instalação | Instale e confirme `where opencode`; reinicie o terminal. |
| `edge-tts` falha | Sem internet ou pacote ausente | `pip install edge-tts`; teste a conexão. |
| Amostra de voz não toca | Autoplay do navegador | Clique na página antes de testar; o áudio é gerado no servidor. |
| Lixeira não funciona | `send2trash` ausente e PowerShell bloqueado | `pip install send2trash` ou ajuste a ExecutionPolicy. |
| `yt-dlp` não encontrado | Instalado como `.cmd` ou fora do PATH | Instale como `.exe` ou ajuste o PATH; veja o bug 15. |
| Casa não aparece após clonar | `dados/vila.json` não está no git | Crie a casa pelo painel ou copie `dados/`. |
| Nome do canal aparece na gravação | Censura incompleta | Ative a censura e confira o Cérebro/chaves (bug 17). |
| Tarefa fica “fazendo” para sempre | Timeout não disparou | Reinicie; veja o bug 5 e implemente o watchdog. |
| Energia não renova no domingo | Reset não implementado | Calibre manualmente até o bug 2 ser corrigido. |
| Dois operários rodando | Sem lock de instância | Feche um; veja o bug 6. |

---

## 16. O que não foi testado

- Uma produção real de ponta a ponta com OpenCode/Codex (custaria tokens e tempo).
- A interface em navegador real, em diferentes resoluções, com teclado e leitor de tela.
- Dois operários simultâneos, queda de energia no meio de uma tarefa e restauração de backup.
- Upload/publicação no YouTube (não há integração implementada).
- Linux/macOS e uma instalação limpa do zero.
- Carga com muitas casas, muitos vídeos e meses de histórico.
- O kit `Video-Cinematografico` em produção real (apenas sintaxe e diagnóstico de ambiente).

---

## 17. Próximos passos

1. **Preparar o PC de casa** com a seção 4; rodar o `preparar_casa.ps1`.
2. **Corrigir os P0** na ordem recomendada; começar por P0-1, P0-2, P0-3 e P0-4.
3. **Escrever os testes de regressão** dos bugs reproduzidos.
4. **Adicionar `requirements.txt`, `doctor.py` e `.gitignore` de `memoria/`**.
5. **Trocar a fila por SQLite e adicionar SSE/cache** — o maior ganho estrutural.
6. **Revisar o design** com foco em contraste, tipografia, alvos, loading/erro e acessibilidade.
7. **Rodar um vídeo real controlado**, com orçamento baixo e aprovação em cada etapa.

> **Regra de ouro:** enquanto os P0 não estiverem fechados, use apenas o modo **SIMULAÇÃO**. O modo real pode sobrescrever vídeos, duplicar custos e travar a fila.

---

### Anexo A — Estrutura de uma casa/vídeo

```text
canais/
└─ meu-canal/
   ├─ 01-Roteiro/
   ├─ 02-Audio/
   ├─ 03-Postar/
   ├─ 04-Material/
   └─ 2026-12/
      ├─ 001/
      │  ├─ 01-Roteiro/roteiro.md
      │  ├─ 02-Audio/narracao.mp3
      │  ├─ 02-Audio/narracao.srt
      │  ├─ 03-Postar/capa.png
      │  ├─ 03-Postar/auditoria.md
      │  └─ 04-Material/decupagem.json
      └─ 002/
         └─ ...
```

### Anexo B — Checklist do primeiro vídeo em casa

- [ ] Painel abre em `http://127.0.0.1:4790`.
- [ ] Casa criada com 3 referências.
- [ ] Pauteiro gerou 5 temas.
- [ ] Tema aprovado.
- [ ] Roteiro aprovado.
- [ ] Voz e thumbnail geradas.
- [ ] Edição concluída.
- [ ] Auditoria com nota ≥ 8.
- [ ] Pacote no Correio.
- [ ] “Postei” marcado.
- [ ] Backup do estado feito.

### Anexo C — Decisões de arquitetura recomendadas

| Decisão | Recomendação | Motivo |
|---|---|---|
| Fila | SQLite | Concorrência, histórico, paginação e idempotência. |
| Estado no frontend | SSE + cache | Menos polling e menos carga no servidor. |
| Contrato dos agentes | JSON Schema | Menos falhas de parsing que regex. |
| Etapas determinísticas | Python/FFmpeg | Menos tokens e menos variabilidade. |
| Segredos | Keyring ou fora do repo | Evita leitura pelo agente. |
| Agentes | Sandbox/allowlist | Reduz risco de prompt injection. |
| Testes | pytest + Playwright | Cobre backend e fluxo real. |
| Deploy | Local, 127.0.0.1 | O produto é single-user por enquanto. |

---

**Fim do documento.**

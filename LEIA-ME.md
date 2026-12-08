# Vila dos Canais · MarineFord

Painel-jogo local em formato de vila 2D (estilo sala aberta pixel-art) para operar múltiplos canais dark com **OpenCode Go** e **Codex**, integrado ao motor cinematográfico `Video-Cinematografico`.

---

## 1. Como instalar em outro PC (clone do GitHub) e abrir
- Rode **`powershell -NoProfile -ExecutionPolicy Bypass -File .\preparar_casa.ps1`** para criar as pastas locais (`dados/`, `memoria/`, `canais/`, `correio/`, `relatorios/`) e o `.env` externo em `%APPDATA%\VilaDeCanais\.env`.
- Crie o ambiente Python e instale as dependências:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install -r requirements.txt
  python doctor.py
  ```
- Autentique seus CLIs (`opencode`, `codex`, `claude`) e configure suas chaves de API pelo painel em **Config. / Energia** (salvas fora do repositório).
- Dê dois cliques em **`Abrir MarineFord.bat`** ou rode `python vila.py` dentro da pasta `VilaDeCanais`.
- Acesse **`http://127.0.0.1:4790`** no navegador (restrito ao seu PC, com proteção de origem e token CSRF).

---

## 2. Estrutura da Vila (de cima para baixo)

### Linha Cívica (topo da vila)
- **🔬 Laboratório de Pesquisa:** abriga o **Caçador de Nichos**, o **Analista de Viabilidade** e o **🧠 Grande Cérebro** (chat estratégico em tela cheia com memória isolada por canal e botões de envio direto ao Pauteiro, Shorteiro e Consultório).
- **🖥️ Servidor:** exibe o total de registros salvos e permite exportar toda a memória da vila em `.txt`.
- **⚡ Energia:** acompanha a cota semanal do **OpenCode Go** e **Codex**, alterna entre **Simulação** e **Real** e faz **rodízio automático aos 95%**.
- **📮 Correio:** reúne os pacotes finais prontos para postar (`PACOTE.md`, MP4, SRT, capas), marca como **Postei** e limpa temporários (`04-Material` → Lixeira).
- **🏛️ Praça:** reúne **Pedreiro** (cria casas), **Analista de Desempenho** (nota semanal `S`–`E`), **Demolidor** (envia canal parado para a Lixeira) e o quiosque **SHORTS** com o **Shorteiro** (1–30 Shorts).
- **🏥 Consultório (SUS):** fila sequencial de 10 lotes que despacha automaticamente novos vídeos/Shorts quando uma casa termina as tarefas atuais.
- **📅 Organizador:** prepara agendamento, otimização de SEO/tags, playlists, post da comunidade e comentário fixado.

### Casas dos Canais (grade escalável 3 por linha + lote `+ Nova Casa`)
Cada **CASA** é um canal independente com interruptor **ON / OFF** no cabeçalho, **TV** (assistir MP4), **Esteira de Vídeos** (5 contadores: `Roteiro`, `Voz/Thumb`, `Edição`, `Auditoria`, `Prontos`), **Thumbs 2×2**, **Nota da Semana** e **6 estações clicáveis**:
- **Designer** *(Codex + Pillow)* · **Pauteiro** *(aprovação por checkboxes + 3+ referências)* · **Roteirista** *(dispara Narrador e Designer em paralelo)* · **Narrador** *(Edge TTS / Chatterbox / Dark Planner / ElevenLabs / Gemini)* · **Editor** *(`Video-Cinematografico`)* · **Auditor** *(correção direta para qualquer papel + grava regras permanentes no servidor)*.

---

## 3. Barra Lateral, Censura e Escalabilidade
- **Barra Lateral Esquerda:** busca rápida e lista agrupada com pontos de status e alertas âmbar; clicar em qualquer funcionário foca o mapa e abre o **Inspetor lateral direito**.
- **Censura (`Censura: LIGADA`):** borra nomes dos canais, títulos e mídias caso você grave a tela.
- **Modo Simulação vs. Real:** começa em `SIMULAÇÃO` (custo zero) para validar sua operação e pode ser alternado para `REAL` em **Config. / Energia** quando quiser executar os CLIs `opencode` e `codex` de verdade.

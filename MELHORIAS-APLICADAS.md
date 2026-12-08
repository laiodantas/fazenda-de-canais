# Melhorias aplicadas — 08/12/2026

Este documento resume o que foi corrigido e redesenhado a partir da revisão de design e do plano de continuidade. O modo de execução continua em **SIMULAÇÃO** por padrão.

## 1. Base e segurança

| Item | Resultado |
|---|---|
| Pasta de vídeo única (`001`) | `operario._proximo_video_pasta` agora reserva `001`, `002`, `003`... por mês, persiste `ultimo_video` e nunca sobrescreve. O primeiro tema aprovado continua na pasta do Pauteiro; os demais ganham pastas próprias. |
| Reset semanal de energia | Implementado em `energia.py` com `reset_dia`/`reset_hora` (padrão domingo 21:00). O `energia.json` só é gravado quando o dia/semana realmente vira, em vez de a cada poll de 3 s. |
| Tarefa `parcial` | Não avança mais o pipeline sozinha. Aparece no mapa como **REVISAR**, entra na Caixa de Aprovação e pode ser aprovada ou refeita por decisão humana. |
| Aprovação duplicada | A segunda aprovação da mesma tarefa retorna **409** e não cria Narrador/Designer duplicados. O botão também ignora cliques repetidos. |
| Timeout e cancelamento | Watchdog independente encerra a árvore de processos (`taskkill /T` no Windows); `try/finally` remove o processo ativo e uma exceção inesperada marca a tarefa como `falhou` em vez de deixá-la presa em `fazendo`. |
| Dois operários | Lock em `dados/operario.lock` com PID: só um processo é dono da fila. `recuperar_travadas` não mexe na fila de outro operário vivo. |
| `falhou` eterno | O estado do papel e da casa agora olha a **última** tarefa, não qualquer falha antiga. |
| DNS rebinding | `Host` e `Origin` só aceitam loopback (`127.0.0.1`, `localhost`, `::1`); POST de origem externa recebe 403. |
| Dependências e git | `requirements.txt` criado; `memoria/` e temporários adicionados ao `.gitignore`. |

## 2. Personagens

- Sprite pixel de 16×24 com cabeça, cabelo, tronco, braços e pernas.
- Pele, cabelo e corte são escolhidos por hash de `casa + papel`: o mesmo funcionário fica sempre igual e cada casa tem variação.
- Acessórios por função: headset no Narrador, lupa/óculos no Auditor, prancheta no Pauteiro, caderno no Roteirista, boina no Designer, fones no Editor, binóculo no Caçador, capacete no Pedreiro, boné no Carteiro, jaleco no Médico etc.
- Estados visuais reais: **trabalhando** (digitando), **seu OK** (acenando, balão `!`), **na fila** (`…`), **falhou** (`✖`), **revisar** (`…` laranja), **livre** (respirando) e **dormindo** (`zZ`).
- O monitor foi movido para o lado da mesa; o boneco fica atrás da mesa, com rosto e acessório visíveis.
- Etiquetas com largura calculada pelo texto; "Organizador", "Viabilidade" e "Demolidor" não estouram mais.
- Cada boneco tem atraso de animação próprio, evitando o pulo sincronizado.

## 3. Vila e fazenda

- **Casa com dois níveis de detalhe:** no zoom próximo aparece o interior com as 6 mesas; no zoom afastado aparece o telhado grande com nome, estado, nota, entregas e os 6 funcionários em miniatura.
- **Horta por casa:** quatro canteiros (Roteiro, Voz/Thumb, Edição, Auditoria) com plantas que crescem por etapa; a colheita aparece quando há vídeo pronto. A nota S/A deixa a horta florida; D/E deixa seca.
- **Janelas de estado:** acesas quando trabalhando, âmbar quando esperando você, azuis na fila, vermelhas em falha, apagadas quando pausada.
- **Contraste automático** no título da casa (texto preto ou branco conforme a luminância da cor).
- **Cidade viva:** turbina da energia gira, LEDs e cooler do servidor animam, calendário do Organizador mostra o mês atual, camas do Consultório mostram pacientes ocupando vagas, Correio mostra a quantidade real de caixas e o caminhão, fonte da Praça tem água animada.
- **Noite automática** pelo relógio do PC (19h–6h), com janelas e lampiões acesos; o botão "Noite/Dia" permite assumir o controle.
- **Estradas e árvores:** árvores saíram da pista, entraram arbustos, lampiões, faixas de pedestre e calçadas. O gramado ganhou um segundo padrão para disfarçar a repetição.
- **Carteiro andando:** a entrega não é mais um 📦 voando; um boneco caminha da casa até o Correio.

## 4. Código do mapa

- `shape-rendering="crispEdges"` e zoom em degraus (40% a 200%) para preservar o pixel art.
- Mapa redesenhado **por casa**: só a casa cujo estado mudou é reconstruída; as demais mantêm as animações.
- Carros criados uma única vez; o loop só altera `transform`, com delta-time e pausa quando a aba está oculta.
- Redimensionar a janela não desfaz mais o zoom: `ResizeObserver` mantém o centro. O drawer vira overlay em telas menores.
- Pointer Events com arrasto, roda e pinça; clique real nos funcionários corrigido (captura de ponteiro só depois do arrasto).
- Legendas de estado, `aria-label`, navegação por teclado (Enter/Espaço), foco visível, ESC fecha drawers e `prefers-reduced-motion`.
- Censura agora também mascara o nome do canal na sidebar e a máscara das chaves.
- Toasts de erro ficam mais tempo e podem ser fechados; chamadas de API têm timeout e tratamento de erro; o chat do Cérebro não apaga a mensagem antes da resposta.

## 5. Verificações executadas

```powershell
node --check app\app.js
python -m py_compile vila.py operario.py energia.py storage.py pesquisador.py pipeline_hibrido.py lixeira.py
python -m unittest discover -s testes -v
```

- `node --check`: ok.
- `py_compile`: ok.
- Testes: **7 passaram** (`testes/test_melhorias.py`), cobrindo reset semanal/diário, numeração de pastas e aprovação idempotente.
- Verificação manual no navegador: mapa, zoom próximo/afastado, noite, abertura de drawer, clique em funcionário e arrasto do mapa funcionando; sem erros de JavaScript do painel.
- API: `GET /api/estado` 200; `POST` com `Origin` externo 403; `POST` local 200.

## 6. Rodada 2 — Segurança (P0-7), estabilidade e preparo para GitHub

- **Sandbox e allowlist por papel (P0-7):**
  - Criado `opencode.json` na raiz e política dinâmica por papel (`OPENCODE_CONFIG_CONTENT`) negando leitura/edição de `.env`, edição do código do servidor/engine e `external_directory`, além de desabilitar `bash`/`edit`/`webfetch` conforme `funcionarios/catalogo.json`.
  - Removido `--add-dir BASE_DIR` do Codex (`operario.py`): cada papel recebe apenas os diretórios mínimos necessários (e o Grande Cérebro roda em `read-only` sem `--add-dir`).
  - Claude Code recebe `--allowedTools`/`--disallowedTools` alinhados ao catálogo.
- **Segredos fora do repositório:**
  - `.env` agora é salvo por padrão fora do repo (`%APPDATA%\VilaDeCanais\.env` no Windows / `~/.config/vila-de-canais/.env` no POSIX), carregado no boot (`carregar_env_seguro`) e filtrado do ambiente dos subprocessos de agentes (`ambiente_seguro_agente`).
  - `memoria/` foi removida do índice do Git (`git rm --cached -r memoria`), mantendo os arquivos locais intactos.
- **CSRF + Origin rigoroso:** bloqueio de `Origin: null`, validação de `Sec-Fetch-Site` e token `X-Vila-CSRF` por sessão injetado no HTML e enviado automaticamente pelo painel.
- **Bugs corrigidos e higiene:**
  - Concorrência no Windows: `read_json`/`write_json` em `storage.py` agora usam trava por arquivo + retry no `os.replace` (evita retorno silencioso de `{}` em leituras simultâneas).
  - `_proximo_video_pasta` agora reinicia por mês (`ultimo_video_mes`) e só `pauteiro`/`roteirista` reservam nova pasta (evita pastas vazias `002`/`003` ao rodar `organizador`/`shorteiro`).
  - `parse_relatorio` passa a ler o **último** bloco `=== RELATORIO VILA ===` da saída.
  - Operações longas (`rodar_uma`, `coletar_outliers`, `cerebro/mensagem`, `motores/testar`) respondem `202 Accepted` com job em background (`/api/job?id=...`) e polling transparente no frontend.
  - Grande Cérebro envia o histórico recente da conversa no prompt, passa pelo controle/registro de energia, respeita Censura no aviso e ganhou botão **+ Nova conversa**.
  - Demolidor limpa `correio/`, `dados/analise/`, `dados/cerebro/<slug>.json` e cancela tarefas pendentes; Consultório impõe o teto real de 10 pendentes; `limpar.py` do kit usa Lixeira com `--apagar`; `pesquisador.py` usa `resolve_cli_prefix("yt-dlp")`; `/arquivo` faz streaming em chunks de 64 KB com `HEAD` e `Range` seguro (`416`); cache TTL curto em `montar_estado()`.
  - Criado `doctor.py` e atualizados `preparar_casa.ps1`, `Abrir MarineFord.bat` e `LEIA-ME.md` para clonar e rodar facilmente em outro PC.
- **Testes:** adicionada suíte de integração (`testes/test_integracao.py`), totalizando **12 testes passando** (`python -m unittest discover -s testes -v`).

## 7. O que ainda fica para depois (próximas evoluções)

1. **Refinamento de design** (próximo passo planejado).
2. **Métricas reais do YouTube** e URL de publicação no "Postei".
3. **Auditoria objetiva em Python** (duração, loudness, SRT, créditos) e capa determinística (`capa.py`).
4. **Escala maior (quando passar de ~5 canais):** migrar fila JSON para SQLite + SSE.
5. **Onboarding e kanban por vídeo.**

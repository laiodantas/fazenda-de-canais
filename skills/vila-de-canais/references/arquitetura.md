# Arquitetura

## Stack
- Servidor: Python só com biblioteca padrão (`http.server`, `json`, `threading`), em `127.0.0.1:<porta>` (ex.: 4790). Nunca `0.0.0.0`.
- Painel: `app/index.html`, `app/app.css`, `app/app.js`; mundo em SVG/canvas; consulta `GET /api/estado` a cada 3–5 s.
- Janela própria opcional: `pywebview`. Atalho `Abrir Vila.bat` / `abrir_vila.sh`: checa login da IA (chamada mínima no modelo mais barato; se falhar, abre o login para a pessoa) e sobe o servidor. Se o servidor cair, a janela sobe outro.
- Tudo em JSON com trava de arquivo (`.lock` + tentativa com espera) porque vários operários escrevem ao mesmo tempo.

## Pastas
```
<Vila>/
  Abrir Vila.bat  vila.py  operario.py  energia.py  lixeira.py
  config.json (sem chaves)   .env (chaves)   .gitignore   LEIA-ME.md
  funcionarios/<papel>.md  funcionarios/_regras_comuns.md  funcionarios/catalogo.json
  memoria/<casa>/ CANAL.txt PUBLICO.txt ESTILO.txt HISTORICO.txt LICOES.txt PERFIL_CANAL.md
  dados/ vila.json fila.json mensagens.json energia.json tarefas/<id>.md analise/<casa>/
  correio/<casa>/<video>/PACOTE.md
  relatorios/   app/ (index.html app.css app.js sprites/ sons/)
```
Pasta de cada vídeo: `<pasta do canal>/<AAAA-MM>/<nº>/01-Roteiro 02-Audio 03-Postar 04-Material`. A `04-Material` só vai para a Lixeira após a aprovação final.

## API do servidor (mínimo)
| Rota | Faz |
|---|---|
| GET /api/estado | casas, prédios, fila, aprovações pendentes, energia, operário ligado? |
| POST /api/tarefa | {casa, papel, instrucao} → entra na fila |
| POST /api/aprovar | {tarefa, comentario, decisao: aprovar/ajuste} |
| POST /api/recado | {casa, texto} → tarefa para o auditor distribuir |
| POST /api/operario | ligar/desligar |
| POST /api/energia/calibrar | {pct} |
| POST /api/casa | criar/pausar/automatico/apagar (apagar exige digitar o nome; vai para a Lixeira) |
| GET /arquivo?c=... | serve MP4/PNG da pasta do canal para TV e Mural (só dentro das pastas cadastradas) |

## Fila (`dados/fila.json`)
```json
{"id": "T-20260101-0001", "casa": "teste", "papel": "roteirista", "instrucao": "...",
 "estado": "fila|fazendo|aguardando_aprovacao|feito|falhou|esperando_energia",
 "criada": "ISO", "inicio": null, "fim": null, "custo_usd": 0, "relatorio": null, "pai": null}
```

## Operário (`operario.py`)
```
claude -p "<instrução + caminho da memória da casa + pasta do vídeo>"
  --append-system-prompt-file funcionarios/<papel>.md
  --model <modelo do papel> --output-format stream-json --verbose
  --max-budget-usd <limite do papel>
```
- cwd = pasta do canal. Junte `_regras_comuns.md` ao prompt do papel (arquivo temporário) ou passe dois arquivos.
- Permissões: pergunte à pessoa. Mais seguro: lista de permissões em `.claude/settings.json` da pasta (python, ffmpeg, ffprobe, node). Mais solto: `--dangerously-skip-permissions` (explique o risco).
- Lê o bloco `=== RELATORIO VILA === ... === FIM ===` com regex; sem bloco = `parcial` com aviso.
- `feito` + `proximo: <papel>` → cria a próxima tarefa. `aguardando_aprovacao` → casa pisca âmbar; aprovar cria a próxima com o comentário da pessoa. `falhou` → janela vermelha + mensagem no diário.
- Uma tarefa por casa por vez; casas em paralelo até `vagas_operario`.
- Antes de cada tarefa: `energia.pode(custo_teto)`; fora do horário ou sem energia → `esperando_energia`.
- Mensagem de "usage limit"/limite da IA → `esperando_energia`, tenta de novo depois.
- Ao subir, retoma tarefas `fazendo`.
- Windows: processos filhos com `creationflags=0x08000000` (CREATE_NO_WINDOW) para não piscar terminal.
- Outra IA de reserva (ex.: `codex exec`) nos papéis marcados `reserva: true`, com o mesmo contrato do bloco final.
- Lê o custo da rodada do evento final do stream-json e grava no livro-caixa.

## Energia (`energia.py`)
- `teto_dia_pct` (padrão 100/7 ≈ 14,3) e `reserva_pct` (padrão 2).
- A vila NÃO lê o uso real da conta. A pessoa calibra digitando a % que vê na tela de uso; daí em diante soma `custo_usd / estimativa_semana_usd * 100` por tarefa. Ajuste `estimativa_semana_usd` até bater com a tela por alguns dias.
- Reset semanal no dia/hora informados (cuidado com fuso horário).
- Livro-caixa por tarefa: data, casa, papel, custo, % estimada.

## Fases
1. Esqueleto e mundo (tema, casas, prédios). 2. Funcionários. 3. Operário e fila. 4. Fluxo de vídeo na casa (Esteira, TV, Mural, Equipe, Memória, Recado, Ações; Caixa de aprovação no topo). 5. Energia, relatórios, limpeza (Lixeira). 6. Central de análise (opcional). 7. Teste completo com casa fictícia clicando no painel; apagar a casa de teste pela vila; LEIA-ME.md.

## Fluxo de um vídeo
pauteiro → (tema) → roteirista → (roteiro) → narrador → editor → designer → (texto da capa) → auditor → (entrega) → carteiro → Correio → pessoa posta e clica "Postei".
Shorteiro corta os Shorts depois da entrega. Analista dá a nota semanal; bibliotecário organiza a memória à noite (ambos só com energia sobrando).

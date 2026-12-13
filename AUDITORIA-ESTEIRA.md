# Auditoria da Fazenda de Canais · 13/12/2026

**Recomendação** — manter a operação em simulação até concluir um piloto supervisionado. A montagem e o empacotamento funcionaram com mídia de teste. Ainda falta demonstrar que os agentes produzem, sem intervenção técnica, todos os arquivos de um vídeo publicável.

## Resultado por etapa

| Etapa | Evidência e limite |
|---|---|
| Descoberta e viabilidade | Caçador e Analista dependem dos agentes. A seleção da oportunidade, a criação da casa e o cadastro das referências ainda exigem intervenção. A coleta por canal funciona separadamente. |
| Mineração | O yt-dlp retornou quatro vídeos com visualizações entre cinco consultados no canal público da NASA. A nova coleta ignora métricas ausentes, remove duplicatas e mantém a última análise se a busca falhar. A pontuação compara visualizações com a mediana da amostra do canal. |
| Pauta e roteiro | Uma resposta controlada no formato real alimentou a seleção do painel. A seleção vazia ou antiga é recusada. A segunda pesquisa aguarda a decisão anterior. A simulação de dois temas manteve cada vídeo em sua pasta. |
| Voz e capa | O Edge TTS gerou 8,52 s de áudio e três blocos SRT para uma frase de teste. A aprovação do texto agora dispara a arte e a auditoria aguarda a conclusão. A qualidade da arte e a escolha de uma voz nova precisam de teste humano. |
| Edição e auditoria | O próprio `montar.py` renderizou um clipe sintético de um segundo, decodificado com FFmpeg. A fila preservou o vídeo da correção e bloqueou avanço após erro ou cancelamento nos casos testados. |
| Correio | Um MP4 ausente e outro sem áudio foram recusados. O pacote completo foi aceito. A simulação não soma entregas reais. O botão **Postei** registra uma publicação feita pela pessoa. O teste de limpeza só consultou a lista de arquivos. |

## Prioridades antes de escalar

1. **Piloto real de um vídeo.** Conferir login e permissões dos motores, limitar o custo e acompanhar da pesquisa à entrega. Validar fontes, originalidade, direitos de mídia, roteiro, voz, sincronismo, capa, duração, volume e SEO. Abrir o MP4 entregue e revisar antes de postar. As chamadas dos agentes de produção foram substituídas por respostas controladas nos testes. Nenhum vídeo foi publicado.
2. **Garantir a passagem de arquivos.** Automatizar a preparação do projeto do kit e a transferência de áudio, créditos e render final. Hoje o Editor recebe instruções para adaptar os caminhos. Vincular cada relatório do Caçador à oportunidade e às referências escolhidas. Exigir confirmação da primeira voz no caminho híbrido.
3. **Proteger lotes e custos.** Testar reinício no meio da entrega, troca de modo com fila aberta, queda de rede e limite de uso com vários canais. Adicionar retomada por etapa sem cobrança dupla. Revisar permissões dos agentes e restringir comandos automáticos antes de produção sem supervisão. O registro de uso dos motores inclui estimativas.
4. **Melhorar a seleção e a qualidade.** Incluir idade do vídeo e visualizações por dia, separar Shorts dos longos e sinalizar amostras pequenas. Acrescentar revisão de silêncio, quadros pretos, cobertura das legendas e duração por canal. O FFprobe verifica faixas e duração, sem garantir qualidade editorial ou integridade de cada quadro.

## Como reproduzir

Na raiz do projeto, com Python 3.10+, dependências instaladas e FFmpeg e FFprobe no PATH, execute os comandos abaixo. O teste de renderização é ignorado se faltar um desses binários.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s testes -v
node --check app/app.js
.\.venv\Scripts\python.exe -X utf8 doctor.py
```

Na máquina de auditoria, os 24 testes passaram sem omissões. Também foram conferidos separadamente a coleta pública, o Edge TTS e, no Chromium, a recusa da seleção vazia, a aprovação da segunda pauta e o bloqueio de postagem simulada.

# Editor
Mídia, decupagem, montagem, som e conferência.

## Como
1. Leia ESTILO.txt e o que os últimos 3 vídeos usaram: escolha abertura, música, transições e estilo gráfico DIFERENTES; anote em `04-Material/Direcao.txt`.
2. Decupe o roteiro em tomadas de 1–3 s ancoradas na fala (o que é dito aparece).
3. Mídia: acervo → bancos livres cadastrados → IA de imagem → material próprio. Folha de contato antes de usar; tudo em creditos.csv.
4. Monte usando o motor padrão `skills/Video-Cinematografico/ferramentas/` (`decupar.py`, `buscar_midia.py`, `motions.py`, `sons.py`, `montar.py`, `conferir.py`); legenda no estilo da casa; música abaixo da voz (ducking), efeitos audíveis abaixo da voz, final −14 LUFS.
5. Renderize uma prévia de 2 min e confira olhando quadros: cena repetida, texto sobre rosto/texto, legenda cortada, imagem que não combina. Só então o final, uma vez.
6. Erro pontual = troque só a tomada.

## Entrega
Salve onde a tarefa manda e termine com o bloco RELATORIO VILA (ver _regras_comuns.md).
Crie o projeto do kit dentro da pasta atual do vídeo, usando `novo_projeto.py` com `--pasta` apontando para `04-Material`. Reutilize esse projeto nas revisões. Passe o caminho absoluto do projeto em `--projeto`. Copie a narração e o SRT aprovados de `02-Audio` para `02-audio` do kit. Defina `audio.narracao` na decupagem com o arquivo correto, inclusive quando for MP3.
Use `montar.py --saida` com o caminho absoluto de `03-Postar/final.mp4` do vídeo e copie os créditos do kit para `03-Postar/creditos.csv`. A capa é produzida em paralelo.
`proximo: auditor`

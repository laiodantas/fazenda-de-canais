# Guia 01 — Cola de comandos (fluxo completo)

Rode tudo a partir da pasta do kit. `P` = nome ou pasta do projeto.

```
# 0. ambiente
python ferramentas/ambiente.py

# 1. projeto
python ferramentas/novo_projeto.py "Título" --idioma pt-BR --minutos 10 --nicho "história antiga com base científica"

# 2. referências (opcional)
python ferramentas/analisar_motions.py <pasta|arquivos|links> --projeto P --nome meu_estilo
#    -> abrir 00-referencias/analise/folha_*.png e transicoes_*.png e preencher notas_da_ia

# 3. roteiro (escrever 01-roteiro/roteiro.md) e conferir
python ferramentas/roteiro.py checar --projeto P
#    -> APROVAÇÃO da pessoa
python ferramentas/roteiro.py extrair --projeto P

# 4. voz
python ferramentas/gerar_audio.py vozes --provedor edge --idioma pt-BR
python ferramentas/gerar_audio.py amostra --provedor edge --voz pt-BR-AntonioNeural --projeto P
python ferramentas/gerar_audio.py gerar --projeto P --provedor edge --voz pt-BR-AntonioNeural --velocidade -5
python ferramentas/transcrever.py --projeto P

# 5. decupagem (depois preencher busca/tipo em 04-montagem/decupagem.json)
python ferramentas/decupar.py --projeto P

# 6. mídia, motions e sons
python ferramentas/buscar_midia.py lote --projeto P
python ferramentas/buscar_midia.py baixar --projeto P --candidatos <nome> --escolha N --tomada ID
python ferramentas/baixar_trecho.py buscar "termo"            # YouTube Creative Commons
python ferramentas/baixar_trecho.py trecho <URL> --inicio 1:10 --fim 1:18 --projeto P --tomada ID
python ferramentas/motions.py lote --projeto P
python ferramentas/motions.py galeria --projeto P
python ferramentas/sons.py kit --projeto P
python ferramentas/sons.py drone --projeto P --dur 600 --clima sombrio

# 7. conferir, prévia e final
python ferramentas/conferir.py antes --projeto P
python ferramentas/montar.py --projeto P --previa
python ferramentas/conferir.py depois --projeto P --video <...>_previa.mp4
python ferramentas/montar.py --projeto P
python ferramentas/conferir.py depois --projeto P

# 8. entrega
python ferramentas/creditos.py --projeto P
python ferramentas/limpar.py --projeto P            # mostra; com --sim apaga os temporários
```

Presets de motion: titulo, capitulo, data, citacao, destaque, linha_tempo, numero, legenda.
Transições: corte, dissolver, preto, branco, luz, chicote_esq, chicote_dir, zoom, desfoque, cinza, radial, cortina.
Movimentos: push_in, push_leve, pull_out, pan_dir, pan_esq, tilt_cima, tilt_baixo, nenhum, auto.
Grades: neutro, cinematico, frio, quente, epico, antigo, dessaturado, pb, nenhum.

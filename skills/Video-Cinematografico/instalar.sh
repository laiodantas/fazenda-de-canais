#!/usr/bin/env bash
# Instala as bibliotecas Python do kit (rode dentro da pasta do kit).
set -e
echo "== Kit Vídeo Cinematográfico: instalação =="
PY=$(command -v python3 || command -v python)
command -v ffmpeg >/dev/null || echo "FFmpeg não encontrado: Mac -> brew install ffmpeg | Linux -> sudo apt install ffmpeg"
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r requirements.txt
[ -f config/.env ] || { cp config/.env.exemplo config/.env; echo "Criado config/.env (preencha só as chaves que tiver)."; }
"$PY" ferramentas/ambiente.py

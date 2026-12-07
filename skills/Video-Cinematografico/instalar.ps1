# Instala as bibliotecas Python do kit (rode dentro da pasta do kit).
Write-Host "== Kit Video Cinematografico: instalacao ==" -ForegroundColor Cyan
$py = (Get-Command python -ErrorAction SilentlyContinue)
if (-not $py) { Write-Host "Python nao encontrado. Rode: winget install Python.Python.3.12 e abra um terminal novo." -ForegroundColor Red; exit 1 }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { Write-Host "FFmpeg nao encontrado. Rode: winget install Gyan.FFmpeg e abra um terminal novo." -ForegroundColor Yellow }
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path "config\.env")) { Copy-Item "config\.env.exemplo" "config\.env"; Write-Host "Criado config\.env (preencha so as chaves que tiver)." }
python ferramentas\ambiente.py

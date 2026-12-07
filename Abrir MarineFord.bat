@echo off
setlocal
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"

echo ==================================================
echo   MARINEFORD - QG de Canais Dark
echo ==================================================

python --version >nul 2>&1
if errorlevel 1 (
  echo [ERRO] Python nao encontrado no PATH.
  pause
  exit /b 1
)

where opencode >nul 2>&1 && (echo [OK] OpenCode CLI encontrado) || (echo [AVISO] OpenCode CLI nao encontrado no PATH)
where codex >nul 2>&1 && (echo [OK] Codex CLI encontrado) || (echo [AVISO] Codex CLI nao encontrado no PATH)
where ffmpeg >nul 2>&1 && (echo [OK] FFmpeg encontrado) || (echo [AVISO] FFmpeg nao encontrado no PATH)

echo.
echo Iniciando servidor local em http://127.0.0.1:4790 ...
python vila.py
pause

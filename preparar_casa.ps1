# preparar_casa.ps1
# Cria a estrutura base da Vila dos Canais no PC de casa.
# Nao sobrescreve arquivos existentes.
# Uso: clique com o botao direito > "Executar com PowerShell" ou:
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\preparar_casa.ps1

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

# .env externo recomendado (fora do repositorio para evitar vazamento e acesso por CLIs)
$envExemplo = Join-Path $raiz ".env.example"
$envExternoDir = Join-Path $env:APPDATA "VilaDeCanais"
$envExterno = Join-Path $envExternoDir ".env"
New-Item -ItemType Directory -Force -Path $envExternoDir | Out-Null
if ((-not (Test-Path $envExterno)) -and (Test-Path $envExemplo)) {
    Copy-Item $envExemplo $envExterno
    Write-Host "  .env externo criado em $envExterno - preencha com suas chaves." -ForegroundColor Yellow
} else {
    Write-Host "  .env externo mantido: $envExterno"
}

Write-Host ""
Write-Host "Estrutura pronta." -ForegroundColor Green
Write-Host "Proximos passos:"
Write-Host "  1) python -m venv .venv"
Write-Host "  2) .\.venv\Scripts\Activate.ps1"
Write-Host "  3) python -m pip install --upgrade pip"
Write-Host "  4) python -m pip install -r requirements.txt"
Write-Host "  5) python doctor.py"
Write-Host "  6) python vila.py"

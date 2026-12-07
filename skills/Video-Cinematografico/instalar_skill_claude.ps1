# Registra a skill no Claude Code do seu usuario (para usar de qualquer pasta).
$kit = (Resolve-Path ".").Path
$dest = Join-Path $env:USERPROFILE ".claude\skills\video-cinematografico"
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item ".claude\skills\video-cinematografico\SKILL.md" $dest -Force
Set-Content -Path (Join-Path $dest "kit_path.txt") -Value $kit -Encoding utf8
Write-Host "Skill instalada em $dest (aponta para o kit em $kit). Reabra o Claude Code."

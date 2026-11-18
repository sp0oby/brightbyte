# Brightbyte launcher — loads your key from .env and runs the studio.
#
# Everyday use: double-click "Brightbyte Studio.bat" (same as  .\run.ps1 studio)
#
# Command-line extras (the Studio does all of these with buttons):
#   .\run.ps1 studio                -> open Brightbyte Studio at http://127.0.0.1:8787
#   .\run.ps1 coloring 40           -> make a 40-page coloring book
#   .\run.ps1 picture               -> write 3 picture-book concepts (then pick one in the Studio)
#
# Your Anthropic key lives in .env (never typed again, never committed). Create it once:
#   copy .env.example .env    then paste your key into it.

param([string]$target = "studio", [string]$arg2 = "")

if (-not (Test-Path ".env")) {
  Write-Host "No .env file found. Run:  copy .env.example .env   then paste your key into it." -ForegroundColor Yellow
  exit 1
}

Get-Content ".env" | Where-Object { $_ -match '^\s*[^#].*=' } | ForEach-Object {
  $name, $value = $_ -split '=', 2
  [Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim().Trim('"'), "Process")
}

if (-not $env:ANTHROPIC_API_KEY -or $env:ANTHROPIC_API_KEY -like "*xxxx*") {
  Write-Host "ANTHROPIC_API_KEY is missing or still a placeholder in .env." -ForegroundColor Yellow; exit 1
}

$py = ".\.venv\Scripts\python.exe"
Write-Host "Brightbyte: $target" -ForegroundColor Cyan
switch ($target) {
  "studio"   { Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile -Command "Start-Sleep 2; Start-Process http://127.0.0.1:8787"'
               & $py studio_server.py }
  "coloring" { if ($arg2) { & $py book_team.py coloring $arg2 } else { & $py book_team.py coloring } }
  "picture"  { & $py book_team.py picture }
  default    { Write-Host "Unknown option '$target'. Use: studio | coloring [pages] | picture" -ForegroundColor Yellow }
}

# Builds a slim standalone Windows executable: dist\GTA 6 100.exe
$ErrorActionPreference = "Stop"

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --windowed `
  --name "GTA 6 100" `
  --icon "gta6_100.ico" `
  --add-data "gta6_database.json;." `
  --add-data "gta6_100.ico;." `
  --add-data "leonida_map.png;." `
  --collect-data customtkinter `
  --exclude-module numpy `
  --exclude-module psutil `
  --exclude-module scipy `
  --exclude-module matplotlib `
  --exclude-module pandas `
  --exclude-module pytest `
  --exclude-module unittest `
  app.py

Write-Host "`nBuild complete: dist\GTA 6 100.exe" -ForegroundColor Green

$ErrorActionPreference = "Stop"

# Force working directory to this script's folder (docgen/)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

# Ensure folders exist
New-Item -ItemType Directory -Force -Path build | Out-Null
New-Item -ItemType Directory -Force -Path dist  | Out-Null

# Build exe (NO --clean)
python -m PyInstaller `
  --noconfirm `
  --onefile `
  --windowed `
  --clean `
  --exclude-module IPython `
  --exclude-module jedi `
  --exclude-module parso `
  --exclude-module pygments `
  --exclude-module zmq `
  --name "TS_Swap_Generator" `
  --workpath build `
  --distpath dist2 `
  --add-data "templates_assets;templates_assets" `
  helpers\gui_tk.py

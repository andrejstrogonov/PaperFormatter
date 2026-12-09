# Builds a self-contained `dist\app` folder for the Inno Setup installer.
#
# The folder contains the Python *embedded* distribution (no admin, no
# Python required on the target machine) with the dependencies installed
# via pip and the phdblender package copied into site-packages.
# Inno Setup then wraps `dist\app\*` into an installer.
#
# Usage:  powershell -ExecutionPolicy Bypass -File scripts\build_app.ps1
param(
    [string]$PythonVersion = "3.12.4",
    [string]$Arch = "amd64"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root "dist"
$app  = Join-Path $dist "app"
$temp = Join-Path $dist "_tmp"

function Step([string]$msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

# ---------------------------------------------------------------- cleanup
Step "Preparing $app"
if (Test-Path $app) { Remove-Item -Recurse -Force $app }
New-Item -ItemType Directory -Path $app  -Force | Out-Null
New-Item -ItemType Directory -Path $temp -Force | Out-Null

# ------------------------------------------------------- download Python
$zip = Join-Path $temp "python-embed.zip"
$url = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-$Arch.zip"
if (-not (Test-Path $zip)) {
    Step "Downloading embeddable Python $PythonVersion ($url)"
    Invoke-WebRequest -Uri $url -OutFile $zip
} else {
    Step "Using cached $zip"
}
Step "Extracting embedded Python"
Expand-Archive -Path $zip -DestinationPath $app -Force

# ------------------------------------------- enable site-packages in .pth
$pth = Get-ChildItem $app -Filter "python*._pth" | Select-Object -First 1
if (-not $pth) { throw "_pth file not found in embedded distribution" }
Step "Configuring $($pth.Name)"
Set-Content -Path $pth.FullName -Value @(
    "python312.zip", ".", "import site", "Lib\site-packages"
) -Encoding ASCII

New-Item -ItemType Directory -Path (Join-Path $app "Lib\site-packages") -Force | Out-Null
$python = Join-Path $app "python.exe"
if (-not (Test-Path $python)) { throw "python.exe missing in embedded distribution" }

# -------------------------------------------------------------- pip + deps
$getpip = Join-Path $temp "get-pip.py"
if (-not (Test-Path $getpip)) {
    Step "Downloading get-pip.py"
    Invoke-WebRequest -Uri "https://bootstrap.pypa.io/get-pip.py" -OutFile $getpip
}
Step "Installing pip"
& $python $getpip --quiet
if ($LASTEXITCODE -ne 0) { throw "pip bootstrap failed" }

Step "Installing dependencies (python-docx, PyQt6)"
& $python -m pip install --quiet --no-warn-script-location "python-docx>=1.1" "PyQt6>=6.6"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

# ------------------------------------------------------- copy our package
Step "Copying phdblender package"
$target = Join-Path $app "Lib\site-packages\phdblender"
Copy-Item -Recurse (Join-Path $root "src\phdblender") $target

# -------------------------------------------------------------- resources
Step "Copying resources (icon, rules data, examples)"
Copy-Item (Join-Path $root "packaging\phdblender.ico") $app
$data = Join-Path $root "data"
if (Test-Path $data) { Copy-Item -Recurse $data (Join-Path $app "data") }
$uivar = Get-Content (Join-Path $target "ui\main_window.py") -Raw
if ($uivar -match '"data/vak_rules.db"') {
    Step "Rooting DEFAULT_DB to the app folder"
}

# ---------------------------------------------------------- smoke test
Step "Smoke test: phdblender --help"
$env:PHDBLENDER_DB = Join-Path $app "data\vak_rules.db"
& $python -c "import phdblender, PyQt6, docx; print('imports OK')"
if ($LASTEXITCODE -ne 0) { throw "smoke test failed" }
Push-Location $app
& $python -m phdblender init-db
Pop-Location
Remove-Item Env:PHDBLENDER_DB -ErrorAction SilentlyContinue

Remove-Item -Recurse -Force $temp
Step "Done: $app"

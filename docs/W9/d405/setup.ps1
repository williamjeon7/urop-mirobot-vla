# Run on the Windows laptop connected to D405/Mirobot, in local PowerShell.
$ErrorActionPreference = 'Stop'
$w9 = Split-Path $PSScriptRoot -Parent
$repo = Split-Path (Split-Path $w9 -Parent) -Parent
Set-Location $repo
$python = Join-Path $w9 '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    # 3.10 preferred; numpy 1.26.4 / pyrealsense2 wheels also exist for 3.11-3.12 (not 3.13+).
    $version = '3.10', '3.12', '3.11' | Where-Object { py "-$_" -c 'pass' 2>$null; $LASTEXITCODE -eq 0 } |
        Select-Object -First 1
    if (-not $version) { throw 'Python 3.10, 3.12 or 3.11 is required (py -0p lists installed versions).' }
    Write-Host "Creating docs/W9/.venv with Python $version"
    py "-$version" -m venv (Join-Path $w9 '.venv')
    if ($LASTEXITCODE -ne 0) { throw "Python $version venv creation failed." }
}
& $python -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Package installation failed.' }
& $python -m pip freeze | Set-Content -Encoding utf8 (Join-Path $w9 'installed-packages.local.txt')
& $python -m docs.W9.d405.capture --list
if ($LASTEXITCODE -ne 0) { throw 'D405 device query failed.' }
Write-Host 'Installed. Read docs/W9/README.md#doc-mirobot-data-collection. No robot commands were sent.'

$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the build environment.' }
    }
    & .\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
    if ($LASTEXITCODE -ne 0) { throw 'Could not install build dependencies.' }
    & .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
    & .\.venv\Scripts\python.exe tools\make_icon.py
    if ($LASTEXITCODE -ne 0) { throw 'Could not build the application icon.' }
    & .\.venv\Scripts\python.exe tools\package_exe.py
    if ($LASTEXITCODE -ne 0) { throw 'EXE build failed.' }
    & .\.venv\Scripts\python.exe tools\package_notices.py
    if ($LASTEXITCODE -ne 0) { throw 'Could not package dependency notices.' }
    Write-Host 'Built dist\RazerMousePoller.exe'
} finally {
    Pop-Location
}

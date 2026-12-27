param(
    [switch]$SkipAppBuild,
    [string]$MakeNsis
)

$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (-not $MakeNsis) {
        $compiler = Get-Command makensis.exe -ErrorAction SilentlyContinue
        if ($compiler) { $MakeNsis = $compiler.Source }
        else {
            $candidates = @(
                "${env:ProgramFiles(x86)}\NSIS\makensis.exe",
                "$env:ProgramFiles\NSIS\makensis.exe"
            )
            $candidates += @(Get-ChildItem 'build\toolchain\nsis-*\makensis.exe' -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -ExpandProperty FullName)
            $MakeNsis = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        }
    }
    if (-not $MakeNsis -or -not (Test-Path -LiteralPath $MakeNsis)) {
        throw 'Install NSIS 3 from https://nsis.sourceforge.io/Download/ or pass -MakeNsis C:\path\to\makensis.exe.'
    }
    $MakeNsis = (Resolve-Path -LiteralPath $MakeNsis).Path
    if (-not $SkipAppBuild) { & .\build.ps1 }
    if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
        throw 'Run build.ps1 first to create the Python build environment.'
    }
    & .\.venv\Scripts\python.exe tools\package_installer.py --makensis $MakeNsis
    if ($LASTEXITCODE -ne 0) { throw 'NSIS installer build failed.' }
} finally {
    Pop-Location
}

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Test-Path 'tools\jadx\bin\jadx.bat')) { & (Join-Path $Root 'setup_windows.ps1') }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Python 3.11+ is required. Install from https://www.python.org/downloads/windows/'
}

py -3 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Could not create Python virtual environment.' }
$Python = Join-Path $Root '.venv\Scripts\python.exe'
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
& $Python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }

if (Test-Path 'build') { Remove-Item 'build' -Recurse -Force }
if (Test-Path 'dist\ApkCodeWorkbench') { Remove-Item 'dist\ApkCodeWorkbench' -Recurse -Force }
& (Join-Path $Root '.venv\Scripts\pyinstaller.exe') --noconfirm --clean --onedir --windowed --name ApkCodeWorkbench --paths src src\main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }

$BundledTools = Join-Path $Root 'dist\ApkCodeWorkbench\tools'
New-Item -ItemType Directory -Force -Path $BundledTools | Out-Null
Copy-Item -Path 'tools\jadx' -Destination (Join-Path $BundledTools 'jadx') -Recurse -Force
Copy-Item -Path 'THIRD_PARTY_NOTICES.md' -Destination 'dist\ApkCodeWorkbench\THIRD_PARTY_NOTICES.md' -Force

$Exe = Join-Path $Root 'dist\ApkCodeWorkbench\ApkCodeWorkbench.exe'
if (-not (Test-Path $Exe)) { throw 'Expected application executable was not generated.' }
& $Exe --self-test
if ($LASTEXITCODE -ne 0) { throw 'Packaged application self-test failed. Inspect self-test-result.json.' }

$Javac = Get-Command javac -ErrorAction SilentlyContinue
if ($Javac) {
    $FixtureOutput = Join-Path $Root 'build\smoke-fixture'
    $FixtureDecompile = Join-Path $Root 'build\smoke-decompiled'
    New-Item -ItemType Directory -Force -Path $FixtureOutput | Out-Null
    & javac -d $FixtureOutput 'tests\fixtures\SmokeFixture.java'
    if ($LASTEXITCODE -ne 0) { throw 'Could not compile Java smoke fixture.' }
    $FixtureClass = Join-Path $FixtureOutput 'com\example\apkworkbench\SmokeFixture.class'
    & $Exe --decompile-smoke-test $FixtureClass $FixtureDecompile
    if ($LASTEXITCODE -ne 0) { throw 'Packaged decompilation smoke test failed.' }
} else {
    Write-Warning 'JDK javac not found; skipped class-file round-trip smoke test.'
}

Write-Host 'Windows app build and bundled JADX smoke tests passed.' -ForegroundColor Green
Write-Host "Executable: $Exe" -ForegroundColor Cyan

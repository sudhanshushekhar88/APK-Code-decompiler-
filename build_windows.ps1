$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (-not (Test-Path 'tools\jadx\bin\jadx.bat')) { & (Join-Path $Root 'setup_windows.ps1') }
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw 'Python 3.12 (64-bit) is required and must be available as the python command. Install from https://www.python.org/downloads/windows/'
}
$PythonVersion = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
$VersionParts = $PythonVersion.Trim() -split '\.'
if ([int]$VersionParts[0] -ne 3 -or [int]$VersionParts[1] -ne 12) {
    throw "This build is pinned to Python 3.12 because the PySide6/PyInstaller toolchain is validated on that version. Detected Python $PythonVersion. Put Python 3.12 first on PATH."
}

# Use the exact Python selected on PATH. Do not use the Windows 'py -3'
# launcher here: it can select a different interpreter than Actions setup-python.
& python -m venv .venv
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
# The EXE is a GUI-subsystem process. Start-Process -Wait is required so
# PowerShell does not check the report before the child process exits.
$SelfTestProcess = Start-Process -FilePath $Exe -ArgumentList @('--self-test') -Wait -PassThru
if ($SelfTestProcess.ExitCode -ne 0) {
    throw "Packaged application self-test exited with code $($SelfTestProcess.ExitCode)."
}
$SelfTestReport = Join-Path (Split-Path $Exe -Parent) 'self-test-result.json'
if (-not (Test-Path $SelfTestReport)) { throw 'Packaged application self-test did not create self-test-result.json.' }
$SelfTest = Get-Content $SelfTestReport -Raw | ConvertFrom-Json
if (-not $SelfTest.ok) { throw "Packaged application self-test failed: $($SelfTest.message)" }

$Javac = Get-Command javac -ErrorAction SilentlyContinue
if ($Javac) {
    $FixtureOutput = Join-Path $Root 'build\smoke-fixture'
    $FixtureDecompile = Join-Path $Root 'build\smoke-decompiled'
    New-Item -ItemType Directory -Force -Path $FixtureOutput | Out-Null
    & javac -d $FixtureOutput 'tests\fixtures\SmokeFixture.java'
    if ($LASTEXITCODE -ne 0) { throw 'Could not compile Java smoke fixture.' }
    $FixtureClass = Join-Path $FixtureOutput 'com\example\apkworkbench\SmokeFixture.class'
    $DecompileArguments = @(
        '--decompile-smoke-test',
        ('"{0}"' -f $FixtureClass),
        ('"{0}"' -f $FixtureDecompile)
    )
    $DecompileProcess = Start-Process -FilePath $Exe -ArgumentList $DecompileArguments -Wait -PassThru
    if ($DecompileProcess.ExitCode -ne 0) {
        throw "Packaged decompilation smoke test exited with code $($DecompileProcess.ExitCode)."
    }
    $DecompileReport = Join-Path (Split-Path $Exe -Parent) 'decompile-smoke-test-result.json'
    if (-not (Test-Path $DecompileReport)) { throw 'Decompilation smoke test did not create its report.' }
    $Decompile = Get-Content $DecompileReport -Raw | ConvertFrom-Json
    if (-not $Decompile.ok) { throw "Packaged decompilation smoke test failed: $($Decompile.message)" }
} else {
    throw 'JDK javac is required for the decompilation smoke test but was not found on PATH.'
}

Write-Host 'Windows app build and bundled JADX smoke tests passed.' -ForegroundColor Green
Write-Host "Executable: $Exe" -ForegroundColor Cyan

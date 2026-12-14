# Downloads official JADX release assets and verifies their SHA-256 checksums.
$ErrorActionPreference = 'Stop'
$Version = '1.5.7'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ToolsDir = Join-Path $Root 'tools'
$JadxDir = Join-Path $ToolsDir 'jadx'
$DownloadDir = Join-Path $ToolsDir 'downloads'
$CliZip = Join-Path $DownloadDir "jadx-$Version.zip"
$GuiJreZip = Join-Path $DownloadDir "jadx-gui-$Version-with-jre-win.zip"
$CliExtract = Join-Path $DownloadDir 'cli'
$GuiExtract = Join-Path $DownloadDir 'gui'

$CliSha256 = '1755e4242ade71a077438723689f404079592ec7764a3a0572f98fef94ebcbf3'
$GuiJreSha256 = 'feb4da024d3555b6f03cb03001352f87593b0b4f45e55ae4df939e558c6ffb63'
$CliUrl = "https://github.com/skylot/jadx/releases/download/v$Version/jadx-$Version.zip"
$GuiJreUrl = "https://github.com/skylot/jadx/releases/download/v$Version/jadx-gui-$Version-with-jre-win.zip"

New-Item -ItemType Directory -Force -Path $DownloadDir | Out-Null
Write-Host "Downloading official JADX $Version CLI…" -ForegroundColor Cyan
Invoke-WebRequest -Uri $CliUrl -OutFile $CliZip
$ActualCliHash = (Get-FileHash -Path $CliZip -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ActualCliHash -ne $CliSha256) { throw "JADX CLI SHA-256 mismatch: $ActualCliHash" }

Write-Host "Downloading official JADX $Version Windows GUI + bundled JRE…" -ForegroundColor Cyan
Invoke-WebRequest -Uri $GuiJreUrl -OutFile $GuiJreZip
$ActualGuiHash = (Get-FileHash -Path $GuiJreZip -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ActualGuiHash -ne $GuiJreSha256) { throw "JADX GUI/JRE SHA-256 mismatch: $ActualGuiHash" }

foreach ($folder in @($CliExtract, $GuiExtract)) {
    if (Test-Path $folder) { Remove-Item $folder -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
}
Expand-Archive -Path $CliZip -DestinationPath $CliExtract -Force
Expand-Archive -Path $GuiJreZip -DestinationPath $GuiExtract -Force

$CliLauncher = Get-ChildItem -Path $CliExtract -Filter 'jadx.bat' -File -Recurse | Select-Object -First 1
$GuiExecutable = Get-ChildItem -Path $GuiExtract -Filter 'jadx-gui-*.exe' -File -Recurse | Select-Object -First 1
$BundledJava = Get-ChildItem -Path $GuiExtract -Filter 'java.exe' -File -Recurse | Where-Object { $_.Directory.Name -eq 'bin' } | Select-Object -First 1
if (-not $CliLauncher) { throw 'Official CLI archive is missing bin\jadx.bat.' }
if (-not $GuiExecutable) { throw 'Official Windows GUI/JRE archive is missing jadx-gui-<version>.exe.' }
if (-not $BundledJava) { throw 'Official Windows GUI/JRE archive is missing a bundled Java runtime.' }

$CliRoot = $CliLauncher.Directory.Parent.FullName
$JreRoot = $BundledJava.Directory.Parent.FullName
if (Test-Path $JadxDir) { Remove-Item $JadxDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $JadxDir | Out-Null
Copy-Item -Path (Join-Path $CliRoot '*') -Destination $JadxDir -Recurse -Force
Copy-Item -Path $JreRoot -Destination (Join-Path $JadxDir 'jre') -Recurse -Force

# Keep the entire Windows GUI bundle together. Its EXE can depend on
# adjacent app/runtime directories, so copying the launcher alone is unsafe.
$GuiRuntimeDir = Join-Path $JadxDir 'gui-runtime'
New-Item -ItemType Directory -Force -Path $GuiRuntimeDir | Out-Null
Copy-Item -Path (Join-Path $GuiExtract '*') -Destination $GuiRuntimeDir -Recurse -Force

foreach ($notice in @('LICENSE', 'README.md')) {
    $found = Get-ChildItem -Path $GuiExtract -Filter $notice -File -Recurse | Select-Object -First 1
    if ($found -and -not (Test-Path (Join-Path $JadxDir $notice))) {
        Copy-Item $found.FullName (Join-Path $JadxDir $notice) -Force
    }
}
Remove-Item $CliExtract, $GuiExtract -Recurse -Force

if (-not (Test-Path (Join-Path $JadxDir 'bin\jadx.bat'))) { throw 'JADX CLI install verification failed.' }
if (-not (Test-Path (Join-Path $JadxDir 'jre\bin\java.exe'))) { throw 'Bundled Java verification failed.' }
$InstalledGui = Get-ChildItem (Join-Path $JadxDir 'gui-runtime') -Filter 'jadx-gui-*.exe' -File -Recurse | Select-Object -First 1
if (-not $InstalledGui) { throw 'JADX GUI install verification failed.' }
Write-Host "JADX $Version CLI + complete GUI bundle + CLI Java runtime installed; archive checksums verified." -ForegroundColor Green

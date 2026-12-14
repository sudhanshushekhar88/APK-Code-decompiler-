# APK Code Workbench

Windows x64 desktop APK decompilation workbench based on the official JADX engine. The application UI is built with PySide6; JADX CLI, GUI and bundled JRE are downloaded from the official JADX v1.5.7 releases and verified by SHA-256 during setup.

## Quick start (Windows 10/11 x64)

Prerequisites: **Python 3.12 (64-bit)**, PowerShell and internet access for setup. Python 3.12 is selected explicitly because the pinned PySide6 6.10.1 build is validated against it. Ensure the python command on PATH resolves to Python 3.12; the build script checks this.

    Set-ExecutionPolicy -Scope Process Bypass
    python --version
    .\setup_windows.ps1
    .\build_windows.ps1

Output: dist\ApkCodeWorkbench\ApkCodeWorkbench.exe. Distribute the entire dist\ApkCodeWorkbench directory, not the EXE alone.

## Modules

- src/main.py: application entry point and CI smoke-test modes.
- src/apk_workbench/ui/: Qt desktop interface.
- src/apk_workbench/workers/: background decompilation worker.
- src/apk_workbench/services/: JADX process/runtime integration.
- setup_windows.ps1: downloads and verifies official upstream JADX release assets.
- build_windows.ps1: creates the packaged Windows executable and performs runtime tests.
- .github/workflows/windows-build.yml: Windows build, tests and downloadable artifact.

See ARCHITECTURE.md for the complete solution hierarchy. The front-end is MIT-licensed; JADX is Apache-2.0 and separately attributed in THIRD_PARTY_NOTICES.md.

This version decompiles and browses reconstructed source/resources. It does not yet edit Smali/resources or rebuild/sign modified APKs. Use only on APKs you own or are authorised to analyse.

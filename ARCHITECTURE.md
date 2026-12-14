# APK Code Workbench — Architecture

## Runtime architecture

```text
┌────────────────────────────────────────────────────────────────┐
│                       PySide6 Desktop UI                        │
│ MainWindow · File selection · Decompilation options · Preview   │
└───────────────────────────────┬────────────────────────────────┘
                                │ Qt signals / slots
┌───────────────────────────────▼────────────────────────────────┐
│                       DecompileWorker                           │
│               QThread · background process + log                │
└───────────────────────────────┬────────────────────────────────┘
                                │ service API
┌───────────────────────────────▼────────────────────────────────┐
│                         JadxService                              │
│ Runtime discovery · CLI invocation · GUI launch · health checks  │
└───────────────────────────────┬────────────────────────────────┘
                                │ subprocess
┌───────────────────────────────▼────────────────────────────────┐
│               Official JADX 1.5.7 Windows distribution           │
│             CLI scripts + libraries + GUI + bundled JRE         │
└───────────────────────────────┬────────────────────────────────┘
                                │
┌───────────────────────────────▼────────────────────────────────┐
│                          Output workspace                        │
│ Java-like sources · decoded Android resources · manifest         │
└────────────────────────────────────────────────────────────────┘
```

## Solution tree

```text
APK-Code-decompiler-/
├── .github/workflows/windows-build.yml
├── src/
│   ├── main.py
│   └── apk_workbench/
│       ├── __init__.py
│       ├── config.py
│       ├── services/
│       │   ├── __init__.py
│       │   └── jadx_service.py
│       ├── workers/
│       │   ├── __init__.py
│       │   └── decompile_worker.py
│       └── ui/
│           ├── __init__.py
│           └── main_window.py
├── tests/
│   ├── test_jadx_service.py
│   └── fixtures/SmokeFixture.java
├── setup_windows.ps1
├── build_windows.ps1
├── launch_dev.bat
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
├── TEST_REPORT.md
├── THIRD_PARTY_NOTICES.md
├── LICENSE
├── .gitattributes
└── .gitignore
```

## Responsibilities

- `main.py`: starts Qt or CI self-test modes.
- `config.py`: app identity, application root and per-user workspace.
- `services/jadx_service.py`: runtime discovery, CLI execution, GUI launch and health checks.
- `workers/decompile_worker.py`: runs decompilation away from the UI thread and streams logs.
- `ui/main_window.py`: input/output selection, options, project tree, preview and logs.
- `setup_windows.ps1`: downloads official upstream archives and validates SHA-256.
- `build_windows.ps1`: packages the executable and bundled tool runtime, then runs smoke tests.
- `windows-build.yml`: Windows build, functional checks and artifact upload.

## Limitations

JADX reconstructs Java-like code and cannot guarantee recovery of original source/comments/identifiers. This release browses and exports reconstructed source/resources. It does not edit Smali/resources or rebuild and sign modified APKs.

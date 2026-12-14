from __future__ import annotations

import sys
from pathlib import Path

APP_NAME = "APK Code Workbench"
APP_VERSION = "1.0.0"
JADX_VERSION = "1.5.7"


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def user_workspace() -> Path:
    from os import environ

    base = Path(environ.get("LOCALAPPDATA", Path.home()))
    return base / APP_NAME.replace(" ", "") / "workspace"

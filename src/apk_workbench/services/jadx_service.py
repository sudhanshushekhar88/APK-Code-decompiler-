from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from apk_workbench.config import JADX_VERSION, app_root


@dataclass(frozen=True)
class ToolStatus:
    installed: bool
    root: Path | None
    cli: Path | None
    gui: Path | None
    message: str


class JadxService:
    """Discovers and invokes the official JADX distribution bundled with the app."""

    def __init__(self, root: Path | None = None):
        self._app_root = root or app_root()

    def discover_root(self) -> Path | None:
        candidates = [
            self._app_root / "tools" / "jadx",
            self._app_root / "_internal" / "tools" / "jadx",
            self._app_root / "jadx",
        ]
        for candidate in candidates:
            if self._has_bin(candidate):
                return candidate
        tools = self._app_root / "tools"
        if tools.exists():
            for launcher in tools.glob("**/bin/jadx.bat"):
                return launcher.parent.parent
        return None

    @staticmethod
    def _has_bin(root: Path) -> bool:
        bin_dir = root / "bin"
        return any((bin_dir / name).is_file() for name in (
            "jadx.bat", "jadx", "jadx-gui.exe", "jadx-gui.bat"
        ))

    def cli_path(self) -> Path | None:
        root = self.discover_root()
        if root is None:
            return None
        names = ("jadx.bat", "jadx.cmd", "jadx.exe", "jadx") if os.name == "nt" else ("jadx", "jadx.bat")
        for name in names:
            path = root / "bin" / name
            if path.is_file():
                return path
        return None

    def gui_path(self) -> Path | None:
        root = self.discover_root()
        if root is None:
            return None
        names = ("jadx-gui.exe", "jadx-gui.bat", "jadx-gui") if os.name == "nt" else ("jadx-gui", "jadx-gui.bat")
        for name in names:
            path = root / "bin" / name
            if path.is_file():
                return path
        if os.name == "nt":
            # The official Windows GUI distribution is a self-contained bundle.
            # Search recursively but launch it from its own folder so adjacent
            # app/runtime libraries stay discoverable by the native launcher.
            for search_root in (root / "gui-runtime", root):
                if not search_root.exists():
                    continue
                matches = sorted(search_root.rglob("jadx-gui-*.exe"))
                if matches:
                    return matches[0]
                matches = sorted(search_root.rglob("jadx-gui.exe"))
                if matches:
                    return matches[0]
        return None

    def status(self) -> ToolStatus:
        root = self.discover_root()
        cli = self.cli_path()
        gui = self.gui_path()
        ready = root is not None and cli is not None and gui is not None
        msg = f"JADX runtime found ({JADX_VERSION})" if ready else (
            "JADX runtime not found. Run setup_windows.ps1 or place the official bundle in tools\\jadx."
        )
        return ToolStatus(ready, root, cli, gui, msg)

    def _runtime_environment(self) -> dict[str, str]:
        env = os.environ.copy()
        root = self.discover_root()
        if root is not None:
            bundled_jre = root / "jre"
            java_exe = bundled_jre / "bin" / ("java.exe" if os.name == "nt" else "java")
            if java_exe.is_file():
                env["JAVA_HOME"] = str(bundled_jre)
                env["PATH"] = str(java_exe.parent) + os.pathsep + env.get("PATH", "")
        return env

    @staticmethod
    def _command(executable: Path, args: list[str]) -> tuple[str | list[str], bool]:
        argv = [str(executable), *[str(arg) for arg in args]]
        if os.name == "nt" and executable.suffix.lower() in {".bat", ".cmd"}:
            # Let Python invoke cmd.exe for batch files. Wrapping the entire
            # list2cmdline result in another quote pair makes cmd treat the
            # script path plus arguments as one executable name.
            return subprocess.list2cmdline(argv), True
        return argv, False

    def popen_cli(self, args: list[str], *, cwd: Path | None = None) -> subprocess.Popen:
        cli = self.cli_path()
        if cli is None:
            raise FileNotFoundError("JADX CLI was not found. Run setup_windows.ps1 first.")
        command, use_shell = self._command(cli, args)
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        return subprocess.Popen(
            command,
            cwd=str(cwd or cli.parent),
            shell=use_shell,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=creationflags,
            env=self._runtime_environment(),
        )

    def run_cli(
        self, args: list[str], *, cwd: Path | None = None, timeout: int | None = None
    ) -> subprocess.CompletedProcess[str]:
        cli = self.cli_path()
        if cli is None:
            raise FileNotFoundError("JADX CLI was not found. Run setup_windows.ps1 first.")
        command, use_shell = self._command(cli, args)
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        return subprocess.run(
            command,
            cwd=str(cwd or cli.parent),
            shell=use_shell,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=creationflags,
            env=self._runtime_environment(),
            check=False,
        )

    def launch_gui(self, input_file: Path) -> subprocess.Popen:
        gui = self.gui_path()
        if gui is None:
            raise FileNotFoundError("JADX GUI executable was not found in the bundled runtime.")
        command, use_shell = self._command(gui, [str(input_file)])
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" and gui.suffix.lower() in {".bat", ".cmd"} else 0
        return subprocess.Popen(
            command,
            cwd=str(gui.parent),
            shell=use_shell,
            env=self._runtime_environment(),
            creationflags=creationflags,
        )

    def self_test(self) -> tuple[bool, str]:
        status = self.status()
        if not status.installed:
            return False, status.message
        try:
            result = self.run_cli(["--version"], timeout=45)
        except Exception as exc:
            return False, f"Could not execute JADX CLI: {exc}"
        output = (result.stdout or "") + (result.stderr or "")
        if result.returncode != 0:
            return False, f"JADX returned {result.returncode}: {output.strip()}"
        return True, f"Packaged application can execute JADX: {output.strip() or JADX_VERSION}"

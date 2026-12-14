from __future__ import annotations

import json
import sys
from pathlib import Path

src_dir = Path(__file__).resolve().parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from apk_workbench.config import APP_NAME, APP_VERSION
from apk_workbench.services.jadx_service import JadxService


def _write_console_message(message: str) -> None:
    """Write when a console exists; PyInstaller --windowed sets both streams to None."""
    stream = sys.stdout or sys.stderr
    if stream is not None:
        try:
            stream.write(message + "\n")
            stream.flush()
        except (OSError, ValueError):
            pass


def _write_test_report(filename: str, ok: bool, message: str) -> None:
    try:
        report_path = Path(sys.executable).resolve().parent / filename
        report_path.write_text(
            json.dumps({"ok": ok, "message": message}, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


def main() -> int:
    if "--self-test" in sys.argv:
        ok, message = JadxService().self_test()
        _write_test_report("self-test-result.json", ok, message)
        _write_console_message(message)
        return 0 if ok else 2

    if "--decompile-smoke-test" in sys.argv:
        try:
            index = sys.argv.index("--decompile-smoke-test")
            source_file = Path(sys.argv[index + 1]).resolve(strict=True)
            output_dir = Path(sys.argv[index + 2]).resolve()
            output_dir.mkdir(parents=True, exist_ok=True)
            result = JadxService().run_cli(
                ["-d", str(output_dir), str(source_file)],
                cwd=output_dir.parent,
                timeout=90,
            )
            java_files = list(output_dir.rglob("*.java"))
            ok = result.returncode == 0 and bool(java_files)
            output = (result.stdout or "") + (result.stderr or "")
            message = (
                f"Decompilation smoke test {'passed' if ok else 'failed'}; "
                f"generated {len(java_files)} Java source file(s). {output.strip()}"
            )
        except Exception as exc:
            ok = False
            message = f"Decompilation smoke test failed: {exc}"
        _write_test_report("decompile-smoke-test-result.json", ok, message)
        _write_console_message(message)
        return 0 if ok else 3

    from PySide6.QtWidgets import QApplication
    from apk_workbench.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

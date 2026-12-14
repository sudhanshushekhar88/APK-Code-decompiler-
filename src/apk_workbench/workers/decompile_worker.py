from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, Signal

from apk_workbench.services.jadx_service import JadxService


class DecompileWorker(QThread):
    log_message = Signal(str)
    finished_result = Signal(bool, str, str)

    def __init__(self, input_file: Path, output_dir: Path, options: list[str], parent=None):
        super().__init__(parent)
        self.input_file = input_file
        self.output_dir = output_dir
        self.options = options
        self._service = JadxService()

    def run(self) -> None:
        self.log_message.emit("Starting JADX decompilation…")
        self.log_message.emit(f"Input: {self.input_file}")
        self.log_message.emit(f"Output: {self.output_dir}")
        try:
            self.output_dir.parent.mkdir(parents=True, exist_ok=True)
            process = self._service.popen_cli(
                ["-d", str(self.output_dir), *self.options, str(self.input_file)],
                cwd=self.output_dir.parent,
            )
            if process.stdout is not None:
                for line in process.stdout:
                    self.log_message.emit(line.rstrip())
            return_code = process.wait()
            if return_code == 0:
                self.finished_result.emit(True, "Decompilation completed successfully.", str(self.output_dir))
            else:
                self.finished_result.emit(False, f"JADX exited with code {return_code}. See log for details.", "")
        except Exception as exc:
            self.finished_result.emit(False, f"Decompilation failed: {exc}", "")

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from apk_workbench.services.jadx_service import JadxService


class JadxServiceTests(unittest.TestCase):
    def test_discovers_official_jadx_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "tools" / "jadx"
            (root / "bin").mkdir(parents=True)
            (root / "bin" / "jadx.bat").write_text("@echo off\n", encoding="utf-8")
            (root / "bin" / "jadx-gui.exe").write_bytes(b"MZ")
            service = JadxService(Path(temp))
            self.assertEqual(service.discover_root(), root)

    def test_reports_missing_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            status = JadxService(Path(temp)).status()
            self.assertFalse(status.installed)
            self.assertIsNone(status.cli)

    def test_batch_file_uses_explicit_cmd_wrapper(self):
        if os.name == "nt":
            command, shell = JadxService._command(
                Path(r"C:\Program Files\JADX\bin\jadx.bat"),
                ["-d", r"C:\Output Folder", r"C:\Input Files\app.apk"],
            )
            self.assertTrue(shell)
            self.assertIsInstance(command, str)
            self.assertIn('"C:\\Program Files\\JADX\\bin\\jadx.bat"', command)
            self.assertIn('"C:\\Output Folder"', command)
            self.assertIn('"C:\\Input Files\\app.apk"', command)
        else:
            self.skipTest("Windows cmd.exe command-line construction test")

    @unittest.skipIf(os.name == "nt", "This fixture uses a POSIX shell script")
    def test_cli_self_test_with_fake_jadx_binary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "tools" / "jadx"
            bindir = root / "bin"
            bindir.mkdir(parents=True)
            cli = bindir / "jadx"
            cli.write_text("#!/bin/sh\necho 'JADX 1.5.7 test fixture'\n", encoding="utf-8")
            cli.chmod(0o755)
            gui = bindir / "jadx-gui"
            gui.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            gui.chmod(0o755)
            ok, message = JadxService(Path(temp)).self_test()
            self.assertTrue(ok, message)
            self.assertIn("JADX 1.5.7", message)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QCheckBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QSplitter, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QWidget, QComboBox, QTabWidget,
)

from apk_workbench.config import APP_NAME, APP_VERSION, JADX_VERSION, user_workspace
from apk_workbench.services.jadx_service import JadxService
from apk_workbench.workers.decompile_worker import DecompileWorker

TEXT_EXTENSIONS = {".java", ".xml", ".json", ".txt", ".smali", ".kt", ".gradle", ".properties", ".yml", ".yaml", ".html", ".css"}
INPUT_FILTER = "Android & Java packages (*.apk *.dex *.aab *.apks *.apkm *.xapk *.jar *.aar *.class *.zip);;All files (*.*)"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.service = JadxService()
        self.input_file: Path | None = None
        self.output_dir: Path | None = None
        self.worker: DecompileWorker | None = None
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} — JADX {JADX_VERSION}")
        self.resize(1280, 820)
        self._build_ui()
        self._apply_theme()
        self._refresh_tool_status()

    def _build_ui(self) -> None:
        central = QWidget(self)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(18, 16, 18, 16)
        outer.setSpacing(12)

        header = QHBoxLayout()
        title_col = QVBoxLayout()
        title = QLabel(APP_NAME)
        title.setObjectName("title")
        subtitle = QLabel("Android APK / DEX / AAB · Java-like source decompiler")
        subtitle.setObjectName("subtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch(1)
        self.status_label = QLabel("Checking JADX…")
        self.status_label.setObjectName("status")
        header.addWidget(self.status_label)
        outer.addLayout(header)

        input_group = QGroupBox("Project input")
        form = QFormLayout(input_group)
        input_row = QHBoxLayout()
        self.input_edit = QLineEdit()
        self.input_edit.setReadOnly(True)
        self.input_edit.setPlaceholderText("Select an APK, DEX, AAB, APKM, APKS, JAR or supported archive")
        browse_input = QPushButton("Browse APK…")
        browse_input.clicked.connect(self.choose_input)
        input_row.addWidget(self.input_edit, 1)
        input_row.addWidget(browse_input)
        form.addRow("Input file", input_row)

        output_row = QHBoxLayout()
        self.output_edit = QLineEdit()
        self.output_edit.setReadOnly(True)
        self.output_edit.setPlaceholderText("Choose where decompiled code and resources will be saved")
        browse_output = QPushButton("Browse…")
        browse_output.clicked.connect(self.choose_output)
        output_row.addWidget(self.output_edit, 1)
        output_row.addWidget(browse_output)
        form.addRow("Output folder", output_row)
        outer.addWidget(input_group)

        options_group = QGroupBox("Decompilation options")
        options_row = QHBoxLayout(options_group)
        self.no_resources = QCheckBox("Skip resources")
        self.no_source = QCheckBox("Skip Java source")
        self.deobfuscate = QCheckBox("Deobfuscate names")
        self.export_gradle = QCheckBox("Export Gradle project")
        self.threads = QComboBox()
        self.threads.addItems(["Auto", "2", "4", "8", "12", "16"])
        for control in (self.no_resources, self.no_source, self.deobfuscate, self.export_gradle):
            options_row.addWidget(control)
        options_row.addStretch(1)
        options_row.addWidget(QLabel("Threads"))
        options_row.addWidget(self.threads)
        outer.addWidget(options_group)

        action_row = QHBoxLayout()
        self.decompile_btn = QPushButton("Decompile")
        self.decompile_btn.setObjectName("primary")
        self.decompile_btn.clicked.connect(self.start_decompile)
        self.open_gui_btn = QPushButton("Open in JADX GUI")
        self.open_gui_btn.clicked.connect(self.open_in_jadx_gui)
        self.open_output_btn = QPushButton("Open output folder")
        self.open_output_btn.clicked.connect(self.open_output_folder)
        for button in (self.decompile_btn, self.open_gui_btn, self.open_output_btn):
            action_row.addWidget(button)
        action_row.addStretch(1)
        outer.addLayout(action_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        tree_panel = QWidget()
        tree_layout = QVBoxLayout(tree_panel)
        tree_layout.setContentsMargins(0, 0, 0, 0)
        tree_layout.addWidget(QLabel("Decompiled project files"))
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemDoubleClicked.connect(self.open_tree_item)
        tree_layout.addWidget(self.tree)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.tabs = QTabWidget()
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Double-click a Java, Kotlin, Smali, XML or text file to preview it here.")
        self.preview.setFont(QFont("Consolas", 9))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(QFont("Consolas", 9))
        self.tabs.addTab(self.preview, "Source preview")
        self.tabs.addTab(self.log, "Decompilation log")
        right_layout.addWidget(self.tabs)
        splitter.addWidget(tree_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([360, 900])
        outer.addWidget(splitter, 1)

        footer = QHBoxLayout()
        self.footer_label = QLabel("Ready")
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        self.progress.setMaximumWidth(260)
        footer.addWidget(self.footer_label)
        footer.addStretch(1)
        footer.addWidget(self.progress)
        outer.addLayout(footer)
        self.setCentralWidget(central)

        file_menu = self.menuBar().addMenu("File")
        open_action = QAction("Open package…", self)
        open_action.triggered.connect(self.choose_input)
        file_menu.addAction(open_action)
        open_output_action = QAction("Open output folder", self)
        open_output_action.triggered.connect(self.open_output_folder)
        file_menu.addAction(open_output_action)
        file_menu.addSeparator()
        quit_action = QAction("Exit", self)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

    def _apply_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #111827; color: #e5e7eb; }
            QMenuBar, QMenu { background: #172033; color: #e5e7eb; }
            QGroupBox { border: 1px solid #334155; border-radius: 10px; margin-top: 10px; padding: 12px; font-weight: 600; }
            QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #cbd5e1; }
            QLineEdit, QPlainTextEdit, QTreeWidget, QComboBox, QTabWidget::pane { background: #0b1220; border: 1px solid #334155; border-radius: 7px; padding: 8px; selection-background-color: #2563eb; }
            QPushButton { background: #263449; border: 1px solid #3b4a61; border-radius: 8px; padding: 9px 14px; font-weight: 600; }
            QPushButton:hover { background: #33465f; }
            QPushButton:disabled { color: #64748b; background: #1e293b; }
            QPushButton#primary { background: #2563eb; border-color: #3b82f6; color: white; }
            QPushButton#primary:hover { background: #1d4ed8; }
            QLabel#title { font-size: 25px; font-weight: 700; color: #f8fafc; }
            QLabel#subtitle { color: #94a3b8; }
            QLabel#status { color: #93c5fd; padding: 8px 12px; background: #172554; border-radius: 8px; }
            QProgressBar { border: 1px solid #334155; border-radius: 5px; height: 10px; }
            QProgressBar::chunk { background: #3b82f6; border-radius: 4px; }
            QCheckBox { spacing: 7px; }
            QTabBar::tab { background: #1e293b; padding: 8px 14px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
            QTabBar::tab:selected { background: #263449; color: #93c5fd; }
        """)

    def _refresh_tool_status(self) -> None:
        status = self.service.status()
        self.status_label.setText(f"JADX {JADX_VERSION} ready" if status.installed else "JADX runtime missing")
        self.status_label.setStyleSheet(
            "color:#86efac; background:#052e1a; padding:8px 12px; border-radius:8px;" if status.installed
            else "color:#fcd34d; background:#422006; padding:8px 12px; border-radius:8px;"
        )
        self._append(status.message)

    def _append(self, text: str) -> None:
        self.log.appendPlainText(text)

    def choose_input(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(self, "Select Android / Java package", "", INPUT_FILTER)
        if filename:
            self.input_file = Path(filename)
            self.input_edit.setText(filename)
            if self.output_dir is None:
                self.output_dir = user_workspace() / f"{self.input_file.stem}_jadx"
                self.output_edit.setText(str(self.output_dir))
            self._append(f"Selected input: {filename}")

    def choose_output(self) -> None:
        initial = str(self.output_dir or user_workspace())
        dirname = QFileDialog.getExistingDirectory(self, "Choose output directory", initial)
        if dirname:
            self.output_dir = Path(dirname)
            self.output_edit.setText(dirname)

    def start_decompile(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.information(self, APP_NAME, "A decompilation is already running.")
            return
        if self.input_file is None or not self.input_file.is_file():
            QMessageBox.warning(self, APP_NAME, "Select a valid APK or supported input file first.")
            return
        if self.output_dir is None:
            QMessageBox.warning(self, APP_NAME, "Select an output folder first.")
            return

        options: list[str] = []
        if self.no_resources.isChecked():
            options.append("--no-res")
        if self.no_source.isChecked():
            options.append("--no-src")
        if self.deobfuscate.isChecked():
            options.append("--deobf")
        if self.export_gradle.isChecked():
            options += ["--export-gradle", "--export-gradle-type", "auto"]
        thread_count = self.threads.currentText()
        if thread_count != "Auto":
            options += ["--threads-count", thread_count]

        self.decompile_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.footer_label.setText("Decompiling package…")
        self.worker = DecompileWorker(self.input_file, self.output_dir, options, self)
        self.worker.log_message.connect(self._append)
        self.worker.finished_result.connect(self._decompile_finished)
        self.worker.finished.connect(self._worker_thread_finished)
        self.worker.start()

    def _decompile_finished(self, success: bool, message: str, output: str) -> None:
        self.decompile_btn.setEnabled(True)
        self.progress.setVisible(False)
        self.footer_label.setText(message)
        self._append(message)
        if success and output:
            self._load_tree(Path(output))
            self.tabs.setCurrentWidget(self.log)
            QMessageBox.information(self, APP_NAME, message)
        else:
            QMessageBox.critical(self, APP_NAME, message)

    def _worker_thread_finished(self) -> None:
        worker = self.worker
        self.worker = None
        if worker is not None:
            worker.deleteLater()

    def _load_tree(self, folder: Path) -> None:
        self.tree.clear()
        root = QTreeWidgetItem([folder.name])
        root.setData(0, Qt.ItemDataRole.UserRole, str(folder))
        self.tree.addTopLevelItem(root)
        self._populate_tree(root, folder, depth=0)
        root.setExpanded(True)

    def _populate_tree(self, parent: QTreeWidgetItem, folder: Path, depth: int) -> None:
        if depth >= 8:
            return
        try:
            entries = sorted(folder.iterdir(), key=lambda p: (p.is_file(), p.name.casefold()))
        except OSError as exc:
            self._append(f"Cannot read folder {folder}: {exc}")
            return
        for entry in entries[:5000]:
            item = QTreeWidgetItem([entry.name])
            item.setData(0, Qt.ItemDataRole.UserRole, str(entry))
            parent.addChild(item)
            if entry.is_dir():
                self._populate_tree(item, entry, depth + 1)

    def open_tree_item(self, item: QTreeWidgetItem, _column: int) -> None:
        path = Path(item.data(0, Qt.ItemDataRole.UserRole))
        if path.is_dir():
            return
        if path.suffix.casefold() in TEXT_EXTENSIONS:
            try:
                content = path.read_text(encoding="utf-8", errors="replace")
                self.preview.setPlainText(content[:1_000_000])
                self.tabs.setCurrentWidget(self.preview)
                self._append(f"Preview opened: {path}")
            except OSError as exc:
                QMessageBox.warning(self, APP_NAME, f"Cannot open file: {exc}")
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def open_in_jadx_gui(self) -> None:
        if self.input_file is None or not self.input_file.is_file():
            QMessageBox.information(self, APP_NAME, "Choose an APK or supported input file first.")
            return
        try:
            self.service.launch_gui(self.input_file)
        except Exception as exc:
            QMessageBox.critical(self, APP_NAME, str(exc))

    def open_output_folder(self) -> None:
        if self.output_dir is not None and self.output_dir.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.output_dir)))
        else:
            QMessageBox.information(self, APP_NAME, "The output folder does not exist yet.")

    def closeEvent(self, event) -> None:
        if self.worker is not None and self.worker.isRunning():
            answer = QMessageBox.question(self, APP_NAME, "Decompilation is still running. Exit anyway?")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.worker.wait()
        event.accept()

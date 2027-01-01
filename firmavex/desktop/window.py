"""Accessible desktop workflow around the product worker, never the research campaign.

Firmware operations execute in the supervised worker. Project import/open use a
small background task so copying an image cannot block the GUI event loop.
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import replace
import json
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Qt, Signal, QUrl
from PySide6.QtGui import QAction, QCloseEvent, QDesktopServices, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog,
    QFormLayout, QFrame, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QScrollArea, QSpinBox, QSplitter,
    QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget, QTabWidget,
)

from firmavex.product.config import ProductConfig, load_config
from firmavex.product.errors import ProductError
from firmavex.product.services import _report
from firmavex.product.firmware import inspect_elf
from .controller import DesktopController
from .diagnostics import arm_reproduction_summary, operation_error_text
from .share_report import can_share_arm, export_arm_summary
from .workflow import confirmed_export
from firmavex.product.diagnosis import diagnosis
from .projects import DesktopProject, application_data_directory, _safe_root


def _fresh_name(prefix: str) -> str:
    return prefix + "-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]


def _json(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False)


class _TaskSignals(QObject):
    finished = Signal(object)
    failed = Signal(dict)


class _ProjectTask(QRunnable):
    def __init__(self, operation):
        super().__init__()
        self.operation = operation
        self.signals = _TaskSignals()

    def run(self):
        try:
            self.signals.finished.emit(self.operation())
        except BaseException as exc:
            details = exc.to_dict() if isinstance(exc, ProductError) else {
                "category": "cancelled" if not isinstance(exc, Exception) else "project_error", "message": str(exc),
                "details": {"exception_type": type(exc).__name__},
            }
            self.signals.failed.emit(details)


class MainWindow(QMainWindow):
    """One active job, explicit import/recovery, and evidence-aware result views."""

    def __init__(self, controller=None, *, data_root: Path | None = None):
        super().__init__()
        self.controller = controller if controller is not None else DesktopController(self)
        self.data_root = Path(data_root) if data_root is not None else application_data_directory()
        self.project = None
        self.active_run: Path | None = None
        self.result_record: dict | None = None
        self.inspection: dict | None = None
        self._job: str | None = None
        self._job_output: Path | None = None
        self._local_task = None
        self._closing = False
        self._config_template: ProductConfig | None = None
        self._universal_window = None
        self._last_export: Path | None = None
        self._checking_selected_firmware = False
        self.setWindowTitle("FIRMAVEX Desktop — firmware testing")
        self.resize(1160, 800)
        self.setMinimumSize(860, 620)
        self._build_ui()
        for label in (self.project_label, self.status_label, self.tool_status,
                      self.firmware_status, self.export_status, self.run_path_label,
                      self.outcome_label, self.trigger_label, self.evidence_label,
                      self.progress_label, self.accounting_label, self.recent_hint):
            label.setTextFormat(Qt.PlainText)
        self._editor_snapshot = self._editor_values()
        self.controller.event.connect(self._event)
        self.controller.result.connect(self._result)
        self.controller.error.connect(self._error)
        self.controller.busy_changed.connect(self._busy_changed)
        self.controller.idle.connect(self._idle)
        self._refresh_enabled()

    @property
    def busy(self) -> bool:
        return self._local_task is not None or self.controller.busy

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        header = QHBoxLayout()
        brand = QLabel("FIRMAVEX Desktop")
        brand.setStyleSheet("font-size: 22px; font-weight: 600;")
        self.project_label = QLabel("No project open")
        self.project_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        header.addWidget(brand)
        header.addStretch()
        header.addWidget(self.project_label)
        outer.addLayout(header)
        self.warning = QLabel("Emulated Cortex-M3 testing • compatible symbolized ELF only • trusted projects only • not a security sandbox • no hardware validation")
        self.warning.setWordWrap(True)
        outer.addWidget(self.warning)
        split = QSplitter()
        self.navigation = QListWidget()
        self.navigation.addItems(["Welcome", "Project & configuration", "Testing & progress", "Results & reproduction"])
        self.navigation.setMaximumWidth(235)
        self.navigation.setAccessibleName("Application navigation")
        self.pages = QStackedWidget()
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        split.addWidget(self.navigation)
        split.addWidget(self.pages)
        split.setStretchFactor(1, 1)
        outer.addWidget(split, 1)
        self._welcome_page()
        self._project_page()
        self._testing_page()
        self._results_page()
        self.navigation.setCurrentRow(0)
        self.status_label = QLabel("Ready. Open a project or build the independent example.")
        self.status_label.setWordWrap(True)
        self.statusBar().addWidget(self.status_label, 1)
        self.file_menu = menu = self.menuBar().addMenu("&File")
        for title, shortcut, callback in (
            ("&New project", QKeySequence.New, self.new_project),
            ("&Open project…", QKeySequence.Open, self._pick_open_project),
            ("&Save configuration", QKeySequence.Save, self.save_configuration),
            ("&Quit", QKeySequence.Quit, self.close),
        ):
            action = QAction(title, self)
            action.setShortcut(shortcut)
            action.triggered.connect(callback)
            menu.addAction(action)
        examples = self.menuBar().addMenu("&Examples")
        for text, callback in (("Verified built-in image (no compiler)", self.prepare_builtin_example), ("Build from source (requires ARM GCC)", self.build_example)):
            action = QAction(text, self)
            action.triggered.connect(callback)
            examples.addAction(action)
        backends = self.menuBar().addMenu("&Backends")
        self.backend_action = QAction("Processor and HDL workspace (save current ARM settings)…", self)
        self.backend_action.triggered.connect(lambda checked=False: self.show_backends())
        backends.addAction(self.backend_action)

    def show_backends(self, *, preserve_arm=True):
        """Open a separate capability-aware workspace; preserve the ARM editor."""
        if self.busy or self._closing or (self._universal_window is not None and self._universal_window.busy):
            self.status_label.setText("Wait for the active job and cleanup before switching workspaces.")
            return
        if preserve_arm and self.project is not None:
            from firmavex.product.workspace import arm_context
            try:
                project, config = self.project, self.configuration()
            except (ValueError, ProductError) as exc:
                self._error(exc.to_dict() if isinstance(exc, ProductError) else {'category': 'invalid_configuration', 'message': str(exc)})
                return
            def selected(context):
                self._workspace_arm_context = context
                self.show_backends(preserve_arm=False)
                self._universal_window.select_arm_context(context)
            self._local_operation(lambda: arm_context(project, config), selected)
            return
        from .universal import UniversalWindow
        if self._universal_window is None:
            self._universal_window = UniversalWindow(data_root=self.data_root, parent=self)
            self._universal_window.setWindowModality(Qt.WindowModality.WindowModal)
            self._universal_window.active_workspace_closing.connect(self._restore_backend_owner)
            self._universal_window.arm_configuration_requested.connect(self._return_to_arm)
            self._universal_window.runtime_setup_requested.connect(self._backend_setup)
            self._universal_window.controller.idle.connect(self._backend_idle)
        self._universal_window.resume_after_close()
        self._universal_window.restore_if_minimized()
        self._universal_window.show()
        self._universal_window.raise_()
        self._universal_window.activateWindow()

    def _restore_backend_owner(self):
        # Xfwm can minimize the owner alone while its modal child still has focus.
        if not self._closing and self.isVisible() and self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)

    def _return_to_arm(self):
        if self._universal_window is not None and not self._universal_window.busy:
            source = self._universal_window.source_edit.text()
            if self._universal_window.profile != 'cortex-m3-mps2':
                self.status_label.setText('Select an ARM configuration before opening the ARM editor.')
                return
            self._universal_window.close()
            if not source:
                self.navigation.setCurrentRow(1)
                return
            from firmavex.product.workspace import arm_selection
            def selected(value):
                project, config = value
                self.project = project
                self._load_fields(config)
                self.project_label.setText((project.root.name + ' · selected ' + Path(source).name) if project else 'External ARM configuration — import into a new project before running')
                self.project_dir_edit.setText(str(project.root) if project else str(self.data_root / 'projects' / _fresh_name('project')))
                self._editor_snapshot = self._editor_values()
                self.status_label.setText('Exact selected ARM configuration loaded; navigation did not execute firmware.')
                self.navigation.setCurrentRow(1)
                self._refresh_enabled()
            self._local_operation(lambda: arm_selection(source, getattr(self, '_workspace_arm_context', None)), selected)

    def open_backend(self, profile):
        """Navigate to a supported non-ARM workspace without probing or running."""
        if profile not in {'riscv32-virt', 'verilog-icarus'}:
            raise ValueError('Choose the RV32 or Verilog workspace; ARM projects use the ARM editor.')
        if self.busy or self._closing or (self._universal_window is not None and self._universal_window.busy):
            self.status_label.setText('Wait for the active job and cleanup before switching workspaces.')
            return False
        self.show_backends(preserve_arm=False)
        workspace = self._universal_window
        workspace.profile_combo.setCurrentIndex(workspace.profile_combo.findData(profile))
        return True

    def _backend_idle(self):
        if self._closing:
            self.close()

    def _backend_setup(self):
        if self._universal_window is not None and not self._universal_window.busy:
            self._universal_window.close()
            self.show_setup()

    def _button(self, text, callback, *, name=None):
        button = QPushButton(text)
        if name:
            button.setObjectName(name)
        button.clicked.connect(callback)
        return button

    def _welcome_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Test firmware with a recorded, reproducible workflow")
        title.setStyleSheet("font-size: 19px; font-weight: 600;")
        layout.addWidget(title)
        intro = QLabel(
            "1. Import compatible Cortex-M3 ELF firmware into a new project.\n"
            "2. Declare input symbols, input-ready and completion functions, and the failure condition.\n"
            "3. Validate tools and configuration, run a bounded search or observe one exact input, then inspect or export the result.\n\n"
            "The independent example includes the required symbols and startup code. "
            "Opening this application does not execute firmware."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        row = QHBoxLayout()
        self.new_button = self._button("New firmware project", self.new_project)
        self.open_button = self._button("Open project…", self._pick_open_project)
        self.example_button = self._button("Try built-in example (no compiler)", self.prepare_builtin_example)
        for button in (self.new_button, self.open_button, self.example_button):
            row.addWidget(button)
        layout.addLayout(row)
        methods = QHBoxLayout()
        self.rv32_button = self._button('RISC-V RV32 firmware workspace…', lambda: self.open_backend('riscv32-virt'))
        self.hdl_button = self._button('Verilog / Icarus simulation workspace…', lambda: self.open_backend('verilog-icarus'))
        self.rv32_button.setToolTip('Prepare a trusted RV32 ELF example and check QEMU/GDB in its own workspace. Navigation executes nothing.')
        self.hdl_button.setToolTip('Prepare a trusted Verilog testbench and check Icarus. HDL simulation is a separate testing method.')
        methods.addWidget(self.rv32_button)
        methods.addWidget(self.hdl_button)
        layout.addLayout(methods)
        self.recent_projects = QComboBox()
        self.recent_projects.setAccessibleName('Recently opened desktop projects')
        layout.addWidget(self.recent_projects)
        recent_actions = QHBoxLayout()
        self.open_recent_button = self._button('Open selected recent project', self.open_recent_project)
        self.forget_recent_button = self._button('Remove from recent list', self.forget_recent_project)
        self.clear_recents_button = self._button('Clear recent shortcuts…', self.clear_recent_projects)
        recent_actions.addWidget(self.open_recent_button)
        recent_actions.addWidget(self.forget_recent_button)
        recent_actions.addWidget(self.clear_recents_button)
        layout.addLayout(recent_actions)
        self.recent_hint = QLabel('Recent entries are shortcuts only. Projects are verified again when opened; nothing executes.')
        self.recent_hint.setWordWrap(True)
        layout.addWidget(self.recent_hint)
        self._refresh_recents()
        self.setup_button = self._button("First-launch setup and runtime repair…", self.show_setup)
        layout.addWidget(self.setup_button)
        self.doctor_button = self._button("Check runtime tools", self.check_tools)
        layout.addWidget(self.doctor_button)
        self.runtime_install_button = self._button("Install / repair trusted runtime pack…", self.install_runtime_pack)
        self.runtime_verify_button = self._button("Verify installed runtime pack", self.verify_runtime_pack)
        layout.addWidget(self.runtime_install_button)
        layout.addWidget(self.runtime_verify_button)
        self.tool_status = QLabel("Check QEMU and ARM-capable GDB before testing. The built-in example requires no compiler.")
        self.tool_status.setWordWrap(True)
        layout.addWidget(self.tool_status)
        self.tool_details = QPlainTextEdit()
        self.tool_details.setReadOnly(True)
        self.tool_details.setPlaceholderText("Tool availability, versions, and platform limitations appear here.")
        self.tool_details.setAccessibleName("Runtime capability report")
        layout.addWidget(self.tool_details, 1)
        self.pages.addWidget(page)

    def _project_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        target = QLabel('ARM Cortex-M3 • QEMU mps2-an385 • ELF32 little-endian • uint32 symbol inputs')
        target.setWordWrap(True)
        target.setAccessibleName('ARM project target and compatibility boundary')
        outer.addWidget(target)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        form = QFormLayout(content)
        self.firmware_edit = QLineEdit()
        self.firmware_edit.setPlaceholderText("Choose a Cortex-M3 ELF image; raw BIN images are not supported")
        self.firmware_edit.setToolTip("Import uses the selected ELF. An open project keeps its pinned imported image for Save, Validate and Run.")
        self.firmware_button = self._button("Browse ELF…", self._pick_firmware)
        row = QHBoxLayout()
        row.addWidget(self.firmware_edit)
        row.addWidget(self.firmware_button)
        form.addRow("Firmware ELF", row)
        self.project_dir_edit = QLineEdit(str(self.data_root / "projects" / _fresh_name("project")))
        self.project_dir_button = self._button("Choose parent…", self._pick_project_parent)
        row = QHBoxLayout()
        row.addWidget(self.project_dir_edit)
        row.addWidget(self.project_dir_button)
        form.addRow("New project folder", row)
        self.create_button = self._button("Import into new project", self.create_project)
        form.addRow("", self.create_button)
        self.check_firmware_button = self._button('Check selected ELF without running', self.check_selected_firmware)
        form.addRow('', self.check_firmware_button)
        self.firmware_status = QLabel('Selected ELF has not been checked. Static compatibility does not establish runtime readiness.')
        self.firmware_status.setWordWrap(True)
        self.firmware_status.setAccessibleName('Selected firmware compatibility status')
        form.addRow(self.firmware_status)
        help_text = QLabel(
            "Imports copy the image into the new project. Existing files are never overwritten. "
            "Input/failure bindings must be uint32 symbols or individual array entries. "
            "Breakpoints must be plain C function names. The supported board is QEMU mps2-an385."
        )
        help_text.setWordWrap(True)
        form.addRow(help_text)
        self.inputs_edit = QLineEdit("product_inputs[0], product_inputs[1]")
        self.inputs_edit.setPlaceholderText("e.g. inputs[0], inputs[1] — comma-separated, in vector order")
        self.ready_edit = QLineEdit("product_input_ready")
        self.complete_edit = QLineEdit("product_complete")
        self.failure_edit = QLineEdit("product_failure")
        self.failure_value_edit = QLineEdit("1")
        self.minimum_edit = QLineEdit("0")
        self.maximum_edit = QLineEdit("3")
        for label, widget in (
            ("Input bindings (ordered)", self.inputs_edit),
            ("Input-ready function", self.ready_edit),
            ("Completion function", self.complete_edit),
            ("Failure symbol", self.failure_edit),
            ("Failure value (equality)", self.failure_value_edit),
            ("Input minimum (uint32)", self.minimum_edit),
            ("Input maximum (uint32)", self.maximum_edit),
        ):
            form.addRow(label, widget)
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["enumerative", "random", "guided"])
        self.seed_edit = QLineEdit("0")
        self.seed_edit.setToolTip("Explicit integer seed for random/guided. Enumerative has no seed.")
        self.budget_spin = QSpinBox()
        self.budget_spin.setRange(1, 1_000_000)
        self.budget_spin.setValue(16)
        self.timeout_spin = QDoubleSpinBox()
        self.timeout_spin.setRange(0.001, 3600)
        self.timeout_spin.setDecimals(3)
        self.timeout_spin.setValue(10)
        self.startup_spin = QDoubleSpinBox()
        self.startup_spin.setRange(0.001, 3600)
        self.startup_spin.setDecimals(3)
        self.startup_spin.setValue(5)
        self.signature_check = QCheckBox("Collect bounded execution signatures (required for guided)")
        self.signature_check.setChecked(True)
        self.archive_spin = QSpinBox()
        self.archive_spin.setRange(1, 1_000_000)
        self.archive_spin.setValue(32)
        self.mutations_spin = QSpinBox()
        self.mutations_spin.setRange(1, 1_000_000)
        self.mutations_spin.setValue(8)
        for label, widget in (
            ("Search strategy", self.strategy_combo), ("Seed", self.seed_edit),
            ("Charged attempt budget", self.budget_spin),
            ("Execution timeout (seconds)", self.timeout_spin),
            ("Startup timeout (seconds)", self.startup_spin),
            ("Runtime feedback", self.signature_check),
            ("Guided archive size", self.archive_spin),
            ("Guided mutation attempts", self.mutations_spin),
        ):
            form.addRow(label, widget)
        self.qemu_edit = QLineEdit()
        self.gdb_edit = QLineEdit()
        self.compiler_edit = QLineEdit()
        for label, widget in (("QEMU override", self.qemu_edit), ("ARM-capable GDB override", self.gdb_edit), ("ARM compiler override", self.compiler_edit)):
            widget.setPlaceholderText("Leave empty for automatic discovery")
            form.addRow(label, widget)
        self.strategy_combo.currentTextChanged.connect(self._strategy_changed)
        for edit in (self.firmware_edit, self.inputs_edit, self.ready_edit,
                     self.complete_edit, self.failure_edit):
            edit.textChanged.connect(self._firmware_unchecked)
        self._strategy_changed()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        row = QHBoxLayout()
        self.save_button = self._button("Save configuration", self.save_configuration)
        self.revision_button = self._button('Import new firmware build as a new project…', self.import_firmware_revision)
        self.validate_button = self._button("Validate firmware & tools", self.validate_configuration)
        self.run_button = self._button("Run bounded search", self.start_run)
        self.run_button.setToolTip('Search the configured input domain. To request a single vector, use Testing & progress → Observe this input once.')
        for button in (self.save_button, self.revision_button, self.validate_button, self.run_button):
            row.addWidget(button)
        outer.addLayout(row)
        self.validation_text = QPlainTextEdit()
        self.validation_text.setReadOnly(True)
        self.validation_text.setMaximumHeight(150)
        self.validation_text.setPlaceholderText("Validation details and actionable errors appear here.")
        outer.addWidget(self.validation_text)
        self.pages.addWidget(page)

    def _testing_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        observation = QGroupBox("Observe one exact input vector")
        observation_layout = QVBoxLayout(observation)
        explanation = QLabel(
            "Enter comma-separated integers in the configured input-symbol order "
            "(decimal or 0x hexadecimal). This requests one evaluator attempt, "
            "without searching other inputs. A negative observation is not a safety guarantee."
        )
        explanation.setWordWrap(True)
        observation_layout.addWidget(explanation)
        observation_row = QHBoxLayout()
        self.observation_values_edit = QLineEdit()
        self.observation_values_edit.setMaxLength(8192)
        self.observation_values_edit.setPlaceholderText("For the built-in example: 2, 1")
        self.observation_values_edit.setAccessibleName("Exact ARM input vector in configured symbol order")
        self.observe_button = self._button("Observe this input once", self.observe_input)
        observation_row.addWidget(self.observation_values_edit, 1)
        observation_row.addWidget(self.observe_button)
        observation_layout.addLayout(observation_row)
        layout.addWidget(observation)
        self.progress_label = QLabel("No test running.")
        self.progress_label.setWordWrap(True)
        layout.addWidget(self.progress_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        self.accounting_label = QLabel("Charged attempts: 0 • completed observations: 0 • infrastructure failures: 0")
        self.accounting_label.setWordWrap(True)
        layout.addWidget(self.accounting_label)
        self.cancel_button = self._button("Cancel and preserve partial result", self.cancel_job)
        layout.addWidget(self.cancel_button)
        self.attempts_table = QTableWidget(0, 4)
        self.attempts_table.setHorizontalHeaderLabels(["Charged attempt", "Input vector", "Observation", "Signature digest"])
        self.attempts_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.attempts_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.attempts_table.horizontalHeader().setStretchLastSection(True)
        self.attempts_table.setAccessibleName("Recent execution observations")
        layout.addWidget(self.attempts_table, 1)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(1000)
        self.log.setMaximumHeight(175)
        self.log.setAccessibleName("Execution and cleanup event log")
        layout.addWidget(self.log)
        note = QLabel("The view retains the latest 500 observations. Full persisted records remain in the run folder.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.pages.addWidget(page)

    def _results_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        top = QHBoxLayout()
        self.open_run_button = self._button("Open run folder…", self._pick_run)
        self.inspect_button = self._button("Inspect saved run", self.inspect_current_run)
        top.addWidget(self.open_run_button)
        top.addWidget(self.inspect_button)
        top.addStretch()
        self.summary_buttons = {}
        for extension in ('html', 'pdf'):
            button = self._button(extension.upper() + '…',
                                  lambda checked=False, ext=extension: self.save_summary(ext))
            button.setAccessibleName('Save ' + extension.upper() + ' summary of selected ARM result')
            button.setToolTip('Save a local summary without paths, logs or input values. '
                              'Includes the firmware hash. Review before sharing.')
            self.summary_buttons[extension] = button
            top.addWidget(button)
        layout.addLayout(top)
        self.run_path_label = QLabel("No run selected")
        self.run_path_label.setWordWrap(True)
        self.run_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.run_path_label)
        self.outcome_label = QLabel("No result available")
        self.outcome_label.setWordWrap(True)
        self.outcome_label.setStyleSheet("font-size: 18px; font-weight: 600;")
        self.trigger_label = QLabel("Triggering input: unavailable")
        self.trigger_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.evidence_label = QLabel("Execution evidence: unavailable")
        self.evidence_label.setWordWrap(True)
        layout.addWidget(self.outcome_label)
        layout.addWidget(self.trigger_label)
        layout.addWidget(self.evidence_label)
        self.result_text = QPlainTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setAccessibleName("Saved result, accounting and diagnostics")
        self.report_view = QPlainTextEdit()
        self.report_view.setReadOnly(True)
        self.report_view.setAccessibleName("Readable firmware test report")
        self.result_tabs = QTabWidget()
        self.result_tabs.addTab(self.report_view, "Readable report")
        self.result_tabs.addTab(self.result_text, "Evidence & diagnostics")
        layout.addWidget(self.result_tabs, 1)
        row = QHBoxLayout()
        self.replay_spin = QSpinBox()
        self.replay_spin.setRange(1, 100)
        self.replay_spin.setValue(3)
        self.replay_spin.setAccessibleName("Bounded reproduction attempt count")
        self.reproduce_button = self._button("Reproduce exact triggering vector", self.reproduce)
        self.export_button = self._button("Export report & evidence", self.export_result)
        row.addWidget(QLabel("Repetitions:"))
        row.addWidget(self.replay_spin)
        row.addWidget(self.reproduce_button)
        row.addWidget(self.export_button)
        layout.addLayout(row)
        self.export_status = QLabel('No report export completed in this session.')
        self.export_status.setWordWrap(True)
        self.export_status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.export_status.setAccessibleName('Report export status and destination')
        layout.addWidget(self.export_status)
        self.open_export_button = self._button('Open exported folder', self.open_export_folder)
        layout.addWidget(self.open_export_button)
        row = QHBoxLayout()
        self.recover_button = self._button("Mark interrupted run recovered…", self.recover_current_run)
        self.restart_button = self._button("Restart as a new run…", self.restart_current_run)
        row.addWidget(self.recover_button)
        row.addWidget(self.restart_button)
        layout.addLayout(row)
        warning = QLabel("A failure is the configured symbol condition in this emulator. No discovery is not a safety guarantee. Charged attempts are not independent proof of physical firmware executions.")
        warning.setWordWrap(True)
        layout.addWidget(warning)
        self.pages.addWidget(page)

    def _strategy_changed(self, *_):
        strategy = self.strategy_combo.currentText()
        self.seed_edit.setEnabled(strategy != "enumerative" and not self.busy)
        self.archive_spin.setEnabled(strategy == "guided" and not self.busy)
        self.mutations_spin.setEnabled(strategy == "guided" and not self.busy)

    def _refresh_enabled(self):
        idle = not self.busy and not self._closing
        self.recent_projects.setEnabled(idle)
        self.clear_recents_button.setEnabled(idle)
        self.open_recent_button.setEnabled(idle and self.recent_projects.currentData() is not None)
        self.forget_recent_button.setEnabled(idle and self.recent_projects.currentData() is not None)
        project = self.project is not None
        for button in (self.new_button, self.open_button, self.example_button,
                       self.rv32_button, self.hdl_button,
                       self.setup_button, self.runtime_install_button, self.runtime_verify_button,
                       self.doctor_button, self.create_button, self.firmware_button,
                       self.project_dir_button, self.open_run_button):
            button.setEnabled(idle)
        self.check_firmware_button.setEnabled(idle and bool(self.firmware_edit.text().strip()))
        self.open_export_button.setEnabled(idle and self._last_export is not None)
        for button in (self.save_button, self.revision_button, self.validate_button, self.run_button, self.observe_button):
            button.setEnabled(idle and project)
        self.cancel_button.setEnabled(self.controller.busy and not self._closing)
        self.inspect_button.setEnabled(idle and self.active_run is not None)
        has_result = self.result_record is not None
        self.export_button.setEnabled(idle and self.active_run is not None and has_result)
        shareable = idle and self.active_run is not None and can_share_arm(self.result_record, self.inspection)
        for button in self.summary_buttons.values():
            button.setEnabled(shareable)
        trigger = self.result_record.get("triggering_input") if has_result else None
        mode = self.result_record.get("measurement_mode") if has_result else None
        self.reproduce_button.setEnabled(idle and self.active_run is not None and trigger is not None and mode == "real_firmware")
        self.recover_button.setEnabled(idle and self.active_run is not None and bool((self.inspection or {}).get("recovery_required")))
        self.restart_button.setEnabled(idle and self.active_run is not None and (self.result_record or {}).get("state") in {"interrupted", "cancelled", "failed"})
        for widget in (self.firmware_edit, self.project_dir_edit, self.inputs_edit,
                       self.ready_edit, self.complete_edit, self.failure_edit,
                       self.failure_value_edit, self.minimum_edit, self.maximum_edit,
                       self.strategy_combo, self.budget_spin, self.timeout_spin,
                       self.startup_spin, self.signature_check, self.qemu_edit,
                       self.gdb_edit, self.compiler_edit, self.replay_spin,
                       self.observation_values_edit):
            widget.setEnabled(idle)
        self._strategy_changed()

    @staticmethod
    def _integer(edit: QLineEdit, label: str) -> int:
        value = edit.text().strip()
        try:
            # Hex notation is useful for masks; decimal remains exact for the
            # entire uint32 range, unlike a signed Qt spin box.
            return int(value, 16 if value.lower().startswith(("0x", "+0x", "-0x")) else 10)
        except ValueError as exc:
            raise ProductError("invalid_configuration", f"{label} must be an integer (decimal or 0x hexadecimal).") from exc

    def configuration(self) -> ProductConfig:
        firmware = self.project.firmware_path if self.project else Path(self.firmware_edit.text().strip())
        if not self.firmware_edit.text().strip() and self.project is None:
            raise ProductError("invalid_configuration", "Choose an ELF firmware image first.")
        strategy = self.strategy_combo.currentText()
        values = dict(
            firmware=firmware,
            input_symbols=tuple(value.strip() for value in self.inputs_edit.text().split(",")),
            ready_breakpoint=self.ready_edit.text().strip(),
            completion_breakpoint=self.complete_edit.text().strip(),
            failure_symbol=self.failure_edit.text().strip(),
            input_min=self._integer(self.minimum_edit, "Input minimum"),
            input_max=self._integer(self.maximum_edit, "Input maximum"),
            failure_value=self._integer(self.failure_value_edit, "Failure value"),
            execution_budget=self.budget_spin.value(), strategy=strategy,
            seed=None if strategy == "enumerative" else self._integer(self.seed_edit, "Seed"),
            timeout_seconds=self.timeout_spin.value(), startup_timeout_seconds=self.startup_spin.value(),
            collect_signature=self.signature_check.isChecked(),
            guided_archive_size=self.archive_spin.value(), guided_mutation_attempts=self.mutations_spin.value(),
            qemu=self.qemu_edit.text().strip() or None,
            gdb=self.gdb_edit.text().strip() or None,
            compiler=self.compiler_edit.text().strip() or None,
        )
        return ProductConfig(**values)

    def _load_fields(self, config):
        self._config_template = config
        self.firmware_edit.setText(str(config.firmware))
        self.inputs_edit.setText(", ".join(config.input_symbols))
        self.ready_edit.setText(config.ready_breakpoint)
        self.complete_edit.setText(config.completion_breakpoint)
        self.failure_edit.setText(config.failure_symbol)
        self.failure_value_edit.setText(str(config.failure_value))
        self.minimum_edit.setText(str(config.input_min))
        self.maximum_edit.setText(str(config.input_max))
        self.strategy_combo.setCurrentText(config.strategy)
        self.seed_edit.setText(str(config.seed if config.seed is not None else 0))
        self.budget_spin.setValue(config.execution_budget)
        self.timeout_spin.setValue(config.timeout_seconds)
        self.startup_spin.setValue(config.startup_timeout_seconds)
        self.signature_check.setChecked(config.collect_signature)
        self.archive_spin.setValue(config.guided_archive_size)
        self.mutations_spin.setValue(config.guided_mutation_attempts)
        self.qemu_edit.setText(config.qemu or "")
        self.gdb_edit.setText(config.gdb or "")
        self.compiler_edit.setText(config.compiler or "")
        self.observation_values_edit.clear()
        self._editor_snapshot = self._editor_values()

    def _editor_values(self):
        return tuple(edit.text() for edit in (
            self.firmware_edit, self.project_dir_edit, self.inputs_edit, self.ready_edit,
            self.complete_edit, self.failure_edit, self.failure_value_edit, self.minimum_edit,
            self.maximum_edit, self.seed_edit, self.qemu_edit, self.gdb_edit, self.compiler_edit,
        )) + (self.strategy_combo.currentText(), self.budget_spin.value(), self.timeout_spin.value(),
              self.startup_spin.value(), self.signature_check.isChecked(), self.archive_spin.value(),
              self.mutations_spin.value())

    def _confirm_discard_editor(self, action):
        edits = self._editor_values()
        if edits == self._editor_snapshot:
            return True
        project = self.project
        choice = QMessageBox.question(
            self, 'Discard unsaved editor changes?',
            action + ' and discard the current unsaved editor changes? '
            'Saved projects and test results are retained.',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        # A nested event loop can change the editor while the question is open.
        return (choice == QMessageBox.Yes and not self._closing and not self.busy
                and self.project is project and self._editor_values() == edits)

    def _clear_result_selection(self, export_message):
        """Forget only the displayed selection after a successful context change."""
        self.active_run = None
        self.result_record = None
        self.inspection = None
        self.run_path_label.setText('No run selected')
        self.outcome_label.setText('No result available')
        self.trigger_label.setText('Triggering input: unavailable')
        self.evidence_label.setText('Execution evidence: unavailable')
        self.result_text.clear()
        self.report_view.clear()
        self._last_export = None
        self.export_status.setText(export_message)
        self.progress_label.setText('No run selected.')
        self.accounting_label.setText('No run selected. Open saved evidence to inspect its charged accounting.')
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        self.attempts_table.setRowCount(0)
        self.log.clear()

    def new_project(self):
        if self.busy or self._closing:
            return False
        if not self._confirm_discard_editor('Start a new project form'):
            return False
        self.project = None
        defaults = ProductConfig(firmware=self.data_root / 'unselected.elf',
            input_symbols=('product_inputs[0]', 'product_inputs[1]'),
            ready_breakpoint='product_input_ready', completion_breakpoint='product_complete',
            failure_symbol='product_failure', input_max=3, execution_budget=16)
        self._load_fields(defaults)
        self.firmware_edit.clear()
        self.project_dir_edit.setText(str(self.data_root / 'projects' / _fresh_name('project')))
        self._config_template = None
        self._editor_snapshot = self._editor_values()
        self._clear_result_selection('No report export completed for this new project form.')
        self.project_label.setText('New project — firmware not imported')
        self.validation_text.clear()
        self.status_label.setText('Choose a compatible ELF, review its symbols, then import into a new project folder.')
        self.navigation.setCurrentRow(1)
        self._refresh_enabled()
        return True

    def _firmware_unchecked(self, *_):
        self.firmware_status.setText(
            'Selected ELF has not been checked. Static compatibility does not establish runtime readiness.'
            + (' Save and Run still use the open project’s pinned image; import a new project/build to replace it.'
               if self.project is not None else ''))
        if hasattr(self, 'open_export_button'):
            self._refresh_enabled()

    def check_selected_firmware(self):
        if self.busy or self._closing:
            return False
        self._checking_selected_firmware = True
        try:
            selected = self.firmware_edit.text().strip()
            if not selected:
                raise ProductError('invalid_configuration', 'Choose the ELF image to check first.')
            config = replace(self.configuration(), firmware=Path(selected))
            self.firmware_status.setText('Checking selected ELF and declared symbols without executing guest firmware…')
            def checked(record):
                self._checking_selected_firmware = False
                self.firmware_status.setText('Static ELF check passed for Cortex-M3 / mps2-an385 and the declared symbols. '
                                             'Runtime tools and guest behavior still require validation/testing.')
                self.validation_text.setPlainText('Static selected-image compatibility check; no runtime tools or guest execution.\n\n' + _json(record))
                self.status_label.setText('Selected ELF static check complete. Review configuration before importing or testing.')
            return self._local_operation(lambda: inspect_elf(config), checked)
        except Exception as exc:
            self._error(exc.to_dict() if isinstance(exc, ProductError) else {'category': 'invalid_configuration', 'message': str(exc)})
            return False

    def _local_operation(self, operation, callback):
        if self.busy or self._closing:
            return False
        task = _ProjectTask(operation)
        self._local_task = task

        def finished(value):
            self._local_task = None
            try:
                callback(value)
            except Exception as exc:
                self._error(exc.to_dict() if isinstance(exc, ProductError) else {"category": "project_error", "message": str(exc)})
            self._refresh_enabled()
            self._idle()

        def failed(error):
            self._local_task = None
            self._error(error)
            self._refresh_enabled()
            self._idle()

        task.signals.finished.connect(finished)
        task.signals.failed.connect(failed)
        self._refresh_enabled()
        QThreadPool.globalInstance().start(task)
        return True

    def _adopt_project(self, value):
        project, config = value
        self.project = project
        self._load_fields(config)
        self.project_dir_edit.setText(str(project.root))
        self.project_label.setText(project.root.name)
        self._editor_snapshot = self._editor_values()
        self._clear_result_selection('No report export completed for this project selection. Open a saved run to review or export it.')
        self.status_label.setText("Project open. Review the configuration, then validate firmware and tools.")
        self.navigation.setCurrentRow(1)
        self.validation_text.clear()
        self._refresh_enabled()
        from .recents import remember
        try:
            remember(self.data_root, project.root)
        except (OSError, ValueError, ProductError):
            self.recent_hint.setText('Project opened, but recent-project preferences could not be saved. No project files were changed by this preference update.')
        else:
            self._refresh_recents()

    def _refresh_recents(self):
        from .recents import load
        from .workflow import display_text
        self.recent_projects.clear()
        try:
            for path in load(self.data_root):
                self.recent_projects.addItem(display_text(path, 200), path)
        except (OSError, ValueError, ProductError):
            self.recent_hint.setText('Recent-project preferences are unavailable. Use Open project to locate and verify a project.')
        if not self.recent_projects.count():
            self.recent_projects.addItem('No recent projects — use Open project', None)
        self.open_recent_button.setEnabled(self.recent_projects.currentData() is not None)
        self.forget_recent_button.setEnabled(self.recent_projects.currentData() is not None)

    def open_recent_project(self):
        path = self.recent_projects.currentData()
        if path and not self.busy:
            self.open_project(path)  # Existing verification; missing or moved projects fail safely.

    def forget_recent_project(self):
        if self.busy or not self.recent_projects.currentData():
            return
        from .recents import forget
        try:
            forget(self.data_root, self.recent_projects.currentData())
            self._refresh_recents()
        except (OSError, ValueError, ProductError):
            self.recent_hint.setText('Recent-project preferences could not be updated. No project was deleted.')

    def clear_recent_projects(self):
        if self.busy or self._closing:
            return False
        choice = QMessageBox.question(
            self, 'Clear recent-project shortcuts?',
            'Reset the recent-project list, including a damaged preference file? '
            'Saved projects and results are retained.',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if choice != QMessageBox.Yes:
            return False
        from .recents import clear
        def cleared(_):
            self._refresh_recents()
            self.recent_hint.setText('Recent shortcuts cleared. Use Open project to select an existing project; its files and results are retained.')
            self.status_label.setText('Recent-project preferences reset.')
        return self._local_operation(lambda: clear(self.data_root), cleared)

    def create_project(self):
        if self.busy:
            return
        try:
            config = self.configuration()
            source = self.firmware_edit.text().strip()
            if not source:
                raise ProductError("invalid_configuration", "Choose the ELF image for the new project.")
            config = replace(config, firmware=Path(source))
            directory_text = self.project_dir_edit.text().strip()
            if not directory_text:
                raise ProductError("project_error", "Choose a new project folder.")
            directory = Path(directory_text).expanduser()
            self.status_label.setText("Importing firmware into a new project…")
            self._local_operation(lambda: self._verified_project(DesktopProject.create(directory, config.firmware, config)), self._adopt_project)
        except Exception as exc:
            self._error(exc.to_dict() if isinstance(exc, ProductError) else {"category": "project_error", "message": str(exc)})

    def _choose_path(self, title, *, file_filter=None):
        """Treat a choice arriving after shutdown or job start as cancelled."""
        if self.busy or self._closing:
            return ""
        if file_filter is None:
            path = QFileDialog.getExistingDirectory(self, title)
        else:
            path, _ = QFileDialog.getOpenFileName(self, title, "", file_filter)
        return "" if self.busy or self._closing else path

    def import_firmware_revision(self):
        if self.busy or self.project is None:
            return
        source = self._choose_path('Select new Cortex-M3 ELF build; previous project stays unchanged',
                                   file_filter='ELF firmware (*.elf);;All files (*)')
        if not source:
            return
        parent = self._choose_path('Choose parent for a fresh revision project')
        if not parent:
            return
        try:
            config = replace(self.configuration(), firmware=Path(source).resolve())
            directory = Path(parent) / _fresh_name('project-revision')
            self._local_operation(lambda: self._verified_project(DesktopProject.create(directory, config.firmware, config)), self._adopt_project)
        except Exception as exc:
            self._error(exc.to_dict() if isinstance(exc, ProductError) else {'category': 'project_error', 'message': str(exc)})

    def open_project(self, directory):
        if self.busy or self._closing:
            return False
        if not self._confirm_discard_editor('Open another project'):
            return False
        self.status_label.setText("Opening and verifying project…")
        return self._local_operation(lambda: self._verified_project(DesktopProject.open(Path(directory))), self._adopt_project)

    @staticmethod
    def _verified_project(project):
        return project, project.load_config()

    def _pick_open_project(self):
        directory = self._choose_path("Open FIRMAVEX project")
        if directory:
            self.open_project(directory)

    def _pick_firmware(self):
        path = self._choose_path("Select compatible Cortex-M3 ELF", file_filter="ELF firmware (*.elf);;All files (*)")
        if path:
            self.firmware_edit.setText(path)

    def _pick_project_parent(self):
        directory = self._choose_path("Choose parent for a new project")
        if directory:
            self.project_dir_edit.setText(str(Path(directory) / _fresh_name("project")))

    def save_configuration(self, after=None):
        if self.busy or self.project is None:
            return False
        try:
            config = self.configuration()
            def saved(command_path):
                self._config_template = config
                values = list(self._editor_values())
                values[0], values[1] = str(config.firmware), str(self.project.root)
                self._editor_snapshot = tuple(values)
                self.status_label.setText("Configuration saved. Runtime validation is performed again before execution.")
                if callable(after):
                    after(config, command_path)
            def persist():
                record = self.project.save_config(config)
                return self.project.command_config(record) if callable(after) else None
            return self._local_operation(persist, saved)
        except Exception as exc:
            self._error(exc.to_dict() if isinstance(exc, ProductError) else {"category": "project_error", "message": str(exc)})
            return False

    def _start(self, command, payload, *, output=None):
        if self.busy or self._closing:
            return False
        if command == 'export':
            self._job = command
            self._job_output = Path(output) if output is not None else None
            self._last_export = None
            self.export_status.setText('Export in progress. Waiting for the worker to finish writing report and evidence.')
        previous_status = self.status_label.text()
        if not self.controller.start(command, payload):
            if command == 'export':
                if self.export_status.text().startswith('Export in progress.'):
                    self.export_status.setText('Export not started. No completed export is confirmed; retry after the worker is idle.')
                    self.status_label.setText('Export not started. The saved result remains selected.')
                self._job = None
                self._job_output = None
                self._refresh_enabled()
            elif command in {'run', 'observe', 'restart', 'reproduce'} and self.status_label.text() == previous_status:
                self.status_label.setText('Execution not started. The previous result remains selected; retry after the active job and cleanup.')
            return False
        self._job = command
        self._job_output = Path(output) if output is not None else None
        self.status_label.setText(f"{command.replace('_', ' ').capitalize()} in progress…")
        self._refresh_enabled()
        return True

    def _runtime_report(self, result):
        self.tool_details.setPlainText(json.dumps(result, indent=2, sort_keys=True))
        self.tool_status.setText("Runtime integrity checked. Capability probes do not establish native firmware qualification. Check runtime tools next.")

    def verify_runtime_pack(self):
        from firmavex.product.runtime_pack import active_tools
        self._local_operation(lambda: {"verified_tools": active_tools()}, self._runtime_report)

    def install_runtime_pack(self):
        from PySide6.QtWidgets import QInputDialog
        from firmavex.product.runtime_pack import install
        path = self._choose_path("Select trusted runtime pack", file_filter="Runtime ZIP (*.zip)")
        if not path:
            return
        digest, accepted = QInputDialog.getText(self, "Verify publisher checksum", "Paste the SHA-256 obtained separately from the trusted publisher. Installation executes tool capability probes. No official runtime pack is distributed yet.")
        if accepted:
            self._local_operation(lambda: install(Path(path), digest.strip()), self._runtime_report)

    def show_setup(self):
        if self._closing:
            return
        existing = getattr(self, '_setup_wizard', None)
        if existing is not None and existing.isVisible():
            if existing.isMinimized():
                existing.setWindowState(existing.windowState() & ~Qt.WindowMinimized)
            existing.raise_()
            existing.activateWindow()
            return
        if self.busy:
            return
        from .setup_wizard import SetupWizard
        self._setup_wizard = SetupWizard(self)
        self._setup_wizard.setAttribute(Qt.WA_DeleteOnClose)
        self._setup_wizard.finished.connect(lambda: setattr(self, "_setup_wizard", None))
        self._setup_wizard.open()

    def prepare_builtin_example(self):
        if self.busy or self._closing or not self._confirm_discard_editor('Open the built-in example'):
            return False
        output = self.data_root / 'examples' / _fresh_name('builtin-example')
        return self._start('prepare_example', {'output_dir': str(output)}, output=output)

    def check_tools(self):
        self._start("doctor", {})

    def build_example(self):
        if self.busy or self._closing or not self._confirm_discard_editor('Build and open the example'):
            return False
        output = self.data_root / "examples" / _fresh_name("example")
        return self._start("build_example", {"output_dir": str(output)}, output=output)

    def validate_configuration(self):
        self.save_configuration(lambda config, command_path: self._start("validate", {"config": str(command_path)}))

    def start_run(self):
        def saved(config, command_path):
            def ready(output):
                if self._start("run", {"config": str(command_path), "output_dir": str(output)}, output=output):
                    self._begin_execution(output, config.execution_budget, 'Search')
            self._local_operation(lambda: self.project.new_run_directory("run"), ready)
        self.save_configuration(saved)

    def observe_input(self):
        """Request one vector through the existing supervised ARM service."""
        if self.busy or self._closing or self.project is None:
            return False
        try:
            config = self.configuration()
            fields = self.observation_values_edit.text().split(',')
            values = tuple(int(field.strip(), 16 if field.strip().lower().startswith(
                ('0x', '+0x', '-0x')) else 10) for field in fields)
            if not config.input_space.accepts(values):
                raise ValueError('wrong shape or range')
        except (ValueError, ProductError) as exc:
            if isinstance(exc, ProductError):
                self._error(exc.to_dict())
            else:
                self._error({'category': 'invalid_input', 'message':
                    f'Enter exactly {len(config.input_symbols)} comma-separated integer values '
                    f'from {config.input_min} to {config.input_max}, in input-symbol order.'})
            return False

        def saved(_config, command_path):
            def ready(output):
                if self._start('observe', {'config': str(command_path), 'values': list(values),
                                          'output_dir': str(output)}, output=output):
                    self._begin_execution(output, 1, 'Observation', values=values)
            self._local_operation(lambda: self.project.new_run_directory('observation'), ready)
        return self.save_configuration(saved)

    def _begin_execution(self, output, budget, operation, *, values=None):
        """Select a newly admitted operation; prior saved evidence stays on disk."""
        self._clear_result_selection('No report export completed for this ' + operation.lower() + '.')
        self.active_run = Path(output)
        self._prepare_progress(budget)
        self.run_path_label.setText(str(output))
        self.outcome_label.setText(operation + ' in progress — no terminal result')
        if values is not None:
            self.trigger_label.setText('Requested input (one attempt): ' + json.dumps(values) +
                                       '\nTriggering input: unavailable')
        self.evidence_label.setText('Execution evidence: pending worker completion and cleanup')
        self.report_view.setPlainText(operation + ' requested. No completed execution or failure outcome is assumed.')
        self.navigation.setCurrentRow(2)
        self._refresh_enabled()

    def _prepare_progress(self, budget):
        self.progress_bar.setRange(0, budget)
        self.progress_bar.setValue(0)
        self.attempts_table.setRowCount(0)
        self.log.clear()
        self.accounting_label.setText("Charged attempts: 0 • completed observations: 0 • infrastructure failures: 0")
        self.progress_label.setText("Starting supervised worker. Inputs are injected only after firmware initialization.")

    def cancel_job(self):
        if self.controller.busy and self.controller.cancel():
            self.cancel_button.setEnabled(False)
            self.status_label.setText("Cancellation requested; waiting for debugger/process cleanup and saved accounting.")

    def _event(self, event):
        kind = event.get("kind")
        payload = event.get("payload", event)
        if kind == "accepted":
            self.log.appendPlainText("Worker accepted: " + str(payload.get("command", self._job)))
            return
        if kind not in {None, "progress"}:
            return
        if payload.get("type") == "trial_complete":
            accounting = payload.get("accounting") or {}
            count = accounting.get("attempted_executions", 0)
            self.progress_bar.setValue(count)
            self.accounting_label.setText(
                f"Charged attempts: {count} • completed observations: {accounting.get('successful_executions', 0)} "
                f"• infrastructure failures: {accounting.get('infrastructure_failures', 0)}"
            )
            feedback = payload.get("feedback") or {}
            observation_label = {"safe": "Condition not observed", "triggered": "Configured failure", "infrastructure_failure": "Infrastructure failure"}.get(feedback.get("status"), str(feedback.get("status", "unknown")))
            signature = feedback.get("execution_signature") or feedback.get("signature") or {}
            if self.attempts_table.rowCount() >= 500:
                self.attempts_table.removeRow(0)
            row = self.attempts_table.rowCount()
            self.attempts_table.insertRow(row)
            for column, text in enumerate((str(count), json.dumps(payload.get("input")), observation_label, str(signature.get("digest", signature.get("sha256", ""))))):
                self.attempts_table.setItem(row, column, QTableWidgetItem(text))
            self.attempts_table.scrollToBottom()
            self.progress_label.setText(f"Last observation: {observation_label} for {payload.get('input')}")
        else:
            stage = payload.get("stage") or payload.get("type") or "runtime event"
            self.progress_label.setText(str(stage).replace("_", " ").capitalize())
        self.log.appendPlainText(json.dumps(payload, sort_keys=True))

    def _result(self, result):
        command = self._job
        if command in {"doctor", "validate", "build_example", "prepare_example", "setup_runtime", "rollback_runtime", "runtime_history", "export"} and result.get("success") is False:
            self._error({"category": "operation_failed", "message": "The operation returned a failed result.", "details": result})
            return
        if command == "doctor":
            self.tool_details.setPlainText(_json(result))
            identities = result.get("tools", {}).get("identities", {})
            versions = " • ".join(str(identities[name].get("version", name)) for name in ("qemu", "gdb") if name in identities)
            platform_note = "Native firmware execution remains unsupported." if result.get("native_execution") == "unsupported" else "Guest compatibility is checked during execution."
            self.tool_status.setText((versions or "Runtime capability report received.") + "\n" + platform_note + " The built-in example requires no compiler.")
        elif command in {"setup_runtime", "runtime_history", "rollback_runtime"}:
            self._runtime_report(result)
        elif command == "validate":
            self.validation_text.setPlainText("Validation passed. Guest compatibility still requires execution.\n\n" + _json(result))
        elif command in {"build_example", "prepare_example"}:
            config = load_config(result["config_file"])
            root = self.data_root / "projects" / _fresh_name("example-project")
            # Controller is still completing cleanup. Import starts after idle.
            self._pending_example = (root, config)
            self.tool_details.setPlainText(("Verified example image prepared without compilation" if command == "prepare_example" else "Independent example compiled") + "; importing project after worker cleanup.\n\n" + _json(result))
        elif command in {"run", "observe", "restart", "reproduce"}:
            self.active_run = self._job_output
            self.inspection = None
            self._last_export = None
            self.export_status.setText('No report export completed for this result selection.')
            self._show_result(result)
        elif command in {"inspect", "recover"}:
            if command == 'inspect' and self._job_output is not None:
                if self.active_run != self._job_output or self.result_record != result.get('result'):
                    self._last_export = None
                    self.export_status.setText('No report export completed for this saved run selection.')
                self.active_run = self._job_output
            self.inspection = result
            self._show_result(result.get("result"), inspection=result)
        elif command == "export":
            destination = confirmed_export(result, self._job_output)
            if destination is None:
                self._error({'category': 'invalid_output', 'message': 'The worker did not confirm a completed export to the requested destination.', 'details': result})
                return
            self.status_label.setText("Export complete: " + str(destination))
            self._last_export = destination
            self.export_status.setText('Export complete: ' + str(destination) + '\nIncludes report.md, evidence.json and SHA256SUMS. Review private paths and diagnostics before publication.')
            self.log.appendPlainText("Report export: " + _json(result))
        if command != "export":
            self.status_label.setText("Operation finished; waiting for worker cleanup." if self.controller.busy else "Operation complete.")
        self._refresh_enabled()

    def _show_result(self, result, *, inspection=None):
        self.result_record = result
        self.run_path_label.setText(str(self.active_run) if self.active_run is not None else "No run selected")
        if result is None:
            self.outcome_label.setText("Incomplete run — no terminal result")
            self.trigger_label.setText("Triggering input: unavailable")
            self.evidence_label.setText("Inspect and explicitly recover interrupted state before restarting.")
            self.result_text.setPlainText(_json(inspection or {}))
            self.report_view.setPlainText("No terminal result exists. Unknown execution accounting remains unknown.")
        else:
            self.outcome_label.setText(str(result.get("outcome", result.get("state", "unknown"))).replace("_", " "))
            self.trigger_label.setText("Triggering input: " + json.dumps(result.get("triggering_input")))
            if result.get('operation') == 'observation':
                self.trigger_label.setText('Requested input (one attempt): ' +
                    json.dumps(result.get('observation_input')) + '\nTriggering input: ' +
                    json.dumps(result.get('triggering_input')))
            self.evidence_label.setText(
                "Measurement mode: " + str(result.get("measurement_mode", "unknown"))
                + " • execution evidence: " + str(result.get("execution_evidence", "unknown"))
                + " • state: " + str(result.get("state", "unknown"))
            )
            self.result_text.setPlainText(_json(inspection or result))
            self.report_view.setPlainText(_report(result) + "\n\n" + diagnosis(result))
            reproduction = arm_reproduction_summary(result)
            if reproduction:
                self.report_view.appendPlainText("\n" + reproduction)
            verification = (inspection or {}).get("accounting_verification", {})
            if verification.get("status") == "incomplete_receipts":
                self.evidence_label.setText(self.evidence_label.text() + " • execution verification failed: missing receipts")
        self.navigation.setCurrentRow(3)
        self._refresh_enabled()

    def _error(self, error):
        category = error.get("category", "unknown_error")
        message = error.get("message", "Operation failed.")
        self.status_label.setText(operation_error_text(error, operation=self._job))
        self.validation_text.setPlainText(_json(error))
        if self._checking_selected_firmware:
            self._checking_selected_firmware = False
            self.firmware_status.setText('Selected ELF static check failed: ' + str(message))
        if self._job == 'export':
            self._last_export = None
            self.export_status.setText('Export did not complete: ' + str(message) + '\nChoose a fresh writable parent folder and retry. Inspect any partial export separately.')
        if self._job == "doctor":
            self.tool_status.setText(f"Runtime check failed: {message} ({category}). See installation instructions for platform dependencies.")
        self.log.appendPlainText("ERROR " + _json(error))
        details = error.get("details") or {}
        partial = details.get("partial_result")
        if self._job in {"run", "observe", "restart", "reproduce"} and self._job_output is not None:
            self.active_run = self._job_output
            self.result_record = None
            self.inspection = None
            self._last_export = None
            self.export_status.setText('No report export completed for this failed operation. Inspect any retained records before exporting.')
        if type(partial) is dict and self._job != 'inspect':
            self.inspection = partial
            self._show_result(partial.get("result"), inspection=partial)
        elif self._job in {"run", "observe", "restart", "reproduce"} and self._job_output is not None:
            self.active_run = self._job_output
            self.run_path_label.setText(str(self.active_run))
            self.outcome_label.setText("Operation failed — inspect persisted records")
            self.trigger_label.setText('Triggering input: unavailable')
            self.evidence_label.setText('Execution evidence: unavailable until retained records are inspected')
            self.result_text.setPlainText(_json(error))
            self.report_view.setPlainText("Operation failed. Inspect retained records; no successful execution result is assumed.\n\n" + message)
            self.navigation.setCurrentRow(3)
        self._refresh_enabled()

    def _busy_changed(self, busy):
        self._refresh_enabled()

    def _idle(self):
        self._refresh_enabled()
        if not self.busy:
            self._job = None
            if self.status_label.text() == "Operation finished; waiting for worker cleanup.":
                self.status_label.setText("Operation complete. Results and retained evidence are available.")
        if self._closing and not self.busy:
            self.close()
            return
        pending = getattr(self, "_pending_example", None)
        if pending is not None and not self.busy:
            del self._pending_example
            root, config = pending
            self._local_operation(lambda: self._verified_project(DesktopProject.create(root, config.firmware, config)), self._adopt_project)

    def open_run(self, directory):
        if self.busy:
            return
        selected = Path(directory)
        return self._start("inspect", {"run_dir": str(selected)}, output=selected)

    def _pick_run(self):
        directory = self._choose_path("Open saved product run")
        if directory:
            self.open_run(directory)

    def inspect_current_run(self):
        if self.active_run is not None:
            self._start("inspect", {"run_dir": str(self.active_run)}, output=self.active_run)

    def _new_result_directory(self, kind):
        if self.project is not None:
            return self.project.new_run_directory(kind)
        return self.data_root / "runs" / _fresh_name(kind)

    def reproduce(self):
        if self.busy or self.active_run is None or not self.reproduce_button.isEnabled():
            return
        count = self.replay_spin.value()
        source = self.active_run
        def ready(output):
            if self._start("reproduce", {"run_dir": str(source), "output_dir": str(output), "attempts": count}, output=output):
                self._begin_execution(output, count, 'Reproduction')
        self._local_operation(lambda: self._new_result_directory("reproduction"), ready)

    def save_summary(self, extension):
        run, record = self.active_run, self.result_record
        if (extension not in self.summary_buttons or self.busy or self._closing
                or run is None or not can_share_arm(record, self.inspection)):
            return
        parent = self._choose_path('Choose a folder outside the run for a new ' + extension.upper() + ' summary')
        if (not parent or self.busy or self._closing or self.active_run != run
                or self.result_record is not record or not can_share_arm(record, self.inspection)):
            return
        destination = Path(parent) / (_fresh_name('firmavex-summary') + '.' + extension)
        try:
            saved = export_arm_summary(record, run, destination)
        except (ValueError, OSError, RuntimeError):
            self.status_label.setText('Summary export failed. Choose a writable folder outside the run. '
                                      'Do not share a partial file.')
            return
        self.status_label.setText('Summary saved. Review before sharing: ' + str(saved))

    def export_result(self):
        if self.busy or self.active_run is None:
            return
        source = self.active_run
        parent = self._choose_path("Choose parent folder for a new report export")
        if parent and self.active_run == source:
            self._last_export = None
            self.export_status.setText('Checking a new export destination. No completed export is confirmed.')
            self._refresh_enabled()
            try:
                output = _safe_root(Path(parent) / _fresh_name("firmavex-report"))
                self._start("export", {"run_dir": str(source), "output_dir": str(output)}, output=output)
            except (ProductError, ValueError, OSError) as exc:
                self.export_status.setText('Export did not complete: ' + str(exc) + '\nChoose a fresh writable parent folder; existing results remain unchanged.')
                self._error(exc.to_dict() if isinstance(exc, ProductError) else {'category': 'export_error', 'message': str(exc)})

    def open_export_folder(self):
        if self.busy or self._last_export is None:
            return False
        from firmavex.backends.security import checked_path
        selected = self._last_export
        def opened(path):
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                self.status_label.setText('The system file manager could not open the export. Use the displayed destination path.')
        return self._local_operation(lambda: checked_path(selected, directory=True), opened)

    def _confirm_run_action(self, title, message):
        source = self.active_run
        if self._closing or self.busy or source is None:
            return None
        choice = QMessageBox.question(
            self, title, message, QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        # The modal event loop can dispatch shutdown or a selection change.
        if choice != QMessageBox.Yes or self._closing or self.busy or self.active_run != source:
            return None
        return source

    def recover_current_run(self):
        source = self._confirm_run_action(
            "Explicit interrupted-state recovery",
            "This marks interrupted accounting without executing firmware. Unknown work remains unknown. "
            "Completed records are retained. Continue?",
        )
        if source is not None:
            self._start("recover", {"run_dir": str(source)})

    def restart_current_run(self):
        source = self._confirm_run_action(
            "Restart in a separate new run",
            "This restarts in a new run folder. Single-input observations repeat their requested vector; "
            "other runs restart the configured strategy from the beginning. "
            "Previously attempted firmware work can repeat. The old run is retained. Continue?",
        )
        if source is not None:
            budget = ((self.result_record or {}).get("accounting") or {}).get("execution_budget", self.budget_spin.value())
            def ready(output):
                if self._start("restart", {"run_dir": str(source), "output_dir": str(output)}, output=output):
                    self._begin_execution(output, budget, 'Restart')
            self._local_operation(lambda: self._new_result_directory("restart"), ready)

    def closeEvent(self, event: QCloseEvent):
        # Set this even on an idle close. A native picker or a queued setup
        # callback may return control after the main window has disappeared.
        self._closing = True
        if self._universal_window is not None:
            self._universal_window.close()
            if self._universal_window.busy:
                self.status_label.setText("Closing after backend cancellation, persistence, and worker cleanup…")
                event.ignore()
                return
        if self.busy:
            self.controller.shutdown()
            self.status_label.setText("Closing after cancellation, persistence, and worker cleanup…")
            self._refresh_enabled()
            event.ignore()
            return
        if not self.controller.shutdown():
            event.ignore()
            return
        # Hiding the owner alone does not exit a dialog's nested event loop.
        # Let setup finish any cancellation before dismissing its window.
        for dialog in self.findChildren(QDialog, options=Qt.FindDirectChildrenOnly):
            if dialog.isModal() and dialog.isVisible():
                dialog.reject()
        event.accept()

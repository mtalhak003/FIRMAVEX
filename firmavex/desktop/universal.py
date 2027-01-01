"""Capability-aware backend workspace, using only the supervised worker.

Saved jobs live in fresh directories outside the application. Opening this
window or reopening a record never runs a target. The original ARM project
editor remains available for its richer search configuration.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QHBoxLayout, QGridLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QPlainTextEdit, QProgressBar, QPushButton, QSpinBox,
    QScrollArea, QSizePolicy, QSplitter, QTabWidget, QVBoxLayout, QWidget,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView,
)

from firmavex.backends.api import profiles, request_to_dict, request_from_dict
from firmavex.product.errors import ProductError
from firmavex.product.presentation import summary, guidance
from .controller import DesktopController
from .diagnostics import arm_reproduction_summary, compiler_diagnostics, operation_error_text
from firmavex.product.diagnosis import diagnosis, inspect_artifact
from .projects import _safe_root, application_data_directory
from .workflow import confirmed_export, display_text, execution_request, result_context
from firmavex.product.run_review import outcome_category


_LABELS = {
    "cortex-m3-mps2": "ARM Cortex-M3 — bounded firmware search",
    "riscv32-virt": "RISC-V RV32 — one input-vector observation",
    "verilog-icarus": "Verilog / Icarus — testbench simulation",
}


def _preview(record: dict, *, session_only=False) -> str:
    # Most of a large artifact list never reaches the viewport. Stop encoding
    # after its visible prefix instead of retaining a second full JSON string.
    encoder = json.JSONEncoder(indent=2, sort_keys=True, ensure_ascii=False)
    parts = []
    remaining = 65536
    for chunk in encoder.iterencode(record):
        if len(chunk) > remaining:
            parts.append(chunk[:remaining])
            note = ('all bounded artifact rows remain in Verify evidence; no verification report was saved.'
                    if session_only else 'the complete record remains on disk.')
            parts.append('\n[Display truncated; ' + note + ']')
            break
        parts.append(chunk)
        remaining -= len(chunk)
    return ''.join(parts)


class UniversalWindow(QMainWindow):
    """One owned worker at a time; no firmware or HDL runs in the Qt process."""

    active_workspace_closing = Signal()
    arm_configuration_requested = Signal()
    runtime_setup_requested = Signal()

    def __init__(self, controller=None, *, data_root: Path | None = None, parent=None):
        super().__init__(parent)
        self.controller = controller or DesktopController(self)
        self.data_root = _safe_root(data_root or application_data_directory()) / "backend-workspace"
        self.active_run: Path | None = None
        self.record: dict | None = None
        self._job: str | None = None
        self._output: Path | None = None
        self._closing = False
        self._close_generation = 0
        self._ready = False
        self._example_source: str | None = None
        self._comparison_left: str | None = None
        self._saved_configuration = None
        self._loading_configuration = False
        self._associated_history = None
        self._arm_context = None
        self._verification_session = None
        self._history_summaries = {}
        self._listed_history_scope = None
        self._history_run_pending = False
        self._terminal_job_state = None
        self._cancellation_requested = False
        self.setWindowTitle("FIRMAVEX — processor and HDL backends")
        self.resize(1100, 760)
        self.setMinimumSize(760, 580)
        self._build()
        self.controller.event.connect(self._progress)
        self.controller.result.connect(self._result)
        self.controller.error.connect(self._error)
        self.controller.busy_changed.connect(self._refresh)
        self.controller.idle.connect(self._idle)
        self._profile_changed()
        self.refresh_history()

    @property
    def profile(self):
        return self.profile_combo.currentData()

    @property
    def busy(self):
        return self.controller.busy

    def _button(self, text, slot):
        button = QPushButton(text)
        button.clicked.connect(slot)
        return button

    def _build(self):
        body = QWidget()
        # Keep review controls reachable on short screens and with large fonts.
        self.workspace_scroll = QScrollArea()
        self.workspace_scroll.setWidgetResizable(True)
        self.workspace_scroll.setAccessibleName("Backend setup and saved evidence")
        self.workspace_scroll.setWidget(body)
        central = QWidget()
        column = QVBoxLayout(central)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.workspace_scroll, 1)
        self.setCentralWidget(central)
        layout = QVBoxLayout(body)
        self.notice = QLabel(
            "Local emulation and HDL simulation • trusted projects only • no hardware validation. "
            "These backends are not a security sandbox. Do not import hostile or unknown projects."
        )
        self.notice.setWordWrap(True)
        layout.addWidget(self.notice)
        from firmavex.product.capabilities import describe
        policy = describe()['support']
        self.platform_notice = QLabel('macOS desktop preview only — native unified execution is unsupported.' if policy['native_unified_execution'] == 'unsupported' else 'Qualified baseline examples: Windows x64 / Ubuntu x64. Selected tools require separate readiness and qualification checks.')
        self.platform_notice.setWordWrap(True)
        layout.addWidget(self.platform_notice)
        form = QFormLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.setAccessibleName("Backend and target")
        for profile, label in _LABELS.items():
            self.profile_combo.addItem(label, profile)
        self.profile_combo.currentIndexChanged.connect(self._profile_changed)
        form.addRow("Backend / target", self.profile_combo)
        self.capability_label = QLabel()
        self.capability_label.setWordWrap(True)
        form.addRow("Capabilities", self.capability_label)
        self.runtime_status_label = QLabel()
        self.runtime_status_label.setTextFormat(Qt.TextFormat.PlainText)
        self.runtime_status_label.setWordWrap(True)
        self.runtime_status_label.setAccessibleName('Selected backend runtime readiness')
        form.addRow('Runtime readiness', self.runtime_status_label)
        row = QWidget()
        source_layout = QHBoxLayout(row)
        source_layout.setContentsMargins(0, 0, 0, 0)
        self.source_edit = QLineEdit()
        self.source_edit.setAccessibleName("Project or input artifact path")
        self.source_edit.textChanged.connect(self._source_changed)
        self.browse_button = self._button("Browse…", self.pick_source)
        source_layout.addWidget(self.source_edit, 1)
        source_layout.addWidget(self.browse_button)
        self.source_label = QLabel("ARM project JSON")
        form.addRow(self.source_label, row)
        self.values_edit = QLineEdit("2, 1")
        self.values_edit.setAccessibleName("RV32 input vector")
        self.values_edit.textChanged.connect(self._refresh)
        self.values_label = QLabel("Two uint32 inputs (decimal or hex)")
        form.addRow(self.values_label, self.values_edit)
        self.timeout_spin = QDoubleSpinBox()
        self.timeout_spin.setRange(0.1, 3600)
        self.timeout_spin.setValue(10)
        self.timeout_spin.setSuffix(" s")
        self.timeout_spin.setAccessibleName("Execution wall-clock timeout")
        form.addRow("Wall-clock limit", self.timeout_spin)
        self.artifact_spin = QSpinBox()
        self.artifact_spin.setRange(1, 64)
        self.artifact_spin.setValue(16)
        self.artifact_spin.setSuffix(" MiB")
        form.addRow("Artifact byte limit", self.artifact_spin)
        self.trust_box = QCheckBox("I know and trust this project and its runtime tools; it is not hostile or unknown.")
        self.trust_box.setAccessibleName("Explicit trusted project acknowledgement")
        self.trust_box.toggled.connect(self._refresh)
        form.addRow(self.trust_box)
        layout.addLayout(form)
        self.configuration_panel = QWidget()
        configuration_layout = QVBoxLayout(self.configuration_panel)
        configuration_actions = QHBoxLayout()
        self.configuration_name = QLineEdit()
        self.configuration_name.setPlaceholderText('Name for a saved RV32 / Verilog configuration')
        self.source_edit.setToolTip('Use the Configurations tab to save and reopen custom RV32 / Verilog inputs.')
        self.configuration_name.setMaxLength(80)
        self.configurations = QComboBox()
        self.configurations.setAccessibleName('Saved backend configurations and revisions')
        self.configurations.currentIndexChanged.connect(self._refresh)
        configuration_actions.addWidget(self.configuration_name)
        configuration_actions.addWidget(self.configurations)
        configuration_layout.addLayout(configuration_actions)
        configuration_buttons = QGridLayout()
        self.configuration_save = self._button('Save named snapshot', self.save_named_configuration)
        self.configuration_list = self._button('List configurations', self.list_configurations)
        self.configuration_open = self._button('Open configuration', self.open_named_configuration)
        self.configuration_clear = self._button('Use unsaved form', self._configuration_edited)
        self.configuration_clear.setToolTip('Detach the saved selection, clear consent and show ordinary workspace history.')
        self.configuration_revision = self._button('Import new revision…', self.import_revision)
        self.preflight_button = self._button('Preflight (no execution)', self.preflight)
        for index, button in enumerate((self.configuration_save, self.configuration_list, self.configuration_open,
                                       self.configuration_revision, self.configuration_clear, self.preflight_button)):
            configuration_buttons.addWidget(button, index // 2, index % 2)
        configuration_layout.addLayout(configuration_buttons)
        self.configuration_context = QLabel('No saved configuration selected. ARM uses its existing project editor.')
        self.configuration_context.setTextFormat(Qt.TextFormat.PlainText)
        self.configuration_context.setWordWrap(True)
        configuration_layout.addWidget(self.configuration_context)
        configuration_layout.addStretch()
        self.timeout_spin.valueChanged.connect(self._configuration_edited)
        self.artifact_spin.valueChanged.connect(self._configuration_edited)
        self.values_edit.textChanged.connect(self._configuration_edited)

        actions = QHBoxLayout()
        self.check_button = self._button("Check runtime readiness", self.check_runtime)
        self.example_button = self._button("Prepare independent example", self.prepare_example)
        self.setup_button = self._button("Runtime setup / repair…", self.runtime_setup_requested.emit)
        self.arm_button = self._button("Open ARM search configuration", self.arm_configuration_requested.emit)
        self.run_button = self._button("Run selected method", self.execute)
        self.cancel_button = self._button("Cancel and clean up", self.cancel)
        for button in (self.check_button, self.setup_button, self.example_button, self.arm_button):
            actions.addWidget(button)
        layout.addLayout(actions)
        layout.addWidget(self.run_button)
        self.workflow_hint = QLabel()
        self.workflow_hint.setTextFormat(Qt.TextFormat.PlainText)
        self.workflow_hint.setWordWrap(True)
        self.workflow_hint.setAccessibleName('Next workflow step')
        layout.addWidget(self.workflow_hint)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1)
        self.progress_bar.setValue(0)
        self.progress_bar.setAccessibleName("Supervised job progress")
        layout.addWidget(self.progress_bar)
        self.job_state_label = QLabel('Idle. No target execution requested.')
        self.job_state_label.setTextFormat(Qt.TextFormat.PlainText)
        self.job_state_label.setWordWrap(True)
        self.job_state_label.setAccessibleName('Current supervised operation state')
        layout.addWidget(self.job_state_label)
        split = QSplitter()
        split.setChildrenCollapsible(False)
        split.setMinimumHeight(18 * self.fontMetrics().height())
        history_panel = QWidget()
        history_layout = QVBoxLayout(history_panel)
        history_layout.addWidget(QLabel("Saved job history — reopen without execution"))
        self.history_filter = QLineEdit()
        self.history_filter.setPlaceholderText('Filter saved run names…')
        self.history_filter.setAccessibleName('Filter saved run history')
        self.history_filter.setMaxLength(128)
        self.history_filter.textChanged.connect(self._filter_history)
        history_layout.addWidget(self.history_filter)
        self.outcome_filter = QComboBox()
        self.outcome_filter.setAccessibleName('Filter history by last inspected recorded outcome')
        for title, category in [('All outcomes', 'all'), ('Recorded failure observed', 'observed_failure'),
                                ('Passed / no failure recorded', 'no_failure'), ('Failed / inconsistent', 'failed'),
                                ('Cancelled', 'cancelled'), ('Unknown / incomplete / not inspected', 'unknown')]:
            self.outcome_filter.addItem(title, category)
        self.outcome_filter.currentIndexChanged.connect(self._filter_history)
        history_layout.addWidget(self.outcome_filter)
        self.history = QListWidget()
        self.history.setAccessibleName("Persistent backend job history")
        self.history.itemDoubleClicked.connect(self.open_history_item)
        self.history.itemSelectionChanged.connect(self._refresh)
        history_layout.addWidget(self.history)
        self.history_hint = QLabel()
        self.history_hint.setWordWrap(True)
        history_layout.addWidget(self.history_hint)
        history_actions = QHBoxLayout()
        self.history_refresh_button = self._button("Refresh", self.refresh_history)
        self.history_refresh_button.setToolTip(
            "Reload run folders, including changes made outside this window. Clears inspected summaries.")
        self.open_button = self._button("Open saved run…", self.pick_run)
        self.open_selected_button = self._button('Open selected', self.open_selected_history)
        history_actions.addWidget(self.open_selected_button)
        history_actions.addWidget(self.history_refresh_button)
        history_actions.addWidget(self.open_button)
        history_layout.addLayout(history_actions)
        review_actions = QHBoxLayout()
        self.history_summary_button = self._button('Inspect summaries (up to 50)', self.inspect_history_summaries)
        self.pin_button = self._button('Set left run', self.pin_comparison)
        self.compare_button = self._button('Compare with left', self.compare_selected)
        for button in (self.history_summary_button, self.pin_button, self.compare_button):
            review_actions.addWidget(button)
        history_layout.addLayout(review_actions)
        self.verify_button = self._button('Verify selected evidence', self.verify_selected)
        history_layout.addWidget(self.verify_button)
        self.verification_include_input = QCheckBox('Include retained RV32/Verilog input')
        self.verification_include_input.setToolTip('Also check retained firmware.elf or testbench.v against its recorded size and SHA-256. Applies only to RV32/Verilog archives; missing evidence cannot be verified.')
        history_layout.addWidget(self.verification_include_input)
        verification_hint = QLabel('Default: listed artifacts only. ARM wrapper checks do not inspect nested receipts. Use Verify folder to select arm-run manually for registered ARM artifact checks; this does not reconcile receipt/accounting records.')
        verification_hint.setWordWrap(True)
        history_layout.addWidget(verification_hint)
        self.comparison_hint = QLabel('Select two different saved runs: mark the left, then select the right. Comparison never executes them.')
        self.comparison_hint.setTextFormat(Qt.TextFormat.PlainText)
        self.comparison_hint.setWordWrap(True)
        history_layout.addWidget(self.comparison_hint)
        folder_actions = QHBoxLayout()
        self.left_folder_button = self._button('Choose left folder…', self.pick_comparison_left)
        self.right_folder_button = self._button('Compare folder…', self.pick_comparison_right)
        folder_actions.addWidget(self.left_folder_button)
        folder_actions.addWidget(self.right_folder_button)
        history_layout.addLayout(folder_actions)
        self.history_scroll = QScrollArea()
        self.history_scroll.setWidgetResizable(True)
        self.history_scroll.setAccessibleName('Scrollable saved-run history and review controls')
        self.history_scroll.setWidget(history_panel)
        split.addWidget(self.history_scroll)
        self.tabs = QTabWidget()
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.result_context_label = QLabel('No saved result selected. Opening history never executes a target.')
        self.result_context_label.setTextFormat(Qt.TextFormat.PlainText)
        self.result_context_label.setWordWrap(True)
        self.result_context_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.result_context_label)
        self.result_view = QPlainTextEdit()
        self.result_view.setReadOnly(True)
        self.result_view.setAccessibleName("Backend result and execution evidence")
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(1000)
        self.log_view.setAccessibleName("Live worker progress and diagnostics")
        self.summary_view = QPlainTextEdit()
        self.summary_view.setReadOnly(True)
        self.summary_view.setAccessibleName("Readable result explanation and limitations")
        self.tabs.addTab(self.summary_view, "Summary")
        self.tabs.addTab(self.result_view, "Result / evidence")
        self.tabs.addTab(self.log_view, "Progress / logs")
        self.artifact_button = self._button('Inspect diagnostic file…', self.pick_diagnostic_artifact)
        layout.addWidget(self.artifact_button)
        self.artifact_view = QPlainTextEdit()
        self.artifact_view.setReadOnly(True)
        self.artifact_view.setAccessibleName('Bounded read-only diagnostic artifact metadata and excerpts')
        self.tabs.addTab(self.artifact_view, 'Diagnostic artifact')
        self.operation_view = QPlainTextEdit()
        self.operation_view.setReadOnly(True)
        self.operation_view.setAccessibleName('Runtime, preparation and export details')
        self.operation_view.setPlaceholderText('Runtime checks, example preparation and export details appear here.')
        self.tabs.addTab(self.operation_view, 'Operation details')
        from .regression import RegressionPanel
        self.regression_panel = RegressionPanel(self)
        self.tabs.addTab(self.regression_panel, 'Regression test sets')
        comparison_panel = QWidget()
        comparison_layout = QVBoxLayout(comparison_panel)
        self.comparison_scope = QLabel('Choose two saved backend or standalone ARM run folders. Comparison never executes them.')
        self.comparison_scope.setTextFormat(Qt.TextFormat.PlainText)
        self.comparison_scope.setWordWrap(True)
        comparison_layout.addWidget(self.comparison_scope)
        self.comparison_view = QTableWidget(0, 4)
        self.comparison_view.setHorizontalHeaderLabels(['Field', 'Left run', 'Right run', 'Comparison'])
        self.comparison_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.comparison_view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.comparison_view.verticalHeader().hide()
        self.comparison_view.setWordWrap(True)
        self.comparison_view.setAccessibleName('Read-only saved-run comparison')
        comparison_layout.addWidget(self.comparison_view)
        self.comparison_panel = comparison_panel
        self.tabs.addTab(comparison_panel, 'Compare saved runs')
        self.verification_panel = QScrollArea()
        self.verification_panel.setWidgetResizable(True)
        self.verification_panel.setAccessibleName('Verification details and artifact checks')
        verification_body = QWidget()
        self.verification_panel.setWidget(verification_body)
        verification_layout = QVBoxLayout(verification_body)
        self.verification_target = QLabel('No verification folder selected')
        self.verification_target.setTextFormat(Qt.TextFormat.PlainText)
        self.verification_target.setWordWrap(True)
        verification_layout.addWidget(self.verification_target)
        self.verification_provenance = QLabel('No completed verification session. Freshness: unknown.')
        self.verification_provenance.setTextFormat(Qt.TextFormat.PlainText)
        self.verification_provenance.setWordWrap(True)
        verification_layout.addWidget(self.verification_provenance)
        session_actions = QHBoxLayout()
        self.freshness_button = QPushButton('Check for changes')
        self.verification_export_button = QPushButton('Export verification report…')
        self.freshness_button.clicked.connect(self.check_verification_changes)
        self.verification_export_button.clicked.connect(self.export_verification_report)
        session_actions.addWidget(self.freshness_button)
        session_actions.addWidget(self.verification_export_button)
        verification_layout.addLayout(session_actions)
        self.verification_label = QLabel('Select a run or choose a folder to check its supported artifacts without execution. Hash matches are not authenticity or execution proof.')
        self.verification_label.setTextFormat(Qt.TextFormat.PlainText)
        self.verification_label.setWordWrap(True)
        verification_layout.addWidget(self.verification_label)
        self.verification_progress = QProgressBar()
        self.verification_progress.setRange(0, 1)
        self.verification_progress.setValue(0)
        self.verification_progress.setTextVisible(False)
        self.verification_progress.setAccessibleName('Artifact verification progress')
        verification_layout.addWidget(self.verification_progress)
        self.verification_table = QTableWidget(0, 2)
        self.verification_table.setHorizontalHeaderLabels(['Artifact', 'Check outcome'])
        self.verification_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.verification_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.verification_table.setAccessibleName('Per-artifact evidence verification results')
        self.verification_table.setMinimumHeight(
            self.verification_table.horizontalHeader().sizeHint().height()
            + 3 * self.verification_table.verticalHeader().defaultSectionSize())
        verification_layout.addWidget(self.verification_table)
        self.tabs.addTab(self.verification_panel, 'Verify evidence')
        self.summary_view.setPlaceholderText('Prepare a trusted example or open a saved run to review its outcome here.')
        self.tabs.addTab(self.configuration_panel, 'Configurations')
        split.addWidget(self.tabs)
        split.setStretchFactor(1, 2)
        layout.addWidget(split, 1)
        exports = QHBoxLayout()
        self.reproduce_button = self._button("Reproduce saved observation", self.reproduce)
        self.export_button = self._button("Export report, logs and waveforms…", self.export)
        exports.addWidget(self.reproduce_button)
        exports.addWidget(self.export_button)
        self.summary_buttons = {}
        for extension in ("html", "pdf"):
            button = self._button(extension.upper() + "…",
                                  lambda checked=False, ext=extension: self.save_summary(ext))
            button.setAccessibleName("Save " + extension.upper() + " summary of selected result")
            button.setToolTip("Local snapshot with outcome, target, timing, environment and input hash "
                              "when available. No paths, logs, input values or source. No re-verification.")
            self.summary_buttons[extension] = button
            exports.addWidget(button)
        layout.addLayout(exports)
        self.export_feedback_label = QLabel('Export creates a fresh report folder; opening or exporting saved evidence does not execute a target.')
        self.export_feedback_label.setTextFormat(Qt.TextFormat.PlainText)
        self.export_feedback_label.setWordWrap(True)
        self.export_feedback_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.export_feedback_label.setAccessibleName('Report export destination and outcome')
        layout.addWidget(self.export_feedback_label)
        self.status_label = QLabel("Ready. Runtime checking and example preparation do not execute a target.")
        self.status_label.setTextFormat(Qt.TextFormat.PlainText)
        self.status_label.setWordWrap(True)
        # Let feedback wrap above the status bar. Changing its line count
        # must not move Verify, Cancel or Close under a stationary pointer.
        self.status_label.setContentsMargins(6, 2, 6, 0)
        self.status_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        column.addWidget(self.status_label)
        # A folder check needs no history selection. Keep it outside both scroll areas.
        self.verify_folder_button = self._button('Verify folder…', self.verify_folder)
        self.verify_folder_button.setShortcut('Alt+V')
        self.verify_folder_button.setToolTip(
            'Choose a saved evidence folder to check without executing a target (Alt+V).')
        self.statusBar().addPermanentWidget(self.verify_folder_button)
        self.statusBar().addPermanentWidget(self.cancel_button)
        self.close_button = self._button("Close workspace", self.close)
        self.close_button.setShortcut("Ctrl+W")
        self.close_button.setToolTip("Return to the main window after the active operation finishes.")
        self.statusBar().addPermanentWidget(self.close_button)

    @Slot()
    def _profile_changed(self):
        self._configuration_edited()
        self._runtime_unchecked()
        self._example_source = None
        self.trust_box.setChecked(False)
        profile = profiles[self.profile]
        self.capability_label.setText(
            f"{profile.architecture}; method: {', '.join(profile.capabilities.methods)}; "
            f"input: {profile.capabilities.input_kind}; "
            f"waveforms: {'yes' if profile.capabilities.waveforms else 'no'}. "
            "Runtime availability is checked separately from native qualification. "
            + ({"cortex-m3-mps2": "QEMU mps2-an385; symbolized Cortex-M3 ELF and ready/completion bindings required.",
                "riscv32-virt": "QEMU virt; RV32IM ELF with the documented two-input symbol contract required.",
                "verilog-icarus": "One self-contained ASCII testbench; no synthesis, VHDL or physical FPGA support."}[self.profile])
        )
        self.source_label.setText({"cortex-m3-mps2": "Existing ARM project JSON", "riscv32-virt": "Compatible RV32 ELF", "verilog-icarus": "Self-contained Verilog testbench"}[self.profile])
        self.source_edit.setPlaceholderText({
            'cortex-m3-mps2': 'Choose an existing ARM project .json; import ELF files in the ARM editor',
            'riscv32-virt': 'Choose RV32IM ELF for QEMU virt with the documented input/completion symbols',
            'verilog-icarus': 'Choose one self-contained ASCII .v or .sv testbench',
        }[self.profile])
        self.values_edit.setVisible(self.profile == "riscv32-virt")
        self.values_label.setVisible(self.profile == "riscv32-virt")
        self.arm_button.setVisible(self.profile == "cortex-m3-mps2")
        self.timeout_spin.setEnabled(self.profile != "cortex-m3-mps2")
        self.artifact_spin.setEnabled(self.profile != "cortex-m3-mps2")
        self.source_edit.clear()
        self._refresh()

    def _runtime_unchecked(self):
        self._ready = False
        self.runtime_status_label.setText('Not checked for ' + profiles[self.profile].architecture +
            '. Required tools: ' + ', '.join(profiles[self.profile].tool_names) +
            '. Check runtime readiness; availability is not native qualification.')

    @Slot(str)
    def _source_changed(self, text):
        self._configuration_edited()
        if self._example_source != text:
            self._example_source = None
            self.trust_box.setChecked(False)
        self._refresh()

    def _configuration_edited(self, *_):
        if self._loading_configuration:
            return
        had_scope = self._associated_history is not None
        self._saved_configuration = None
        self._associated_history = None
        self._arm_context = None
        self.trust_box.setChecked(False)
        self.configuration_context.setText('Unsaved form uses the displayed settings and default memory/log limits. Save a named snapshot or explicitly select an ARM project configuration.')
        if had_scope and not self.busy:
            self.refresh_history()
        self._refresh()

    def select_arm_context(self, context):
        if self.busy:
            return False
        self._loading_configuration = True
        try:
            self.profile_combo.setCurrentIndex(self.profile_combo.findData('cortex-m3-mps2'))
            self.source_edit.setText(context['source'])
            self._arm_context = context
            self._saved_configuration = None
            self._associated_history = Path(context['project']) / 'runs'
            self.trust_box.setChecked(False)
            self._runtime_unchecked()
            self.configuration_context.setText('Selected ARM configuration: ' + display_text(context['source'], 500) +
                ' · SHA-256 ' + context['sha256'] + '. Navigation does not execute it.')
        finally:
            self._loading_configuration = False
        self.refresh_history()

    def _apply_configuration(self, record):
        request = record['request']
        self._loading_configuration = True
        try:
            self.profile_combo.setCurrentIndex(self.profile_combo.findData(request['profile']))
            self.source_edit.setText(request['source'])
            self.values_edit.setText(', '.join(str(v) for v in request['values']))
            self.timeout_spin.setValue(request['limits']['timeout_seconds'])
            self.artifact_spin.setValue(request['limits']['artifact_bytes'] // (1024 * 1024))
            self.configuration_name.setText(record['name'])
            self._saved_configuration = record
            index = self.configurations.findData(record['configuration'])
            if index < 0:
                self.configurations.addItem(display_text(record['name'], 80) + ' · ' + request['profile'] + ' · ' + record['identity'][:12], record['configuration'])
                index = self.configurations.count() - 1
            self.configurations.setCurrentIndex(index)
            self._arm_context = None
            self._associated_history = Path(record['configuration']) / 'runs'
            self._runtime_unchecked()
            self.trust_box.setChecked(False)
            self._example_source = None
            self.configuration_context.setText('Selected ' + display_text(record['name'], 80) + ' · ' + record['identity'][:16] +
                ' · input SHA-256 ' + record['input_sha256'] +
                '. Saved limits: ' + str(request['limits']['timeout_seconds']) + ' s, artifacts ' + str(request['limits']['artifact_bytes']) +
                ' bytes, memory ' + str(request['limits']['memory_bytes']) + ' bytes, logs ' + str(request['limits']['log_bytes']) +
                ' bytes. Recorded origin: ' + display_text(record.get('origin', 'unavailable'), 200) +
                '. ' + display_text(record.get('note', ''), 400))
        finally:
            self._loading_configuration = False

    def preflight(self):
        try:
            payload = {'request': request_to_dict(self._request())}
            if self._saved_configuration is not None:
                payload['configuration'] = self._saved_configuration['configuration']
            elif self._arm_context is not None:
                payload.update(input_sha256=self._arm_context['sha256'], firmware_sha256=self._arm_context['firmware_sha256'])
            self._start('backend_preflight', payload)
        except (ValueError, OSError, ProductError) as exc:
            self._local_error(exc)

    def list_configurations(self):
        self._start('backend_configurations', {'action': 'list', 'root': str(self.data_root / 'configurations')})

    def open_named_configuration(self):
        path = self.configurations.currentData()
        if path:
            self._start('backend_configurations', {'action': 'open', 'configuration': path})

    def save_named_configuration(self):
        try:
            payload = {'action': 'save', 'root': str(self.data_root / 'configurations'),
                'name': self.configuration_name.text(), 'request': request_to_dict(self._request())}
            if self._saved_configuration is not None:
                payload.update(action='revise', configuration=self._saved_configuration['configuration'])
            self._start('backend_configurations', payload)
        except (ValueError, OSError, ProductError) as exc:
            self._local_error(exc)

    def import_revision(self):
        saved = self._saved_configuration
        if self.busy or saved is None:
            return
        path = self._choose_file('Import a new build into a separate immutable revision')
        if not path or self._saved_configuration is not saved:
            return
        request = dict(saved['request'], source=path)
        self._start('backend_configurations', {'action': 'revise', 'root': str(self.data_root / 'configurations'),
            'name': self.configuration_name.text(), 'request': request,
            'configuration': saved['configuration']})

    def _fresh(self, category):
        root = (self._associated_history if category == 'runs' and self._associated_history is not None else self.data_root / category)
        root.mkdir(parents=True, exist_ok=True)
        return root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:12])

    def _start(self, command, payload, *, output=None):
        if self.busy or self._closing:
            return False
        previous_result = (self.active_run, self.record, self.summary_view.toPlainText(),
                           self.result_view.toPlainText(), self.result_context_label.text(),
                           self.export_feedback_label.text())
        self._job, self._output = command, output
        self._terminal_job_state = None
        self._cancellation_requested = False
        labels = {'backend_check': 'Checking selected runtime tools; no target execution',
                  'backend_prepare': 'Preparing independent example; no target execution',
                  'backend_execute': 'Testing selected backend', 'backend_configuration_execute': 'Testing saved configuration',
                  'backend_reproduce': 'Reproducing saved observation in a fresh run',
                  'backend_inspect': 'Opening saved evidence; no target execution',
                  'backend_export': 'Exporting saved evidence into a fresh folder; no target execution'}
        self.job_state_label.setText(labels.get(command, 'Running supervised operation') + '…')
        if command == 'backend_export':
            self.export_feedback_label.setText('Export in progress. Waiting for the worker to confirm the destination and files.')
        if command == 'backend_compare':
            self.comparison_view.setRowCount(0)
            self.comparison_scope.setText('Comparison in progress. Previous values cleared; cancellation does not produce a comparison.')
        if command in {'backend_execute', 'backend_configuration_execute', 'backend_reproduce'}:
            self.summary_view.clear()
            self.result_view.clear()
            self.result_context_label.setText('Waiting for a validated result; no saved outcome is displayed.')
        if command in {"backend_execute", "backend_configuration_execute", "backend_reproduce"}:
            self.active_run, self.record = output, None
            self.result_view.clear()
            self.export_feedback_label.setText('No report export completed for this new run. Wait for its result before exporting saved evidence.')
        if command not in {'backend_verify', 'backend_verification_review'}:
            self.log_view.clear()
        self.status_label.setText("Running supervised job; waiting for confirmed completion and cleanup…")
        if not self.controller.start(command, payload):
            error_reported = self._job is None
            self._job = None
            self.active_run, self.record, explanation, evidence, context, export_feedback = previous_result
            self.summary_view.setPlainText(explanation)
            self.result_view.setPlainText(evidence)
            self.result_context_label.setText(context)
            self.export_feedback_label.setText(export_feedback)
            self._terminal_job_state = ('Operation not started. The previous result remains selected; retry after the worker is idle.', False)
            if command == 'backend_export':
                self.export_feedback_label.setText('Export not started. No completed export is confirmed; the saved result remains selected.')
            if command == 'backend_check':
                self._ready = False
                self.runtime_status_label.setText('Runtime check not started. Retry when the worker is idle; readiness is not established.')
            if not error_reported:
                self.status_label.setText('Operation not started. Retry after the worker is idle; the previous saved result remains selected.')
            self._refresh()
            return False
        # An admitted run can leave a folder even on cancellation or failure.
        # Keep this pending across chained jobs until the next actual listing.
        if command in {"backend_execute", "backend_configuration_execute", "backend_reproduce"}:
            self._history_run_pending = True
        # Only replace the last session after admission. Protocol validation
        # can emit a synchronous error and return False without starting a job.
        if command == 'backend_verify':
            self._verification_session = {'provenance': {
                'archive': payload['run_dir'], 'started_at': datetime.now(timezone.utc).isoformat(),
                'scope': 'Unavailable until worker completion'}}
            self.verification_provenance.setText('Verification in progress. Freshness: unknown.')
            self.verification_table.setRowCount(0)
            self.verification_target.setText('Verification folder: ' + display_text(payload.get('run_dir', 'unavailable'), 500))
            self.verification_label.setText('Inspecting archive; artifact count is not known yet. Cancel stops verification without changing saved files.')
            self.verification_progress.setRange(0, 0)
            self.verification_progress.setTextVisible(False)
            self.tabs.setCurrentWidget(self.verification_panel)
            self.verification_panel.verticalScrollBar().setValue(0)
            self.workspace_scroll.ensureWidgetVisible(self.tabs, 0, 6)
        return True

    @Slot()
    def check_runtime(self):
        if self.busy or self._closing:
            return
        self._ready = False
        self.runtime_status_label.setText('Checking ' + profiles[self.profile].architecture +
            ' runtime tools. No target execution; compatibility and admission are checked separately.')
        self._start("backend_check", {"profile": self.profile})

    @Slot()
    def prepare_example(self):
        if self.busy:
            return
        try:
            output = self._fresh("examples")
            self._start("backend_prepare", {"profile": self.profile, "output_dir": str(output)}, output=output)
        except (ValueError, OSError, ProductError) as exc:
            self._local_error(exc)

    @Slot()
    def execute(self):
        if self.busy:
            return
        try:
            if not self._ready:
                raise ValueError("Check runtime readiness first; probes do not establish native qualification.")
            trust = self._trust()
            request = self._request()
            output = self._fresh("runs")
            if self._saved_configuration is not None:
                self._start('backend_configuration_execute', {'configuration': self._saved_configuration['configuration'],
                    'output_dir': str(output), 'trust': trust}, output=output)
            else:
                payload = {'request': request_to_dict(request), 'output_dir': str(output), 'trust': trust}
                if self._arm_context is not None:
                    payload['input_sha256'] = self._arm_context['sha256']
                    payload['firmware_sha256'] = self._arm_context['firmware_sha256']
                self._start('backend_execute', payload, output=output)
        except (ValueError, OSError, ProductError) as exc:
            self._local_error(exc)

    def _trust(self):
        if not self.trust_box.isChecked():
            raise ValueError("Unknown or untrusted workloads are rejected. Explicitly acknowledge a trusted project.")
        return "trusted_example" if self._example_source == self.source_edit.text() else "trusted_project"

    def _request(self):
        if self._saved_configuration is not None:
            return request_from_dict(self._saved_configuration['request'])
        return execution_request(self.profile, self.source_edit.text(), self.values_edit.text(),
                                 self.timeout_spin.value(), self.artifact_spin.value())

    @Slot()
    def cancel(self):
        if self.controller.cancel():
            self._cancellation_requested = True
            self.job_state_label.setText('Cancellation requested. Waiting for the background task and owned cleanup; no passing outcome is implied.')
            if self._job == 'backend_verification_review':
                self.status_label.setText('Cancellation requested; waiting for metadata checks and worker cleanup. A report write already started may complete.')
            else:
                self.status_label.setText('Cancellation requested; waiting for file checks to stop and worker cleanup. Saved evidence stays unchanged.' if self._job == 'backend_verify' else "Cancellation requested; waiting for persistence and process-tree cleanup…")
            self.cancel_button.setEnabled(False)

    @Slot()
    def pick_source(self):
        filters = {"cortex-m3-mps2": "ARM project (*.json)", "riscv32-virt": "RV32 ELF (*.elf)", "verilog-icarus": "Verilog testbench (*.v *.sv)"}
        profile = self.profile
        path = self._choose_file("Select trusted project input", filters[profile])
        if path and self.profile == profile:
            self.source_edit.setText(path)

    def _choose_directory(self, title):
        return self._choose_path(lambda: QFileDialog.getExistingDirectory(self, title))

    def _choose_file(self, title, filters="", *, allow_busy=False):
        return self._choose_path(lambda: QFileDialog.getOpenFileName(self, title, "", filters)[0],
                                 allow_busy=allow_busy)

    def _choose_path(self, picker, *, allow_busy=False):
        # A native dialog can dispatch events while this call is suspended.
        # The retained workspace may even be visible again by the time it returns.
        if self._closing or (self.busy and not allow_busy):
            return ""
        generation = self._close_generation
        path = picker()
        if generation != self._close_generation or self._closing or (self.busy and not allow_busy):
            return ""
        return path

    @Slot()
    def pick_run(self):
        directory = self._choose_directory("Open saved backend run without executing it")
        if directory:
            self.inspect(Path(directory))

    def inspect(self, directory):
        if self._start("backend_inspect", {"run_dir": str(directory)}, output=Path(directory)):
            self._example_source = None
            self.trust_box.setChecked(False)

    @Slot(QListWidgetItem)
    def open_history_item(self, item):
        if item is not None and not item.isHidden():
            self.inspect(Path(item.data(Qt.ItemDataRole.UserRole)))

    @Slot()
    def open_selected_history(self):
        self.open_history_item(self.history.currentItem())

    def inspect_history_summaries(self):
        paths = [self.history.item(i).data(Qt.ItemDataRole.UserRole) for i in range(self.history.count())
                 if self.history_filter.text().casefold() in Path(self.history.item(i).data(Qt.ItemDataRole.UserRole)).name.casefold()][:50]
        if paths:
            self._start('backend_history', {'run_dirs': paths})

    def pick_diagnostic_artifact(self):
        path = self._choose_file('Inspect retained log or VCD without execution',
                                 'Diagnostic artifacts (*.log *.txt *.out *.err *.vcd)', allow_busy=True)
        if path:
            self.artifact_view.setPlainText(inspect_artifact(path))
            self.tabs.setCurrentWidget(self.artifact_view)

    def pin_comparison(self):
        item = self.history.currentItem()
        if not self.busy and item is not None and not item.isHidden():
            self._comparison_left = item.data(Qt.ItemDataRole.UserRole)
            self.comparison_hint.setText('Left run: ' + display_text(self._comparison_left, 200) + '. Select a different right run, then Compare. Both are re-inspected.')
            self._refresh()

    def pick_comparison_left(self):
        if self.busy:
            return
        folder = self._choose_directory('Choose left saved backend or standalone ARM run')
        if folder:
            self._comparison_left = folder
            self.comparison_hint.setText('Left run: ' + display_text(folder, 200) + '. Choose another folder or select a right run.')
            self._refresh()

    def pick_comparison_right(self):
        if self.busy or not self._comparison_left:
            return
        folder = self._choose_directory('Choose right saved backend or standalone ARM run')
        if folder:
            self._start('backend_compare', {'left': self._comparison_left, 'right': folder})

    def compare_selected(self):
        item = self.history.currentItem()
        right = item.data(Qt.ItemDataRole.UserRole) if item is not None and not item.isHidden() else None
        if self._comparison_left and right and right != self._comparison_left:
            self._start('backend_compare', {'left': self._comparison_left, 'right': right})

    def verify_selected(self):
        item = self.history.currentItem()
        if item is not None and not item.isHidden():
            self._start('backend_verify', self._verification_payload(item.data(Qt.ItemDataRole.UserRole)))

    def _verification_payload(self, folder):
        payload = {'run_dir': folder}
        if self.verification_include_input.isChecked():
            payload['include_input'] = True
        return payload

    def verify_folder(self):
        if self.busy:
            return
        folder = self._choose_directory('Verify saved evidence without execution')
        if folder:
            self._start('backend_verify', self._verification_payload(folder))

    def _show_verification_provenance(self):
        session = self._verification_session or {}
        provenance = session.get('provenance', {})
        freshness = session.get('freshness', {})
        self.verification_provenance.setText(
            'Session observation: ' + display_text(provenance.get('started_at', 'unavailable'), 80) +
            ' to ' + display_text(provenance.get('finished_at', 'unavailable'), 80) +
            ' | ' + display_text(provenance.get('scope', 'unavailable'), 160) +
            ' | ' + display_text(provenance.get('completion', 'unknown'), 80) +
            (' (partial)' if provenance.get('partial') else '') +
            '\nFreshness: ' + display_text(freshness.get('state', 'unknown'), 80) +
            ' at ' + display_text(freshness.get('checked_at', 'not checked'), 80) +
            '. Metadata observations do not reverify bytes or prove authenticity or execution.')

    def check_verification_changes(self):
        if self._verification_session is not None:
            self._start('backend_verification_review', {'session': self._verification_session})

    def export_verification_report(self):
        session = self._verification_session
        if self.busy or session is None:
            return
        parent = self._choose_directory('Choose a report parent outside original evidence storage')
        if parent and self._verification_session is session:
            destination = Path(parent) / ('firmavex-verification-' + uuid4().hex[:12])
            self._start('backend_verification_review', {'session': session, 'output_dir': str(destination)})

    def _verification_update(self, payload):
        if 'items' in payload:
            rows = payload['items'][:256]
            self.verification_table.setRowCount(len(rows))
            for index, item in enumerate(rows):
                self._verification_row(index, item)
        elif type(payload.get('index')) is int and 0 <= payload['index'] < self.verification_table.rowCount():
            self._verification_row(payload['index'], payload['item'])
        total, completed = payload.get('total'), payload.get('completed', 0)
        self.verification_progress.setTextVisible(type(total) is int and total > 0)
        if type(total) is int and total > 0:
            self.verification_progress.setRange(0, total)
            self.verification_progress.setValue(completed)
        elif payload.get('status') is None:
            self.verification_progress.setRange(0, 0)
        else:
            self.verification_progress.setRange(0, 1)
            self.verification_progress.setValue(0)
        phase = display_text(payload.get('status') or payload.get('phase', 'verification'), 80)
        count = f'{completed} of {total} artifact checks finished' if type(total) is int else 'Artifact total unavailable'
        self.verification_label.setText(phase + ' — ' + count + '. ' + display_text(payload.get('diagnostic', 'Pending and cancelled work is not verified.'), 600))

    def _verification_row(self, index, row):
        for column, key in enumerate(('name', 'state')):
            self.verification_table.setItem(index, column, QTableWidgetItem(display_text(row.get(key, 'unavailable'), 160)))

    @Slot()
    def _filter_history(self):
        query = self.history_filter.text().casefold()
        visible = 0
        for index in range(self.history.count()):
            item = self.history.item(index)
            path = item.data(Qt.ItemDataRole.UserRole)
            category = self.outcome_filter.currentData()
            matches = category == 'all' or outcome_category(self._history_summaries.get(path, {})) == category
            item.setHidden(query not in Path(path).name.casefold() or not matches)
            visible += not item.isHidden()
        if not self.history.count():
            message = 'No saved jobs in the selected configuration scope yet. Run a trusted project or use Open saved run to inspect another folder.'
        elif not visible:
            message = 'No matching run names or inspected outcomes. Inspect summaries for matching names, or clear the filters.'
        else:
            message = f'{visible} of {self.history.count()} listed runs. Outcomes reflect the last inspection; inspect summaries to update. Up to 1000 entries are listed.'
        self.history_hint.setText(message)
        self._refresh()

    @Slot()
    def refresh_history(self, *, preserve_summaries=False):
        if self.busy:
            return
        self._listed_history_scope = self._associated_history
        self._history_run_pending = False
        if not preserve_summaries:
            self._history_summaries.clear()
        selected = self.history.currentItem()
        selected_path = selected.data(Qt.ItemDataRole.UserRole) if selected else None
        self.history.clear()
        root = self._associated_history if self._associated_history is not None else self.data_root / "runs"
        try:
            if root.is_dir() and not root.is_symlink():
                # No file content is trusted or parsed in Qt. The worker owns
                # bounded record validation when a user opens an entry.
                for directory in sorted(root.iterdir(), reverse=True)[:1000]:
                    if directory.is_dir() and not directory.is_symlink():
                        item = QListWidgetItem(display_text(directory.name, 255))
                        item.setData(Qt.ItemDataRole.UserRole, str(directory))
                        self.history.addItem(item)
                        self._summary_label(item)
                        if str(directory) == selected_path:
                            self.history.setCurrentItem(item)
        except OSError as exc:
            self._local_error(exc)
        self._filter_history()

    def _summary_label(self, item):
        path = item.data(Qt.ItemDataRole.UserRole)
        entry = self._history_summaries.get(path)
        if entry:
            fields = entry.get('fields', {})
            item.setText(display_text(Path(path).name, 100) + ' · ' + display_text(fields.get('backend') or 'unknown backend', 80) +
                         ' · ' + display_text(fields.get('status') or 'unknown', 80) + ' · integrity: ' + entry.get('integrity', {}).get('state', 'unavailable') + ' · last inspected: ' + entry['inspection'])

    @Slot()
    def reproduce(self):
        if self.busy or self.active_run is None or self.record is None:
            return
        try:
            trust = self._trust()
            output = self._fresh("runs")
            self._start("backend_reproduce", {"run_dir": str(self.active_run), "output_dir": str(output), "trust": trust}, output=output)
        except (ValueError, OSError, ProductError) as exc:
            self._local_error(exc)

    @Slot()
    def export(self):
        run, record = self.active_run, self.record
        if self.busy or run is None:
            return
        parent = self._choose_directory("Select parent for a fresh report, logs and waveform export")
        if parent and self.active_run == run and self.record is record:
            destination = Path(parent) / ("firmavex-backend-export-" + uuid4().hex[:12])
            self._start("backend_export", {"run_dir": str(run), "output_dir": str(destination)}, output=destination)

    def save_summary(self, extension):
        if self.busy or self._closing or self.active_run is None or self.record is None:
            return
        from .share_report import export_summary

        run, record = self.active_run, self.record
        parent = self._choose_directory(
            "Choose a folder outside the saved run for a new " + extension.upper() + " summary")
        if not parent or self.active_run != run or self.record is not record:
            return
        destination = Path(parent) / ("firmavex-summary-" + uuid4().hex[:12] + "." + extension)
        try:
            saved = export_summary(record, run, destination)
        except (ValueError, OSError, RuntimeError):
            self.export_feedback_label.setText(
                "Summary export failed. Select a completed backend result and choose a writable "
                "local folder outside the run. Do not share a partial file.")
            return
        self.export_feedback_label.setText(
            "Saved local summary without re-verification. Review before sharing: " + display_text(saved, 1000))

    @Slot(dict)
    def _progress(self, envelope):
        payload = envelope.get('payload', {})
        if self._job in {'backend_verify', 'backend_verification_review'}:
            if self._job == 'backend_verify' and type(payload) is dict and payload.get('type') == 'verification_progress':
                self._verification_update(payload)
            return
        self.log_view.appendPlainText(_preview(envelope)[:8192])
        if self._cancellation_requested:
            return
        payload = envelope.get("payload", {})
        if type(payload) is dict:
            if payload.get('type') == 'regression_verification':
                self.status_label.setText('Read-only evidence review: ' + display_text(str(payload.get('phase', 'pending')), 80) +
                    ' · ' + str(payload.get('completed_entries', 0)) + ' of ' + str(payload.get('total_entries', '?')) + ' entries')
                return
            phases = {
                "validation": "Validating inputs, trust and compatibility",
                "process_started": "Starting owned runtime process",
                "input_ready": "Target reached its input-ready breakpoint",
                "input_injected": "Input vector injected",
                "simulation_output": "Simulator producing output",
                "finished": "Backend finished",
            }
            label = payload.get("message") or phases.get(payload.get("stage")) or payload.get("stage") or payload.get("type") or envelope.get("kind")
            accounting = payload.get("accounting")
            if payload.get("type") == "trial_complete" and type(accounting) is dict:
                label = f"Charged ARM evaluator attempts: {accounting.get('attempted_executions', 'unknown')}"
            if label:
                self.status_label.setText(str(label)[:500] + " — worker owns execution and cleanup.")

    @Slot(dict)
    def _result(self, record):
        command = self._job
        self._job = None
        returned = record.get('result', record) if command == 'backend_reproduce' else record
        if command in {'backend_execute', 'backend_configuration_execute', 'backend_reproduce'}:
            message = 'Recorded outcome: ' + display_text(returned.get('status', 'unknown'), 80) + '. Review evidence and cleanup; this is not a general correctness claim.'
            if self._cancellation_requested:
                message = 'Cancellation was requested. ' + message
        elif command == 'backend_inspect':
            message = 'Saved evidence opened. No target execution was requested.'
        else:
            message = 'Supervised operation finished. Review its details; this is not target qualification.'
        returned_status = returned.get('status')
        if command not in {'backend_execute', 'backend_configuration_execute', 'backend_reproduce', 'backend_inspect'} and returned_status:
            message = 'Operation finished with recorded status: ' + display_text(returned_status, 80) + '. Review operation details.'
        finished = returned_status not in {'cancelled', 'failed', 'infrastructure_failure', 'invalid_output'}
        if command in {'backend_execute', 'backend_configuration_execute', 'backend_reproduce'}:
            finished = returned_status in {'passed', 'triggered', 'not_discovered'}
        self._terminal_job_state = (message, finished)
        administrative = command in {'backend_check', 'backend_prepare', 'backend_export', 'backend_history', 'backend_compare', 'backend_verify', 'backend_verification_review', 'backend_preflight', 'backend_configurations', 'backend_regression'}
        target = self.operation_view if administrative else self.result_view
        target.setPlainText(_preview(record, session_only=command == 'backend_verify'))
        if administrative:
            self.tabs.setCurrentWidget(self.operation_view)
        if command == 'backend_regression':
            self.regression_panel.receive(record)
            self.tabs.setCurrentWidget(self.regression_panel)
            self.status_label.setText('Regression operation finished. Review entry outcomes and retained evidence; no retries or automatic resumes.')
        elif command == 'backend_configurations':
            self.tabs.setCurrentWidget(self.configuration_panel)
            if 'entries' in record:
                self.configurations.clear()
                for entry in record['entries']:
                    self.configurations.addItem(display_text(entry['name'], 80) + ' · ' + entry['profile'] + ' · ' + entry['identity'][:12], entry['configuration'])
                self.status_label.setText('Listed up to 200 configuration folders. Select one and Open; listing does not verify input bytes or execute anything.')
            else:
                self._apply_configuration(record)
                self.status_label.setText('Configuration snapshot selected; check compatibility/runtime and explicitly acknowledge trust before Run.')
        elif command == 'backend_preflight':
            self.status_label.setText('Static input checks completed. Review findings; no tools or target were executed. Runtime validation remains mandatory.')
        elif command == 'backend_verification_review':
            if self._verification_session is not None:
                self._verification_session['freshness'] = record['freshness']
                self._show_verification_provenance()
            self.tabs.setCurrentWidget(self.verification_panel)
            self.status_label.setText('Verification report exported: ' + display_text(record['report'], 500) if 'report' in record else 'Metadata check complete; saved hash observations were not rerun.')
        elif command == 'backend_verify':
            self._verification_session = record
            self._show_verification_provenance()
            self._verification_update(record)
            self.tabs.setCurrentWidget(self.verification_panel)
            self.status_label.setText('Evidence verification: ' + display_text(record.get('status', 'unavailable'), 80) + '. Review per-artifact outcomes and scope.')
        elif command == 'backend_history':
            entries = {entry['run_dir']: entry for entry in record.get('entries', [])}
            self._history_summaries.update(entries)
            for index in range(self.history.count()):
                item = self.history.item(index)
                self._summary_label(item)
            self._filter_history()
            self.status_label.setText('Inspected up to 50 listed run summaries. Saved metadata is not execution verification; refresh clears summaries.')
        elif command == 'backend_compare':
            rows = [('Saved folder', record['left']['run_dir'], record['right']['run_dir'], 'Reference only')]
            for row in record['rows']:
                rows.append((row['field'], row['left'], row['right'], row['comparison']))
            rows.append(('Evidence reference', record['left']['evidence_reference'], record['right']['evidence_reference'], 'Reference only'))
            for key in ('state', 'scope'):
                rows.append(('Integrity ' + key, record['left'].get('integrity', {}).get(key), record['right'].get('integrity', {}).get(key), 'Scoped checks only'))
            self.comparison_view.setRowCount(len(rows))
            for index, row in enumerate(rows):
                for column, value in enumerate(row):
                    text = 'unavailable' if value is None else value if type(value) is str else json.dumps(value)
                    item = QTableWidgetItem(display_text(text, 300))
                    item.setToolTip(display_text(text, 1000))
                    self.comparison_view.setItem(index, column, item)
            self.comparison_view.resizeRowsToContents()
            self.comparison_scope.setText(display_text(record.get('scope', '') + '\n' + '\n'.join(record.get('replay_explanations', [])), 3000))
            self.tabs.setCurrentWidget(self.comparison_panel)
            self.status_label.setText('Read-only comparison complete. Unavailable fields are not evidence of equality.')
        elif command == "backend_check":
            self._ready = record.get("status") in {"tools_available", "ready"} or record.get("success") is True
            self._terminal_job_state = ('Runtime check finished; tool availability is not execution qualification.' if self._ready
                else 'Runtime check did not establish readiness. Review the missing or unsupported tools.', self._ready)
            if self._ready:
                self.runtime_status_label.setText('Last check: tools available for ' + profiles[self.profile].architecture +
                    '. Availability is not native qualification; the worker revalidates compatibility and admission before execution.' +
                    (' This check used synthetic test feedback.' if record.get('measurement_mode') == 'synthetic_test' else ''))
            else:
                error = record.get('error', {})
                error = error if type(error) is dict else {}
                category = record.get('status') or error.get('category') or 'runtime_unavailable'
                reason = record.get('reason') or error.get('message') or 'Required tools are missing or unsupported.'
                self.runtime_status_label.setText('Not ready: ' + display_text(reason, 500) + ' ' + guidance(category))
            self.status_label.setText("Runtime tools available; actual execution is checked by the backend." if self._ready else "Runtime unavailable or unsupported. Review readiness details; nothing executed.")
        elif command == "backend_prepare":
            artifact = record.get("firmware") or record.get("source") or {}
            artifact_path = artifact.get("path") if type(artifact) is dict else artifact if type(artifact) is str else None
            source = record.get("config_file") if self.profile == "cortex-m3-mps2" else (
                record.get("firmware_file") or record.get("source_file")
                or artifact_path
            )
            if source:
                self._example_source = str(source)
                self.source_edit.setText(str(source))
                self.trust_box.setChecked(False)
                self.status_label.setText("Independent example prepared; no target execution performed. Check runtime, acknowledge trusted runtime tools, then Run.")
            else:
                self.status_label.setText("Preparation returned no usable source path; inspect details before proceeding.")
                self._terminal_job_state = ('Preparation returned no usable input path. No target execution was requested.', False)
        elif command in {"backend_execute", "backend_configuration_execute", "backend_inspect", "backend_reproduce"}:
            if command == 'backend_inspect':
                if self.active_run != self._output or self.record != record:
                    self.export_feedback_label.setText('No report export completed for this saved run selection.')
                self.active_run = self._output
            self.record = record.get("result", record) if command == "backend_reproduce" else record
            self.result_context_label.setText(result_context(self.record, self.active_run))
            status = self.record.get("status", "unknown")
            prefix = "Saved record" if command == "backend_inspect" else "Observed outcome"
            self.status_label.setText(f"{prefix}: {status}. Review completion, evidence and cleanup fields; receipt arrival alone is not success.")
            explanation = summary(self.record) + "\n\n" + diagnosis(self.record)
            diagnostics = compiler_diagnostics(self.record)
            if diagnostics:
                explanation += "\n\n" + diagnostics
            reproduction = arm_reproduction_summary(self.record)
            if reproduction:
                explanation += "\n\n" + reproduction
            self.summary_view.setPlainText(explanation)
            self.tabs.setCurrentWidget(self.summary_view)
        elif command == "backend_export":
            destination = confirmed_export(record, self._output, backend=True)
            if destination is not None:
                count = str(len(record['files'])) + ' files listed in checksums.json'
                self.export_feedback_label.setText('Exported report to ' + display_text(destination, 1000) +
                    '. Open REPORT.md for the readable result; integrity hashes cover ' + count + '. Saved evidence remains selected.')
                self.status_label.setText('Export complete: ' + display_text(destination, 500))
            else:
                self.export_feedback_label.setText('The worker did not confirm a completed export destination. Review Operation details before using any output folder.')
                self.status_label.setText('Export completion was not confirmed. Review Operation details.')
                self._terminal_job_state = ('Export completion was not confirmed; no successful export is claimed.', False)
        self._refresh()

    def _local_error(self, exc):
        category = exc.category if isinstance(exc, ProductError) else "invalid_input"
        self.status_label.setText(operation_error_text({'category': category, 'message': str(exc)}))
        if not self.busy:
            self._terminal_job_state = ('Input needs attention. No new supervised operation was started.', False)
        self._refresh()

    @Slot(dict)
    def _error(self, record):
        command = self._job
        self._job = None
        category = record.get('category', 'worker_error')
        friendly_error = operation_error_text(record, operation=command)
        self._terminal_job_state = ('Operation ' + ('cancelled' if category == 'cancelled' else 'failed') + ': ' + friendly_error, False)
        if command == 'backend_check':
            self._ready = False
            self.runtime_status_label.setText('Not ready: ' + friendly_error)
        elif command == 'backend_export':
            self.export_feedback_label.setText('Export ' + ('cancelled' if category == 'cancelled' else 'failed') + ': ' +
                display_text(record.get('message', 'Review Operation details.'), 500) +
                '. The saved run remains selected. Inspect the destination for partial files before retrying into a new folder.')
        if command == 'backend_regression':
            self.operation_view.setPlainText(_preview(record))
            self.regression_panel.failed(record)
            self.tabs.setCurrentWidget(self.regression_panel)
            self._refresh()
            return
        if command in {'backend_check', 'backend_prepare', 'backend_export', 'backend_history', 'backend_compare', 'backend_verify', 'backend_verification_review', 'backend_preflight', 'backend_configurations', 'backend_inspect'}:
            if command == 'backend_verify' and self.busy:
                for index in range(self.verification_table.rowCount()):
                    state = self.verification_table.item(index, 1)
                    if state.text() in {'pending', 'checking'}:
                        state.setText('not_checked')
                self.verification_progress.setRange(0, 1)
                self.verification_progress.setValue(0)
                self.verification_progress.setTextVisible(False)
                self.verification_label.setText('Verification interrupted. Completed checks retained; no overall verification result is available.')
                session = self._verification_session or {'provenance': {}}
                session.update(status='failed', observations=None, diagnostic='Worker interrupted; partial observations only.',
                               items=[{'name': self.verification_table.item(i, 0).text(),
                                       'state': self.verification_table.item(i, 1).text()}
                                      for i in range(self.verification_table.rowCount())],
                               freshness={'state': 'unknown'})
                session['provenance'].update(finished_at=datetime.now(timezone.utc).isoformat(),
                    completion='failed', partial=any(row['state'] == 'hash_match' for row in session['items']))
                self._verification_session = session
                self._show_verification_provenance()
            if command == 'backend_compare':
                self.comparison_scope.setText('Comparison unavailable: ' + display_text(record.get('message', 'Review operation details.'), 500))
            self.operation_view.setPlainText(_preview(record))
            self.tabs.setCurrentWidget(self.operation_view)
            self.status_label.setText(friendly_error)
            self._refresh()
            return
        self.result_context_label.setText('No validated outcome from this operation. Review the error and inspect the saved run if available.')
        self.result_view.setPlainText(_preview(record))
        explanation = friendly_error
        details = record.get("details")
        partial = details.get("partial_result") if type(details) is dict else None
        reproduction = arm_reproduction_summary(partial)
        if reproduction:
            explanation += "\n\n" + reproduction
        self.summary_view.setPlainText(explanation)
        self.tabs.setCurrentWidget(self.summary_view)
        self.status_label.setText(friendly_error)
        self._refresh()

    @Slot()
    def _idle(self):
        if self._closing:
            # Release the modal owner before any potentially slow disk access.
            self.close()
            return
        self._refresh_after_job()

    def resume_after_close(self):
        if self._closing and not self.busy:
            self._closing = False
            self._refresh_after_job()

    def _refresh_after_job(self):
        same_scope = self._listed_history_scope == self._associated_history
        if self._history_run_pending or not same_scope:
            self.refresh_history(preserve_summaries=same_scope)
        else:
            self._refresh()

    @Slot()
    def _refresh(self):
        idle = not self.busy and not self._closing
        for control in (self.profile_combo, self.source_edit, self.browse_button, self.values_edit, self.trust_box, self.check_button, self.setup_button, self.example_button, self.arm_button, self.history, self.history_filter, self.outcome_filter, self.history_refresh_button, self.open_button, self.left_folder_button):
            control.setEnabled(idle)
        self.timeout_spin.setEnabled(idle and self.profile != "cortex-m3-mps2")
        self.artifact_spin.setEnabled(idle and self.profile != "cortex-m3-mps2")
        try:
            self._request()
            input_error = None
        except ValueError as exc:
            input_error = str(exc)
        self.run_button.setEnabled(idle and self._ready and input_error is None and self.trust_box.isChecked())
        if not idle:
            hint = 'Wait for the active job and confirmed cleanup before starting another operation.'
        elif input_error:
            hint = input_error + ' Preparing an independent example does not execute it.'
        elif not self._ready:
            hint = 'Next: check runtime readiness for the selected backend. No target executes during this check.'
        elif not self.trust_box.isChecked():
            hint = 'Next: review the input and runtime tools, then acknowledge trust before Run.'
        else:
            hint = 'Ready to submit with Run. The worker will validate file compatibility and runtime support before dispatch.'
        self.workflow_hint.setText(hint)
        self.run_button.setToolTip(hint)
        selected = self.history.currentItem()
        self.open_selected_button.setEnabled(idle and selected is not None and not selected.isHidden())
        self.pin_button.setEnabled(idle and selected is not None and not selected.isHidden())
        self.compare_button.setEnabled(idle and selected is not None and not selected.isHidden() and
                                       self._comparison_left is not None and selected.data(Qt.ItemDataRole.UserRole) != self._comparison_left)
        self.history_summary_button.setEnabled(idle and any(self.history_filter.text().casefold() in Path(self.history.item(i).data(Qt.ItemDataRole.UserRole)).name.casefold() for i in range(self.history.count())))
        self.right_folder_button.setEnabled(idle and self._comparison_left is not None)
        self.verify_button.setEnabled(idle and selected is not None and not selected.isHidden())
        self.verify_folder_button.setEnabled(idle)
        self.verification_include_input.setEnabled(idle)
        self.regression_panel.refresh()
        self.preflight_button.setEnabled(idle and input_error is None)
        self.configuration_save.setEnabled(idle and self.profile != 'cortex-m3-mps2' and input_error is None)
        self.configuration_list.setEnabled(idle)
        self.configuration_clear.setEnabled(idle)
        self.configuration_open.setEnabled(idle and self.configurations.currentData() is not None)
        self.configuration_revision.setEnabled(idle and self._saved_configuration is not None)
        self.configuration_name.setEnabled(idle)
        self.configurations.setEnabled(idle)

        self.freshness_button.setEnabled(idle and self._verification_session is not None)
        self.verification_export_button.setEnabled(idle and self._verification_session is not None)
        self.close_button.setEnabled(idle)
        self.cancel_button.setEnabled(self.busy and not self._closing)
        if self._cancellation_requested:
            self.cancel_button.setEnabled(False)
        self.reproduce_button.setEnabled(idle and self.active_run is not None and self.record is not None and self.record.get("status") in {"passed", "triggered"} and self.trust_box.isChecked())
        self.export_button.setEnabled(idle and self.active_run is not None and self.record is not None)
        for button in self.summary_buttons.values():
            button.setEnabled(idle and self.active_run is not None and self.record is not None
                              and self.record.get("status") != "incomplete")
        self.progress_bar.setRange(0, 0 if self.busy else 1)
        self.progress_bar.setValue(0 if self.busy or self._terminal_job_state is None else 1)
        self.progress_bar.setFormat('Finished' if self._terminal_job_state and self._terminal_job_state[1] else 'Stopped' if self._terminal_job_state else 'Idle')
        if self.busy and self._terminal_job_state is not None:
            self.job_state_label.setText('Final record received; finishing the background task before another operation can start.')
        elif not self.busy and self._terminal_job_state is not None:
            self.job_state_label.setText(self._terminal_job_state[0])

    def restore_if_minimized(self):
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)

    def closeEvent(self, event: QCloseEvent):
        from .qt_diagnostics import active_qt_diagnostics

        self._close_generation += 1
        ready = self.controller.shutdown()
        diagnostics = active_qt_diagnostics()
        if diagnostics is not None:
            diagnostics.backend_close(accepted=ready, busy=self.busy)
        if not ready:
            self._closing = True
            self.status_label.setText("Closing after cancellation, persistence and process-tree cleanup…")
            self._refresh()
            event.ignore()
            return
        if (self.isVisible() and not self.isMinimized() and self.isActiveWindow()
                and QApplication.activeModalWidget() is self):
            self.active_workspace_closing.emit()
        # Closing the retained window alone can leave a picker's nested event
        # loop blocking the main window. Never dismiss another window's dialog.
        for picker in self.findChildren(QFileDialog, options=Qt.FindDirectChildrenOnly):
            if picker.isModal() and picker.isVisible():
                picker.reject()
        # XCB can reapply a minimized state on remap if we hide it first.
        self.restore_if_minimized()
        event.accept()

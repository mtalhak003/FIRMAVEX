"""First-user setup. Host capability checks never masquerade as guest execution."""
from pathlib import Path
import json

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (QWizard, QWizardPage, QVBoxLayout, QLabel,
                              QPushButton, QCheckBox, QComboBox, QScrollArea, QWidget)

from firmavex.product.setup_guidance import instructions
from firmavex.product.runtime_pack import host
from firmavex.product.errors import ProductError
from .diagnostics import operation_error_text
from .projects import _safe_root


_ARM = 'cortex-m3-mps2'
_BACKENDS = (
    (_ARM, 'ARM Cortex-M3 — QEMU mps2-an385'),
    ('riscv32-virt', 'RISC-V RV32 — QEMU virt'),
    ('verilog-icarus', 'Verilog / Icarus — testbench simulation'),
)
_BACKEND_IDS = {profile for profile, _ in _BACKENDS}


class RuntimePage(QWizardPage):
    def __init__(self, wizard):
        super().__init__()
        self._setup = wizard
        self.setTitle('2. Check or install the execution runtime')
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = QVBoxLayout(content)
        self.status = QLabel('Check ARM QEMU/GDB readiness here; check RV32 and Icarus separately in the Backends workspace. Setup checks do not execute targets.')
        self.status.setTextFormat(Qt.PlainText)
        self.status.setWordWrap(True)
        self.status.setAccessibleName('Runtime readiness and setup progress')
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.status)
        self.guidance = QLabel(instructions(host()))
        self.guidance.setTextFormat(Qt.PlainText)
        self.guidance.setWordWrap(True)
        self.guidance.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.guidance.setAccessibleName('Platform setup, repair and offline guidance')
        layout.addWidget(self.guidance)
        self.check = QPushButton('Check existing runtime')
        self.check.clicked.connect(wizard.check)
        layout.addWidget(self.check)
        self.consent = QCheckBox('Download MSYS2 from its publisher and install signed QEMU (ARM/RV32), GDB and Icarus packages. Retain license notices and preserve my projects/results.')
        self.consent.setAccessibleName('Authorize vendor runtime installation')
        self.consent.setToolTip('No vendor binaries are hosted by FIRMAVEX. The bootstrap has a pinned SHA-256; package signatures remain required.')
        layout.addWidget(self.consent)
        self.install = QPushButton('Install / repair runtime automatically')
        self.install.setEnabled(False)
        self.install.clicked.connect(wizard.install)
        layout.addWidget(self.install)
        self.consent.toggled.connect(wizard.refresh)
        self.offline = QPushButton('Import a trusted offline runtime pack…')
        self.offline.clicked.connect(wizard.main_window.install_runtime_pack)
        layout.addWidget(self.offline)
        self.history = QPushButton('Inspect installed generations')
        self.history.clicked.connect(wizard.history)
        layout.addWidget(self.history)
        self.generations = QComboBox()
        self.generations.setAccessibleName('Verified historical runtime generation')
        layout.addWidget(self.generations)
        self.restore = QPushButton('Roll back to selected verified runtime')
        self.restore.setEnabled(False)
        self.restore.clicked.connect(wizard.restore)
        layout.addWidget(self.restore)
        if host() != {'os': 'windows', 'arch': 'x86_64'}:
            self.consent.setEnabled(False)
            self.install.setToolTip('Automatic vendor installation is not qualified on this platform. Existing tools and verified offline packs remain supported.')
        layout.addStretch()

    def isComplete(self):
        setup = self._setup
        return (setup._idle_for_review() and setup.selected_profile in _BACKEND_IDS
                and (setup.ready if setup.selected_profile == _ARM else True))


class SetupWizard(QWizard):
    def __init__(self, window):
        super().__init__(window)
        self.main_window = window
        self.ready = False
        self.pending_check = False
        self.pending_reject = False
        self._completed = False
        self.setWindowTitle('FIRMAVEX first-launch setup')
        self.setMinimumSize(720, 650)
        self.setOption(QWizard.NoBackButtonOnStartPage)
        intro = QWizardPage()
        intro.setTitle('1. Choose a testing method and review compatibility')
        layout = QVBoxLayout(intro)
        self.backend_combo = QComboBox()
        self.backend_combo.setAccessibleName('First-launch testing method and target')
        for profile, label in _BACKENDS:
            self.backend_combo.addItem(label, profile)
        layout.addWidget(QLabel('Which testing method would you like to use first?'))
        layout.addWidget(self.backend_combo)
        text = QLabel('ARM setup checks QEMU/GDB and can prepare the compiler-free Cortex-M3 ELF example on QEMU mps2-an385. RV32 and Verilog open their separate workspace after this review; their own runtime checks remain mandatory. HDL simulation is a separate testing method.\n\nRaw BIN, arbitrary boards/peripherals, VHDL and physical hardware are not supported.\n\nReviewing setup never runs a target. You explicitly check tools, prepare a trusted example and start testing in the selected workspace.\n\nCurrent installers are unsigned/unnotarized development candidates.')
        text.setWordWrap(True)
        text.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(text)
        self.addPage(intro)
        self.runtime = RuntimePage(self)
        self.addPage(self.runtime)
        final = QWizardPage()
        final.setTitle('3. Create a compiler-free example project')
        layout = QVBoxLayout(final)
        self.final_page = final
        self.final_label = QLabel()
        self.final_label.setWordWrap(True)
        self.final_label.setTextFormat(Qt.PlainText)
        layout.addWidget(self.final_label)
        self.example = QCheckBox('Create the verified built-in example project')
        self.example.setChecked(True)
        layout.addWidget(self.example)
        self.addPage(final)
        window.controller.result.connect(self._runtime_result)
        window.controller.error.connect(self._runtime_error)
        window.controller.event.connect(self._runtime_event)
        window.controller.busy_changed.connect(self.refresh)
        window.controller.idle.connect(self.idle)
        self.currentIdChanged.connect(self.refresh)
        self.backend_combo.currentIndexChanged.connect(self._backend_changed)
        self._backend_changed()

    @property
    def selected_profile(self):
        return self.backend_combo.currentData()

    def _idle_for_review(self):
        backend = getattr(self.main_window, '_universal_window', None)
        return (not self._completed and not self.pending_reject and not self.main_window.busy
                and not self.main_window._closing and not (backend is not None and backend.busy))

    @Slot()
    @Slot(int)
    def _backend_changed(self, unused=None):
        if self._completed:
            return
        self.ready = False
        self.pending_check = False
        self.runtime.generations.clear()
        self.runtime.consent.setChecked(False)
        arm = self.selected_profile == _ARM
        self.example.setChecked(arm)
        self.example.setVisible(arm)
        if arm:
            self.runtime.setTitle('2. Check or install the ARM execution runtime')
            status = 'Check ARM QEMU/GDB readiness here. Setup checks do not execute firmware.'
            extra = ''
            self.final_page.setTitle('3. Create a compiler-free ARM example project')
            self.final_label.setText('Finish to open a verified example project. Then choose Start testing.\n\nAfter the configured condition is observed, reproduce the exact input and export its report. Results stay in your user-owned project directory.\n\nA completed test does not establish hardware validation or prove firmware safe.')
        else:
            self.runtime.setTitle('2. Review selected runtime prerequisites — no checks run')
            if self.selected_profile == 'riscv32-virt':
                status = 'RV32 review only. ARM runtime readiness is not required to open the RV32 workspace.'
                extra = 'RV32 needs qemu-system-riscv32 and a compatible GDB with embedded Python and hashlib. Use Check runtime readiness in the selected workspace before execution.'
            elif self.selected_profile == 'verilog-icarus':
                status = 'Verilog review only. Icarus simulation does not require ARM QEMU/GDB.'
                extra = 'Verilog needs iverilog and vvp for the supported self-contained testbench. Use Check runtime readiness in the selected workspace before simulation.'
            else:
                status = 'Choose one of the supported testing methods before continuing.'
                extra = ''
            self.final_page.setTitle('3. Open the selected workspace without execution')
            self.final_label.setText('Finish records this onboarding review and opens the selected workspace. Runtime readiness and qualification remain not assessed by this route.\n\nThen check runtime readiness, prepare an independent example, review its input and explicitly acknowledge trust before Run. Inspect saved evidence, reproduce supported observations and export into a fresh folder.\n\nNo example, tool probe or target starts automatically. Saved projects and results remain unchanged.')
        if not self.pending_reject:
            self.runtime.status.setText(status)
        self.runtime.guidance.setText((extra + '\n\n' if extra else '') + instructions(host()))
        self.setButtonText(QWizard.FinishButton, 'Finish setup' if arm else 'Open selected workspace')
        self.refresh()

    @Slot()
    @Slot(bool)
    @Slot(int)
    def refresh(self, unused=None):
        idle = self._idle_for_review()
        arm = self.selected_profile == _ARM
        vendor = host() == {'os': 'windows', 'arch': 'x86_64'}
        self.backend_combo.setEnabled(idle)
        self.example.setEnabled(idle and arm)
        self.runtime.check.setEnabled(idle and arm)
        self.runtime.offline.setEnabled(idle and arm)
        self.runtime.history.setEnabled(idle and arm)
        self.runtime.generations.setEnabled(idle and arm)
        self.runtime.restore.setEnabled(idle and arm and self.runtime.generations.count() > 0)
        self.runtime.consent.setEnabled(idle and arm and vendor)
        self.runtime.install.setEnabled(idle and arm and self.runtime.consent.isChecked() and vendor)
        self.runtime.completeChanged.emit()

    @Slot()
    def check(self):
        if self.selected_profile != _ARM or not self._idle_for_review():
            return
        self.ready = False
        self.runtime.status.setText('Checking actual tool capabilities and the complete runtime inventory. Large installations may take a minute; firmware is not running…')
        self.main_window.check_tools()
        self.refresh()

    @Slot()
    def install(self):
        if (self.selected_profile != _ARM or not self._idle_for_review()
                or not self.runtime.consent.isChecked() or host() != {'os': 'windows', 'arch': 'x86_64'}):
            return
        self.ready = False
        self.runtime.status.setText('Installing into private per-user storage; existing projects and runtime generations are retained.')
        self.main_window._start('setup_runtime', {})

    @Slot()
    def history(self):
        if self.selected_profile != _ARM or not self._idle_for_review():
            return
        self.main_window._start('runtime_history', {})

    @Slot()
    def restore(self):
        if self.selected_profile != _ARM or not self._idle_for_review():
            return
        generation = self.runtime.generations.currentData()
        if generation:
            self.ready = False
            self.main_window._start('rollback_runtime', {'generation': generation})

    @Slot(dict)
    def _runtime_result(self, result):
        if self.selected_profile != _ARM or self.pending_reject or self._completed:
            self.ready = False
            self.pending_check = False
            self.refresh()
            return
        command = self.main_window._job
        if command == 'doctor':
            self.ready = result.get('success') is True and result.get('native_execution') != 'unsupported'
            self.runtime.status.setText('Runtime capabilities passed. Guest execution will be verified separately.' if self.ready else 'This runtime is not admitted on the current platform.')
        elif command in {'setup_runtime', 'rollback_runtime'}:
            self.pending_check = True
            self.runtime.status.setText('Runtime activation completed. Checking selected tools next…')
        elif command == 'runtime_history':
            self.runtime.generations.clear()
            errors = []
            for row in result.get('generations', []):
                if row.get('integrity') == 'verified':
                    self.runtime.generations.addItem(row.get('pack_id', '') + (' (active)' if row.get('active') else '') + ' — ' + row['generation'][:8], row['generation'])
                else:
                    errors.append(row.get('error', 'Invalid runtime record'))
            self.runtime.status.setText('Verified generations listed. ' + ('Integrity failures: ' + '; '.join(errors) if errors else 'Projects/results are not removed by rollback.'))
        self.refresh()

    @Slot(dict)
    def _runtime_error(self, error):
        self.ready = False
        if self.selected_profile == _ARM and not self.pending_reject and not self._completed:
            self.runtime.status.setText(operation_error_text(error, operation=self.main_window._job))
        self.refresh()

    @Slot(dict)
    def _runtime_event(self, event):
        if self.selected_profile != _ARM or self.pending_reject or self._completed:
            return
        payload = event.get('payload', {})
        if payload.get('type') == 'runtime_setup':
            self.runtime.status.setText(payload.get('message', payload.get('stage', 'Runtime setup')))

    @Slot()
    def idle(self):
        if self.pending_reject:
            self.pending_reject = False
            super().reject()
            return
        if self.pending_check:
            self.pending_check = False
            self.check()
        self.refresh()

    def accept(self):
        profile = self.selected_profile
        if (profile not in _BACKEND_IDS or not self._idle_for_review()
                or (profile == _ARM and not self.ready)):
            return
        from firmavex.product.runtime_pack import _atomic_json
        try:
            root = _safe_root(self.main_window.data_root)
            root.mkdir(parents=True, exist_ok=True)
            _atomic_json(root / 'first-launch.json', {
                'schema_version': 1, 'setup_reviewed': True, 'firmware_executed': False,
                'selected_profile': profile, 'scope': 'onboarding_review_only',
                'runtime_check': 'passed' if profile == _ARM and self.ready else 'not_assessed',
                'runtime_qualification': 'not_assessed',
            })
        except (OSError, ValueError, ProductError) as exc:
            error = exc.to_dict() if isinstance(exc, ProductError) else {
                'category': 'setup_preferences_error', 'message': str(exc),
            }
            self.runtime.status.setText('Cannot save setup preferences: ' +
                operation_error_text(error) + '\nUse a writable per-user data folder outside the application and source checkout.')
            return
        self._completed = True
        self.pending_check = False
        super().accept()
        if profile != _ARM:
            self.main_window.open_backend(profile)
        elif self.example.isChecked():
            self.main_window.prepare_builtin_example()

    def reject(self):
        if self._completed:
            return
        if self.main_window.controller.busy:
            self.pending_reject = True
            self.main_window.controller.cancel()
            self.runtime.status.setText('Cancelling setup and waiting for owned process cleanup…')
            return
        super().reject()

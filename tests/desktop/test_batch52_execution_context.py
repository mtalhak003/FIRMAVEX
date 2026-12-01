"""Synthetic UI admission/state checks; no guest execution or fabricated receipts."""
from pathlib import Path

import pytest

from tests.desktop.test_window import adopt, view
from tests.desktop.test_batch47_workflow import arm_selection, assert_arm_selection


def dispatch(window, operation, monkeypatch):
    if operation == 'run':
        window.start_run()
    elif operation == 'observe':
        window.observation_values_edit.setText('2, 0')
        window.observe_input()
    elif operation == 'reproduce':
        # Exercise only this GUI handler with the synthetic controller. Real
        # records are never fabricated: synthetic findings normally keep this
        # action disabled, and actual reproduction has separate integration tests.
        assert not window.reproduce_button.isEnabled()
        window.reproduce_button.setEnabled(True)
        window.reproduce()
    else:
        from PySide6.QtWidgets import QMessageBox
        monkeypatch.setattr('firmavex.desktop.window.QMessageBox.question', lambda *a: QMessageBox.Yes)
        window.restart_current_run()


@pytest.mark.parametrize('operation', ['run', 'observe', 'restart', 'reproduce'])
@pytest.mark.parametrize('category', ['missing_dependency', 'cancelled'])
def test_admitted_execution_clears_only_displayed_old_evidence(
        view, tmp_path, qtbot, monkeypatch, operation, category):
    window, controller = view
    adopt(window, tmp_path)
    previous = arm_selection(window, tmp_path)
    dispatch(window, operation, monkeypatch)
    qtbot.waitUntil(lambda: controller.busy)
    assert controller.calls[-1][0] == operation
    requested = Path(controller.calls[-1][1]['output_dir'])
    assert window.active_run == requested and window.result_record is None
    assert window.inspection is None and window._last_export is None
    assert window.run_path_label.text() == str(requested)
    assert '[2, 1]' not in window.trigger_label.text()
    assert 'pending worker completion' in window.evidence_label.text()
    assert 'synthetic_test' not in window.evidence_label.text()
    assert 'no terminal result' in window.outcome_label.text()
    assert not window.result_text.toPlainText()
    assert 'No completed execution' in window.report_view.toPlainText()
    assert not window.export_button.isEnabled() and not window.open_export_button.isEnabled()
    assert not window.reproduce_button.isEnabled()
    assert window.progress_bar.value() == 0 and window.attempts_table.rowCount() == 0
    if category == 'cancelled':
        window.cancel_job()
        assert controller.cancelled and not window.cancel_button.isEnabled()
    controller.finish(error={'category': category, 'message': 'Synthetic execution stopped', 'details': {}})
    assert window.active_run == requested and window.result_record is None
    assert 'unavailable' in window.trigger_label.text() and 'unavailable' in window.evidence_label.text()
    assert not window.export_button.isEnabled() and window._last_export is None
    assert previous[-1].read_bytes() == b'saved original is never rewritten by navigation'


@pytest.mark.parametrize('operation', ['run', 'observe', 'restart', 'reproduce'])
def test_rejected_dispatch_preserves_saved_selection_and_accounting(
        view, tmp_path, qtbot, monkeypatch, operation):
    window, controller = view
    adopt(window, tmp_path)
    previous = arm_selection(window, tmp_path)
    window.progress_bar.setRange(0, 16)
    window.progress_bar.setValue(7)
    window.accounting_label.setText('Prior saved accounting: seven observations')
    rejected = []
    def reject(command, payload):
        rejected.append(command)
        return False
    monkeypatch.setattr(controller, 'start', reject)
    dispatch(window, operation, monkeypatch)
    qtbot.waitUntil(lambda: not window.busy and bool(rejected))
    assert rejected == [operation] and controller.calls == []
    assert_arm_selection(window, previous)
    assert window.progress_bar.value() == 7
    assert window.accounting_label.text() == 'Prior saved accounting: seven observations'
    assert 'not started' in window.status_label.text()


@pytest.mark.parametrize('operation', ['run', 'observe', 'restart', 'reproduce'])
def test_output_allocation_failure_preserves_old_result(view, tmp_path, qtbot, monkeypatch, operation):
    window, controller = view
    project = adopt(window, tmp_path)
    previous = arm_selection(window, tmp_path)
    def denied(*a):
        raise PermissionError('Synthetic output storage is read-only')
    monkeypatch.setattr(project, 'new_run_directory', denied)
    dispatch(window, operation, monkeypatch)
    qtbot.waitUntil(lambda: not window.busy)
    assert controller.calls == []
    assert_arm_selection(window, previous)
    assert 'read-only' in window.status_label.text()


def test_synchronous_controller_rejection_keeps_actionable_error(view, tmp_path, qtbot, monkeypatch):
    window, controller = view
    adopt(window, tmp_path)
    previous = arm_selection(window, tmp_path)
    rejected = []
    def reject(command, payload):
        rejected.append(command)
        controller.error.emit({'category': 'invalid_input', 'message': 'Synthetic command schema was rejected'})
        return False
    monkeypatch.setattr(controller, 'start', reject)
    window.start_run()
    qtbot.waitUntil(lambda: not window.busy and bool(rejected))
    assert 'Synthetic command schema was rejected' in window.status_label.text()
    assert 'not started' not in window.status_label.text()
    assert_arm_selection(window, previous)


@pytest.mark.parametrize('profile', ['riscv32-virt', 'verilog-icarus'])
def test_welcome_method_shortcut_selects_workspace_without_dispatch(view, monkeypatch, profile):
    window, controller = view
    from tests.desktop.test_universal import Controller
    backend_controller = Controller()
    monkeypatch.setattr('firmavex.desktop.universal.DesktopController', lambda *a: backend_controller)
    button = window.rv32_button if profile == 'riscv32-virt' else window.hdl_button
    button.click()
    workspace = window._universal_window
    try:
        assert workspace is not None and workspace.profile == profile
        assert not workspace._ready and not workspace.trust_box.isChecked()
        assert not workspace.run_button.isEnabled()
        assert controller.calls == backend_controller.calls == []
        assert window.open_backend(profile)
        assert window._universal_window is workspace
        backend_controller.busy = True
        assert not window.open_backend('verilog-icarus' if profile == 'riscv32-virt' else 'riscv32-virt')
        assert workspace.profile == profile
    finally:
        backend_controller.busy = False
        workspace.close()


def test_unknown_workspace_is_rejected_without_creating_a_window(view):
    window, controller = view
    with pytest.raises(ValueError, match='RV32 or Verilog'):
        window.open_backend('unknown')
    assert window._universal_window is None and controller.calls == []


@pytest.mark.parametrize('profile', ['riscv32-virt', 'verilog-icarus'])
def test_workspace_reopens_after_cancelled_close_only_when_cleanup_is_idle(view, monkeypatch, profile):
    window, controller = view
    from tests.desktop.test_universal import Controller
    backend_controller = Controller()
    monkeypatch.setattr('firmavex.desktop.universal.DesktopController', lambda *a: backend_controller)
    assert window.open_backend(profile)
    workspace = window._universal_window
    try:
        backend_controller.start('synthetic_pending_operation', {})
        workspace.close()
        assert workspace._closing and backend_controller.cancelled
        assert not window.open_backend(profile)
        backend_controller.finish(error={'category': 'cancelled', 'message': 'Synthetic cleanup finished'})
        assert not workspace.isVisible() and not workspace.busy
        assert window.open_backend(profile) and window._universal_window is workspace
        assert not workspace._closing and workspace.isVisible()
        assert workspace.profile_combo.isEnabled() and workspace.check_button.isEnabled()
        assert not workspace.run_button.isEnabled()
        assert backend_controller.calls == [('synthetic_pending_operation', {})]
        assert controller.calls == []
    finally:
        if backend_controller.busy:
            backend_controller.finish(error={'category': 'cancelled', 'message': 'Synthetic test cleanup'})
        workspace.close()

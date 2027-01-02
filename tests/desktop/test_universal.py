"""Synthetic presentation tests; native execution lives in test_real_backends."""

from pathlib import Path

import pytest
from PySide6.QtCore import QObject, Signal, Qt

from firmavex.desktop.universal import UniversalWindow


class Controller(QObject):
    event = Signal(dict)
    result = Signal(dict)
    error = Signal(dict)
    busy_changed = Signal(bool)
    idle = Signal()

    def __init__(self):
        super().__init__()
        self.busy, self.calls, self.cancelled = False, [], False

    def start(self, command, payload):
        if self.busy:
            return False
        self.calls.append((command, payload))
        self.busy = True
        self.busy_changed.emit(True)
        return True

    def cancel(self):
        self.cancelled = self.busy
        return self.busy

    def shutdown(self):
        self.cancel()
        return not self.busy

    def finish(self, record=None, error=None):
        if record is not None:
            self.result.emit(record)
        if error is not None:
            self.error.emit(error)
        self.busy = False
        self.busy_changed.emit(False)
        self.idle.emit()


@pytest.fixture
def view(qtbot, tmp_path):
    controller = Controller()
    window = UniversalWindow(controller, data_root=tmp_path / "user data")
    qtbot.addWidget(window)
    window.show()
    yield window, controller
    if controller.busy:
        controller.finish(error={"category": "cancelled", "message": "synthetic cleanup"})
    window.close()


def select(window, profile):
    window.profile_combo.setCurrentIndex(window.profile_combo.findData(profile))


def test_verification_input_choice_is_explicit_and_disabled_during_job(view, monkeypatch):
    window, controller = view
    root = window.data_root / 'runs' / 'saved'
    root.mkdir(parents=True)
    window.refresh_history()
    window.history.setCurrentItem(window.history.item(0))
    assert not window.verification_include_input.isChecked()
    window.verification_include_input.setChecked(True)
    window.verify_selected()
    assert controller.calls[-1] == ('backend_verify', {'run_dir': str(root), 'include_input': True})
    assert not window.verification_include_input.isEnabled()
    window.cancel_button.click()
    assert controller.cancelled
    controller.finish(error={'category': 'cancelled', 'message': 'Stopped'})
    assert window.verification_include_input.isEnabled()
    window.verification_include_input.setChecked(False)
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', lambda *a: str(root))
    window.verify_folder()
    assert controller.calls[-1] == ('backend_verify', {'run_dir': str(root)})


@pytest.mark.parametrize('profile', ['riscv32-virt', 'verilog-icarus'])
def test_input_verification_through_real_desktop_worker(qtbot, tmp_path, monkeypatch, profile):
    from tests.product.test_verification import retained_input, archive
    window = UniversalWindow(data_root=tmp_path / 'user')
    qtbot.addWidget(window)
    window.show()
    root = tmp_path / 'saved'
    name, _ = retained_input(root, profile)
    before = archive(root)
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', lambda *a: str(root))
    window.result_view.setPlainText('Original result')
    try:
        window.verification_include_input.setChecked(True)
        window.verify_folder()
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        assert window._verification_session['status'] == 'verified'
        assert window.verification_table.item(0, 0).text() == name
        assert 'Recorded backend input' in window.verification_provenance.text()
        assert window.result_view.toPlainText() == 'Original result'
        assert archive(root) == before
    finally:
        window.close()


def ready(window, controller):
    window.check_runtime()
    controller.finish({"status": "tools_available", "measurement_mode": "synthetic_test"})


def test_opening_workspace_or_history_never_dispatches(view):
    window, controller = view
    window.refresh_history()
    assert not controller.calls
    assert window.profile_combo.count() == 3
    assert not window.run_button.isEnabled()
    assert not window.reproduce_button.isEnabled()
    assert "not a security sandbox" in window.notice.text()


@pytest.mark.parametrize('profile', ['cortex-m3-mps2', 'riscv32-virt', 'verilog-icarus'])
def test_inline_workflow_guides_input_readiness_and_explicit_consent(view, profile):
    window, controller = view
    select(window, profile)
    assert 'Choose a compatible input' in window.workflow_hint.text()
    window.source_edit.setText('trusted input')
    assert 'check runtime readiness' in window.workflow_hint.text()
    ready(window, controller)
    assert 'acknowledge trust' in window.workflow_hint.text()
    window.trust_box.setChecked(True)
    assert window.run_button.isEnabled() and 'Ready to submit' in window.workflow_hint.text()
    if profile == 'riscv32-virt':
        window.values_edit.setText('4294967296, 0')
        assert not window.run_button.isEnabled()
        assert 'exactly two uint32' in window.workflow_hint.text()
        window.values_edit.setText('0xffffffff, 0')
        assert not window.trust_box.isChecked() and not window.run_button.isEnabled()
        window.trust_box.setChecked(True)
        assert window.run_button.isEnabled()
    assert [c[0] for c in controller.calls] == ['backend_check']


def test_history_filter_selected_open_and_empty_states_never_execute(view):
    window, controller = view
    assert 'No saved jobs' in window.history_hint.text()
    assert not window.open_selected_button.isEnabled()
    root = window.data_root / 'runs'
    for name in ('2026-alpha', '2026-beta'):
        (root / name).mkdir(parents=True)
    window.refresh_history()
    alpha = next(window.history.item(i) for i in range(2) if 'alpha' in window.history.item(i).text())
    window.history.setCurrentItem(alpha)
    assert window.open_selected_button.isEnabled()
    window.refresh_history()
    assert 'alpha' in window.history.currentItem().text()
    window.history_filter.setText('BETA')
    assert '1 of 2' in window.history_hint.text()
    assert not window.open_selected_button.isEnabled()
    window.open_selected_history()
    assert controller.calls == []
    window.history_filter.setText('missing')
    assert 'No matching run names' in window.history_hint.text()
    window.history_filter.clear()
    window.open_selected_button.click()
    assert controller.calls[-1] == ('backend_inspect', {'run_dir': str(root / '2026-alpha')})
    controller.finish({'status': 'passed', 'evidence': {}})
    assert not window.trust_box.isChecked() and not window.reproduce_button.isEnabled()


def test_history_summaries_and_comparison_are_read_only_and_preserve_selected_result(view):
    window, controller = view
    root = window.data_root / 'runs'
    for name in ('left', 'right'):
        (root / name).mkdir(parents=True)
    window.refresh_history()
    assert not window.compare_button.isEnabled()
    items = {window.history.item(i).text(): window.history.item(i) for i in range(2)}
    window.history.setCurrentItem(items['left'])
    window.pin_button.click()
    assert controller.calls == [] and not window.compare_button.isEnabled()
    window.history.setCurrentItem(items['right'])
    assert window.compare_button.isEnabled()
    window.active_run = root / 'left'
    window.record = {'status': 'passed', 'evidence': {}}
    window.result_view.setPlainText('Retained evidence')
    window.history_summary_button.click()
    assert controller.calls[-1][0] == 'backend_history'
    entries = [{'run_dir': str(root / name), 'inspection': 'validated', 'state': 'completed',
                'fields': {'backend': 'riscv32-virt', 'status': 'passed'},
                'evidence_reference': str(root / name / 'result.json')} for name in ('left', 'right')]
    controller.finish({'entries': entries, 'read_only': True})
    assert all('last inspected: validated' in window.history.item(i).text() for i in range(2))
    assert window.result_view.toPlainText() == 'Retained evidence'
    window.history_filter.setText('right')
    assert '1 of 2' in window.history_hint.text()
    window.compare_button.click()
    assert controller.calls[-1] == ('backend_compare', {'left': str(root / 'left'), 'right': str(root / 'right')})
    controller.finish({'left': entries[0], 'right': entries[1], 'rows': [
        {'field': 'status', 'comparison': 'unchanged', 'left': 'passed', 'right': 'passed'},
        {'field': 'measurement', 'comparison': 'unavailable', 'left': None, 'right': None}],
        'scope': 'Saved metadata only', 'read_only': True})
    assert window.comparison_view.item(1, 0).text() == 'status'
    assert window.comparison_view.item(1, 3).text() == 'unchanged'
    assert window.comparison_view.item(2, 3).text() == 'unavailable'
    assert window.tabs.currentWidget() is window.comparison_panel
    assert window.active_run == root / 'left' and window.result_view.toPlainText() == 'Retained evidence'
    # Cancellation cannot leave a stale comparison presented as a new result.
    window.compare_selected()
    assert window.comparison_view.rowCount() == 0
    controller.finish(error={'category': 'cancelled', 'message': 'Read-only review cancelled'})
    assert window.result_view.toPlainText() == 'Retained evidence'
    assert 'cancelled' in window.operation_view.toPlainText()
    assert not window.trust_box.isChecked()
    window.refresh_history()
    assert all('last inspected:' not in window.history.item(i).text() for i in range(2))


def test_outcome_filter_combines_names_last_inspection_and_preserves_selection(view):
    window, controller = view
    root = window.data_root / 'runs'
    for name in ('alpha', 'beta', 'unknown'):
        (root / name).mkdir(parents=True)
    window.refresh_history()
    selected = next(window.history.item(i) for i in range(3) if window.history.item(i).text() == 'alpha')
    window.history.setCurrentItem(selected)
    window._history_summaries = {
        str(root / 'alpha'): {'inspection': 'validated', 'fields': {'status': 'triggered'}},
        str(root / 'beta'): {'inspection': 'validated', 'fields': {'status': 'passed'}}}
    window.outcome_filter.setCurrentIndex(window.outcome_filter.findData('no_failure'))
    assert selected.isHidden() and not window.open_selected_button.isEnabled()
    window.outcome_filter.setCurrentIndex(window.outcome_filter.findData('observed_failure'))
    assert not selected.isHidden() and window.history.currentItem() is selected
    window.history_filter.setText('beta')
    assert all(window.history.item(i).isHidden() for i in range(3))
    # Summaries can still be requested when the outcome filter hides all rows.
    assert window.history_summary_button.isEnabled()
    assert controller.calls == []
    window.history_filter.clear()
    window.outcome_filter.setCurrentIndex(window.outcome_filter.findData('unknown'))
    assert sum(not window.history.item(i).isHidden() for i in range(3)) == 1


def test_comparison_folder_navigation_and_bounded_read_only_table(view, monkeypatch):
    window, controller = view
    answers = iter(['/legacy/left', '/shared/right'])
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', lambda *a: next(answers))
    window.pick_comparison_left()
    assert controller.calls == []
    window.pick_comparison_right()
    assert controller.calls[-1] == ('backend_compare', {'left': '/legacy/left', 'right': '/shared/right'})
    entry = {'run_dir': 'x' * 5000, 'evidence_reference': 'run.sqlite3',
             'integrity': {'state': 'verified', 'scope': 'Registered artifact checks only'}}
    controller.finish({'left': entry, 'right': entry, 'scope': 'Not execution verification',
                       'rows': [{'field': 'status', 'left': 'configured_failure_observed', 'right': None, 'comparison': 'unavailable'}]})
    assert len(window.comparison_view.item(0, 1).text()) <= 301
    assert len(window.comparison_view.item(0, 1).toolTip()) <= 1001
    assert window.comparison_view.item(1, 3).text() == 'unavailable'
    assert window.comparison_view.editTriggers() == window.comparison_view.EditTrigger.NoEditTriggers
    assert window.record is None and not window.trust_box.isChecked()


def test_live_verification_progress_cancel_and_partial_results_preserve_other_views(view):
    window, controller = view
    root = window.data_root / 'runs'
    (root / 'saved').mkdir(parents=True)
    window.refresh_history()
    window.history.setCurrentItem(window.history.item(0))
    window.active_run = root / 'saved'
    window.record = {'status': 'passed', 'evidence': {}}
    window.result_view.setPlainText('Retained evidence')
    window.comparison_view.setRowCount(1)
    window.log_view.setPlainText('Retained execution progress')
    assert not window.verification_progress.isTextVisible()
    window.verify_button.click()
    assert controller.calls[-1] == ('backend_verify', {'run_dir': str(root / 'saved')})
    assert window.verification_progress.maximum() == 0
    assert window.tabs.currentWidget() is window.verification_panel
    rows = [{'name': 'a.bin', 'state': 'pending'}, {'name': '<unsafe>\x00' + 'x' * 1000, 'state': 'pending'}]
    controller.event.emit({'payload': {'type': 'verification_progress', 'phase': 'inventory',
                                      'items': rows, 'completed': 0, 'total': 2}})
    assert window.verification_progress.maximum() == 2 and window.verification_progress.value() == 0
    assert len(window.verification_table.item(1, 0).text()) <= 161
    assert '\x00' not in window.verification_table.item(1, 0).text()
    controller.event.emit({'payload': {'type': 'verification_progress', 'phase': 'artifact', 'index': 0,
                                      'item': {'name': 'a.bin', 'state': 'hash_match'}, 'completed': 1, 'total': 2}})
    assert window.verification_progress.value() == 1
    window.cancel_button.click()
    assert controller.cancelled and not window.cancel_button.isEnabled()
    controller.finish({'status': 'cancelled', 'success': False, 'read_only': True,
                       'items': [{'name': 'a.bin', 'state': 'hash_match'}, {'name': 'b.bin', 'state': 'cancelled'}],
                       'completed': 1, 'total': 2, 'diagnostic': 'Completed checks retained; no overall verification.'})
    assert window.verification_table.item(0, 1).text() == 'hash_match'
    assert window.verification_table.item(1, 1).text() == 'cancelled'
    assert 'cancelled' in window.verification_label.text()
    assert window.result_view.toPlainText() == 'Retained evidence'
    assert window.comparison_view.rowCount() == 1 and window.active_run == root / 'saved'
    assert window.log_view.toPlainText() == 'Retained execution progress'
    assert window.history.currentItem().data(Qt.ItemDataRole.UserRole) == str(root / 'saved')
    assert not window.trust_box.isChecked()


def test_verification_worker_error_preserves_completed_rows_as_partial(view, monkeypatch):
    window, controller = view
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', lambda *a: '/saved')
    window.verify_folder_button.click()
    assert controller.calls[-1] == ('backend_verify', {'run_dir': '/saved'})
    controller.event.emit({'payload': {'type': 'verification_progress', 'phase': 'inventory', 'completed': 0, 'total': 2,
        'items': [{'name': 'a', 'state': 'hash_match'}, {'name': 'b', 'state': 'checking'}]}})
    controller.finish(error={'category': 'worker_failure', 'message': 'Worker interrupted'})
    assert window.verification_table.item(0, 1).text() == 'hash_match'
    assert window.verification_table.item(1, 1).text() == 'not_checked'
    assert 'no overall verification result' in window.verification_label.text()
    assert window._verification_session['provenance']['completion'] == 'failed'
    assert window._verification_session['provenance']['partial']
    assert window._verification_session['freshness']['state'] == 'unknown'
    assert window.verification_export_button.isEnabled()


def test_large_session_verification_preview_does_not_claim_a_saved_report(view):
    window, controller = view
    window._start('backend_verify', {'run_dir': '/saved'})
    controller.finish({'status': 'failed', 'success': False, 'read_only': True, 'completed': 1, 'total': 256,
        'items': [{'name': '"' * 160, 'state': 'not_checked'} for _ in range(256)]})
    text = window.operation_view.toPlainText()
    assert len(text) < 66000 and 'no verification report was saved' in text
    assert 'complete record remains on disk' not in text
    assert window.verification_table.rowCount() == 256


def test_verification_with_real_supervised_worker_preserves_views_and_evidence(qtbot, tmp_path, monkeypatch):
    """Real worker transport and file checks; saved measurement stays synthetic."""
    import hashlib
    import json
    from PySide6.QtWidgets import QApplication
    from firmavex.desktop.window import MainWindow
    main = MainWindow(data_root=tmp_path / 'supervised verification')
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend('verilog-icarus')
    window = main._universal_window
    root = window.data_root / 'runs' / 'saved'
    root.mkdir(parents=True)
    data = b'synthetic retained waveform'
    (root / 'trace.vcd').write_bytes(data)
    admission = {'attempt_id': 'synthetic', 'profile': {'id': 'verilog-icarus'}, 'values': []}
    (root / 'admission.json').write_text(json.dumps(admission), encoding='utf-8')
    (root / 'result.json').write_text(json.dumps({'schema_version': 1, 'status': 'passed',
        'evidence': {'admission': admission, 'measurement_mode': 'synthetic_test',
                     'artifacts': [{'name': 'trace.vcd', 'size_bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}]}}), encoding='utf-8')
    before = {p.name: p.read_bytes() for p in root.iterdir()}
    window.refresh_history()
    window.history.setCurrentItem(window.history.item(0))
    try:
        window.inspect(root)
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        assert window.active_run == root and window.record['status'] == 'passed'
        window.history.setCurrentItem(window.history.item(0))
        window.result_view.setPlainText('Original evidence view')
        window.log_view.setPlainText('Original execution log')
        window.comparison_view.setRowCount(1)
        window.verify_selected()
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        assert window.verification_table.rowCount() == 1
        assert window.verification_table.item(0, 1).text() == 'hash_match'
        assert window.verification_label.text().startswith('verified')
        assert 'Freshness: unknown' in window.verification_provenance.text()
        window.check_verification_changes()
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        assert 'no_observed_metadata_changes' in window.verification_provenance.text()
        picker = 'firmavex.desktop.universal.QFileDialog.getExistingDirectory'
        monkeypatch.setattr(picker, lambda *args: '')
        window.export_verification_report()
        assert not window.busy
        monkeypatch.setattr(picker, lambda *args: str(tmp_path))
        window.export_verification_report()
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        assert list(tmp_path.glob('firmavex-verification-*/verification.txt'))
        assert window.result_view.toPlainText() == 'Original evidence view'
        assert window.log_view.toPlainText() == 'Original execution log'
        assert window.comparison_view.rowCount() == 1
        assert not window.trust_box.isChecked()
        monkeypatch.setattr(picker, lambda *args: '')
        window.export()
        assert not window.busy and QApplication.activeModalWidget() is window
        monkeypatch.setattr(picker, lambda *args: str(tmp_path))
        window.export()
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        assert list(tmp_path.glob('firmavex-backend-export-*/REPORT.md')), window.operation_view.toPlainText()
        assert window.close() and QApplication.activeModalWidget() is None
        assert {p.name: p.read_bytes() for p in root.iterdir()} == before
    finally:
        if window.busy:
            window.controller.cancel()
            qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        window.close()


@pytest.mark.parametrize('profile', ['cortex-m3-mps2', 'riscv32-virt', 'verilog-icarus'])
def test_saved_context_and_evidence_survive_administrative_operations(view, tmp_path, profile):
    window, controller = view
    window.inspect(tmp_path / 'saved-run')
    record = {'status': 'passed', 'evidence': {'admission': {'profile': {'id': profile}}}}
    controller.finish(record)
    evidence = window.result_view.toPlainText()
    explanation = window.summary_view.toPlainText()
    context = window.result_context_label.text()
    assert profile in context and 'saved-run' in context
    select(window, 'verilog-icarus' if profile != 'verilog-icarus' else 'riscv32-virt')
    for command in ('backend_check', 'backend_prepare', 'backend_export'):
        window._start(command, {})
        controller.finish({'status': 'tools_available'})
        assert window.result_view.toPlainText() == evidence
        assert window.summary_view.toPlainText() == explanation
        assert window.result_context_label.text() == context
        assert window.record == record
        assert window.tabs.currentWidget() is window.operation_view
        window._start(command, {})
        controller.finish(error={'category': 'io_error', 'message': 'Operation could not complete'})
        assert window.result_view.toPlainText() == evidence
        assert window.summary_view.toPlainText() == explanation
        assert window.result_context_label.text() == context
        assert 'io_error' in window.operation_view.toPlainText()
    assert not window.trust_box.isChecked()


@pytest.mark.parametrize('command', ['backend_reproduce', 'backend_inspect'])
@pytest.mark.parametrize('status', ['triggered', 'not_discovered', 'infrastructure_failure', 'cancelled'])
def test_nested_arm_replay_summary_fresh_and_saved(view, tmp_path, command, status):
    from copy import deepcopy
    import json
    window, controller = view
    # Even when the currently selected target is HDL, use the saved ARM identity.
    select(window, 'verilog-icarus')
    record = {'status': status, 'evidence': {
        'admission': {'profile': {'id': 'cortex-m3-mps2'}, 'reproduction_of': '/saved'},
        'measurement_mode': 'synthetic_test', 'cleanup_verified': False,
        'legacy_result': {'kind': 'firmavex_product_result', 'outcome': 'infrastructure_failure',
            'state': 'failed', 'measurement_mode': 'synthetic_test', 'execution_evidence': 'incomplete',
            'triggering_input': [2, 1], 'accounting': {'infrastructure_failures': 1},
            'reproduction': {'input': [2, 1], 'requested_attempts': 3, 'completed_observations': 1,
                             'matching_observations': 1, 'status': 'indeterminate'}}}}
    original = deepcopy(record)
    if command == 'backend_inspect':
        window.inspect(tmp_path / 'saved')
        envelope = record
    else:
        window._start(command, {}, output=tmp_path / 'fresh')
        envelope = {'status': status, 'result': record, 'outcome_matches': False}
    controller.finish(envelope)
    text = window.summary_view.toPlainText()
    assert 'ARM reproduction summary' in text and 'Saved replay input: [2, 1]' in text
    assert 'Recorded backend status: ' + status in text
    assert 'Recorded reproduction status: indeterminate' in text
    assert 'Infrastructure failures: 1' in text and 'Cleanup verified: False' in text
    assert window.record == original
    assert json.loads(window.result_view.toPlainText()) == envelope
    assert not window.reproduce_button.isEnabled()  # Trust is not granted by rendering.
    assert window.export_button.isEnabled() and len(controller.calls) == 1
    window.inspect(tmp_path / 'no-replay')
    controller.finish({'status': 'passed', 'evidence': {}})
    assert 'ARM reproduction summary' not in window.summary_view.toPlainText()


def test_cancelled_arm_partial_error_shows_unknown_counts_without_enabling_actions(view, tmp_path):
    from copy import deepcopy
    window, controller = view
    window._start('backend_reproduce', {}, output=tmp_path / 'cancelled')
    error = {'category': 'cancelled', 'message': 'Interrupted; inspect saved evidence.',
             'details': {'partial_result': {'status': 'cancelled', 'evidence': {
                 'admission': {'profile': {'id': 'cortex-m3-mps2'}, 'reproduction_of': '/saved'},
                 'accounting': 'see authoritative arm-run SQLite'}}}}
    original = deepcopy(error)
    controller.finish(error=error)
    text = window.summary_view.toPlainText()
    assert 'ARM reproduction summary' in text
    assert 'Recorded backend status: cancelled' in text
    assert 'Requested repetitions: unknown' in text
    assert 'Matching failure observations: unknown' in text
    assert window.record is None and error == original
    assert not window.reproduce_button.isEnabled() and not window.export_button.isEnabled()


@pytest.mark.parametrize("profile,values_visible,timeout_enabled,capability", [
    ("cortex-m3-mps2", False, False, "search"),
    ("riscv32-virt", True, True, "symbol-observation"),
    ("verilog-icarus", False, True, "testbench"),
])
def test_controls_follow_capabilities(view, profile, values_visible, timeout_enabled, capability):
    window, _ = view
    select(window, profile)
    assert window.values_edit.isVisible() == values_visible
    assert window.timeout_spin.isEnabled() == timeout_enabled
    assert capability in window.capability_label.text()
    assert "native qualification" in window.capability_label.text()


def test_readiness_never_runs_a_guest_and_missing_tools_stay_unavailable(view):
    window, controller = view
    select(window, "verilog-icarus")
    window.check_runtime()
    assert controller.calls == [("backend_check", {"profile": "verilog-icarus"})]
    controller.finish({"status": "missing_dependency", "reason": "Install Icarus"})
    assert not window._ready and not window.run_button.isEnabled()
    assert "nothing executed" in window.status_label.text()


def test_failed_check_error_cannot_retain_old_ready_state(view):
    window, controller = view
    ready(window, controller)
    window.check_runtime()
    controller.finish(error={"category": "missing_dependency", "message": "GDB missing"})
    assert not window._ready and "GDB missing" in window.status_label.text()


@pytest.mark.parametrize("profile,source", [
    ("cortex-m3-mps2", "project.json"), ("riscv32-virt", "user.elf"), ("verilog-icarus", "counter.v"),
])
def test_untrusted_user_input_is_rejected_before_dispatch(view, profile, source):
    window, controller = view
    select(window, profile)
    ready(window, controller)
    window.source_edit.setText(source)
    before = len(controller.calls)
    window.execute()
    assert len(controller.calls) == before
    assert "untrusted" in window.status_label.text()


def test_readiness_required_even_when_a_trust_box_is_checked(view):
    window, controller = view
    window.source_edit.setText("project.json")
    window.trust_box.setChecked(True)
    window.execute()
    assert not controller.calls and "readiness" in window.status_label.text()


def test_valid_rv_request_preserves_values_limits_and_explicit_trust(view):
    window, controller = view
    select(window, "riscv32-virt")
    ready(window, controller)
    window.source_edit.setText("firmware with spaces.elf")
    window.trust_box.setChecked(True)
    window.values_edit.setText("0xffffffff, 2")
    window.timeout_spin.setValue(17.5)
    window.artifact_spin.setValue(3)
    window.trust_box.setChecked(True)
    window.execute()
    command, payload = controller.calls[-1]
    assert command == "backend_execute"
    assert payload["trust"] == "trusted_project"
    assert payload["request"]["values"] == [0xFFFFFFFF, 2]
    assert payload["request"]["limits"]["timeout_seconds"] == 17.5
    assert payload["request"]["limits"]["artifact_bytes"] == 3 * 1024 * 1024
    assert Path(payload["output_dir"]).parent == window.data_root / "runs"
    assert not window.profile_combo.isEnabled() and window.cancel_button.isEnabled()


@pytest.mark.parametrize("values", ["-1, 0", "4294967296, 0", "1", "1 2 3", "one, two", ""])
def test_invalid_rv_vectors_do_not_dispatch(view, values):
    window, controller = view
    select(window, "riscv32-virt")
    ready(window, controller)
    window.source_edit.setText("firmware.elf")
    window.trust_box.setChecked(True)
    window.values_edit.setText(values)
    window.trust_box.setChecked(True)
    before = len(controller.calls)
    window.execute()
    assert len(controller.calls) == before
    assert "invalid_input" in window.status_label.text()


@pytest.mark.parametrize("source", [{"path": "/owned/counter.v"}, "/owned/counter.v"])
def test_builtin_preparation_marks_only_the_exact_returned_source_trusted(view, source):
    window, controller = view
    select(window, "verilog-icarus")
    window.prepare_example()
    assert controller.calls[-1][0] == "backend_prepare"
    controller.finish({"source": source, "execution_performed": False})
    assert window.source_edit.text() == "/owned/counter.v"
    assert not window.trust_box.isChecked()
    window.trust_box.setChecked(True)
    assert window._trust() == "trusted_example"
    assert not window._ready and "no target execution" in window.status_label.text()
    window.source_edit.setText("/unknown/counter.v")
    assert not window.trust_box.isChecked() and window._example_source is None


def test_arm_example_uses_project_configuration_not_an_elf_path(view):
    window, controller = view
    window.prepare_example()
    controller.finish({"config_file": "/owned/project.json", "firmware_file": "/owned/example.elf"})
    assert window.source_edit.text() == "/owned/project.json"


def test_prepared_example_still_requires_runtime_trust_acknowledgement(view):
    window, controller = view
    select(window, "verilog-icarus")
    ready(window, controller)
    window.prepare_example()
    controller.finish({"source": "/owned/counter.v", "execution_performed": False})
    before = len(controller.calls)
    window.execute()
    assert len(controller.calls) == before and not window.run_button.isEnabled()
    window.trust_box.setChecked(True)
    window.execute()
    assert controller.calls[-1][0] == "backend_execute"
    assert controller.calls[-1][1]["trust"] == "trusted_example"


def test_switching_profile_invalidates_trust_and_readiness(view):
    window, controller = view
    ready(window, controller)
    window.source_edit.setText("project.json")
    window.trust_box.setChecked(True)
    select(window, "verilog-icarus")
    assert not window._ready and not window.trust_box.isChecked()
    assert window.source_edit.text() == ""


def test_result_failure_is_not_labeled_as_success_or_reproducible(view):
    window, controller = view
    window._start("backend_execute", {}, output=Path("/owned/failed"))
    controller.finish({"status": "infrastructure_failure", "evidence": {"error": "timeout", "cleanup_verified": False}})
    assert window.record["status"] == "infrastructure_failure"
    assert "infrastructure_failure" in window.status_label.text()
    assert not window.reproduce_button.isEnabled() and window.export_button.isEnabled()
    assert "timeout" in window.result_view.toPlainText()


def test_saved_record_is_read_only_and_reproduction_requires_new_trust(view):
    window, controller = view
    window.source_edit.setText("/owned/counter.v")
    window.trust_box.setChecked(True)
    window.inspect(Path("/saved/run"))
    assert controller.calls[-1] == ("backend_inspect", {"run_dir": str(Path("/saved/run"))})
    controller.finish({"status": "triggered", "evidence": {"measurement_mode": "synthetic_test"}})
    assert not window.trust_box.isChecked() and not window.reproduce_button.isEnabled()
    window.trust_box.setChecked(True)
    assert window.reproduce_button.isEnabled()
    window.reproduce()
    command, payload = controller.calls[-1]
    assert command == "backend_reproduce" and Path(payload["run_dir"]) == Path("/saved/run")
    assert payload["trust"] == "trusted_project"
    assert window.active_run != Path("/saved/run") and window.record is None


def test_history_survives_reopening_and_ignores_links(view, tmp_path, qtbot):
    window, controller = view
    root = window.data_root / "runs"
    (root / "completed-run").mkdir(parents=True)
    try:
        (root / "linked-run").symlink_to(root / "completed-run", target_is_directory=True)
    except OSError:
        pass
    window.refresh_history()
    assert window.history.count() == 1 and not controller.calls
    window.open_history_item(window.history.item(0))
    assert controller.calls[-1][0] == "backend_inspect"
    controller.finish({"status": "incomplete", "evidence": {"accounting": "unknown"}})
    assert not window.reproduce_button.isEnabled()


def test_cancel_and_close_wait_for_worker_cleanup(view, qtbot):
    window, controller = view
    window._start("backend_execute", {}, output=Path("/owned/cancelled"))
    window.close()
    assert controller.cancelled and window.isVisible()
    assert "process-tree cleanup" in window.status_label.text()
    controller.finish({"status": "cancelled", "evidence": {"cleanup_verified": True}})
    qtbot.waitUntil(lambda: not window.isVisible())


@pytest.mark.parametrize("change", ["run", "record", "session"])
def test_export_rejects_stale_folder_choice(view, tmp_path, monkeypatch, change):
    window, controller = view
    window.active_run = tmp_path / "original"
    window.record = {"status": "passed", "evidence": {}}
    window._verification_session = {"provenance": {"archive": str(window.active_run)}}
    export = window.export_verification_report if change == "session" else window.export

    def switch_selection(*args):
        if change == "run":
            window.active_run = tmp_path / "other"
        elif change == "record":
            window.record = dict(window.record)
        else:
            window._verification_session = dict(window._verification_session)
        return str(tmp_path)

    picker = "firmavex.desktop.universal.QFileDialog.getExistingDirectory"
    monkeypatch.setattr(picker, switch_selection)
    export()
    assert not controller.calls and not window.busy

    monkeypatch.setattr(picker, lambda *args: str(tmp_path))
    export()
    (command, payload), = controller.calls
    assert Path(payload["output_dir"]).parent == tmp_path
    if change == "session":
        assert command == "backend_verification_review"
        assert payload["session"] == window._verification_session
    else:
        assert command == "backend_export"
        assert Path(payload["run_dir"]) == window.active_run


def test_export_uses_a_fresh_directory_and_preserves_the_run(view, tmp_path, monkeypatch):
    window, controller = view
    window.active_run = Path("/owned/run")
    window.record = {"status": "passed", "evidence": {}}
    monkeypatch.setattr("firmavex.desktop.universal.QFileDialog.getExistingDirectory", lambda *a: str(tmp_path))
    window.export()
    command, payload = controller.calls[-1]
    assert command == "backend_export" and Path(payload["run_dir"]) == Path("/owned/run")
    assert Path(payload["output_dir"]).parent == tmp_path
    assert not Path(payload["output_dir"]).exists()
    assert window.active_run == Path("/owned/run")


def test_ui_diagnostic_and_event_previews_are_bounded(view):
    window, controller = view
    window._progress({"kind": "progress", "payload": {"message": "actual worker phase", "diagnostic": "x" * 100000}})
    assert len(window.log_view.toPlainText()) <= 8192
    assert "actual worker phase" in window.status_label.text()
    window._result({"status": "infrastructure_failure", "evidence": {"error": "x" * 100000}})
    assert len(window.result_view.toPlainText()) < 66000
    assert "complete record remains on disk" in window.result_view.toPlainText()


def test_main_window_keeps_old_navigation_and_opens_workspace_without_execution(qtbot, tmp_path):
    from firmavex.desktop.window import MainWindow
    window = MainWindow(Controller(), data_root=tmp_path / "application")
    qtbot.addWidget(window)
    window.show()
    assert window.navigation.count() == 4
    window.show_backends()
    child = window._universal_window
    assert child is not None and child.isVisible() and not child.busy
    assert child.windowModality() == Qt.WindowModality.WindowModal
    assert window.navigation.count() == 4
    child.arm_configuration_requested.emit()
    assert window.navigation.currentRow() == 1 and not child.isVisible()
    window.close()


def test_main_close_preserves_a_running_backend_until_cleanup(qtbot, tmp_path):
    from firmavex.desktop.window import MainWindow
    main = MainWindow(Controller(), data_root=tmp_path / "application")
    qtbot.addWidget(main)
    main.show()
    controller = Controller()
    child = UniversalWindow(controller, data_root=tmp_path / "application", parent=main)
    main._universal_window = child
    child.controller.idle.connect(main._backend_idle)
    child.show()
    child._start("backend_execute", {}, output=Path("/owned/active"))
    main.close()
    assert main.isVisible() and child.isVisible() and controller.cancelled
    assert main._closing and child._closing
    controller.finish({"status": "cancelled", "evidence": {"cleanup_verified": True}})
    qtbot.waitUntil(lambda: not main.isVisible() and not child.isVisible())


def test_human_summary_preserves_raw_evidence_and_qualification_limits(view):
    window, controller = view
    window._job = 'backend_inspect'
    record = {'schema_version':1, 'status':'infrastructure_failure',
              'evidence':{'measurement_mode':'synthetic_test','cleanup_verified':False}}
    window._result(record)
    assert 'could not be completed reliably' in window.summary_view.toPlainText()
    assert 'synthetic_test' in window.result_view.toPlainText()
    assert window.record == record
    assert not window.reproduce_button.isEnabled()


@pytest.mark.parametrize("command", ["backend_execute", "backend_inspect"])
def test_compiler_diagnostics_in_fresh_and_saved_results(view, tmp_path, command):
    from copy import deepcopy
    import json
    window, controller = view
    # Saved identity, not the currently selected ARM profile, controls display.
    record = {"schema_version": 1, "status": "invalid_input", "evidence": {
        "backend": "verilog-icarus", "measurement_mode": "unverified",
        "cleanup_verified": True, "compile_stderr": "testbench.v:2: syntax error\n<bad>\x00",
        "compile_stdout": "", "admission": {"profile": {"id": "verilog-icarus"}},
    }}
    original = deepcopy(record)
    if command == "backend_inspect":
        window.inspect(tmp_path / "saved-run")
    else:
        window._start(command, {}, output=tmp_path / "fresh-run")
    controller.finish(record)
    text = window.summary_view.toPlainText()
    assert "Compiler diagnostics\nstderr:\ntestbench.v:2: syntax error" in text
    assert "<bad>\ufffd" in text and "\x00" not in text
    assert "Recorded outcome: invalid_input" in text
    assert "Measurement: unverified" in text and "Cleanup verified: True" in text
    assert window.record == original
    assert json.loads(window.result_view.toPlainText()) == original
    assert not window.reproduce_button.isEnabled() and window.export_button.isEnabled()
    assert [call[0] for call in controller.calls] == [command]
    # A later result must not retain stale compiler diagnostics.
    window.inspect(tmp_path / "another-run")
    controller.finish({"status": "passed", "evidence": {"backend": "verilog-icarus"}})
    assert "Compiler diagnostics" not in window.summary_view.toPlainText()


def test_verification_provenance_review_and_export_cancellation(view, monkeypatch):
    window, controller = view
    assert not window.freshness_button.isEnabled()
    window._start('backend_verify', {'run_dir': '/synthetic/archive'})
    session = {'status': 'cancelled', 'items': [], 'provenance': {
        'archive': '/synthetic/archive', 'started_at': '2026-10-21T00:00:00+00:00',
        'finished_at': '2026-10-21T00:00:01+00:00', 'scope': 'Listed backend artifacts',
        'completion': 'cancelled', 'partial': True}, 'freshness': {'state': 'unknown'}}
    controller.finish(session)
    assert 'cancelled (partial)' in window.verification_provenance.text()
    assert 'Freshness: unknown' in window.verification_provenance.text()
    assert window.freshness_button.isEnabled()
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', lambda *a: '')
    count = len(controller.calls)
    window.export_verification_report()
    assert len(controller.calls) == count
    window.check_verification_changes()
    assert controller.calls[-1] == ('backend_verification_review', {'session': session})
    assert not window.verification_export_button.isEnabled()
    controller.finish({'freshness': {'state': 'stale', 'checked_at': '2026-10-21T00:00:02+00:00'}})
    assert 'Freshness: stale' in window.verification_provenance.text()
    assert window._verification_session['status'] == 'cancelled'


def test_named_snapshot_open_resets_consent_and_scopes_history(view, tmp_path):
    from firmavex.backends.api import Request, request_to_dict
    from firmavex.product.workspace import save
    window, controller = view
    source = tmp_path / 'custom.v'
    source.write_text('module testbench; initial $display("FIRMAVEX_TEST_RESULT=PASS"); endmodule')
    saved = save(tmp_path / 'configurations', 'Custom counter', request_to_dict(Request('verilog-icarus', source)))
    (Path(saved['configuration']) / 'runs' / 'legacy').mkdir(parents=True)
    window.trust_box.setChecked(True)
    window._start('backend_configurations', {'action': 'open', 'configuration': saved['configuration']})
    controller.finish(saved)
    assert window._saved_configuration['identity'] == saved['identity']
    assert not window.trust_box.isChecked() and not window._ready
    assert window.source_edit.text() == saved['request']['source']
    assert window.history.count() == 1
    assert 'legacy' == window.history.item(0).text()
    assert all(command != 'backend_configuration_execute' for command, _ in controller.calls)
    window.check_runtime()
    controller.finish({'status': 'tools_available'})
    window.trust_box.setChecked(True)
    window.execute()
    command, payload = controller.calls[-1]
    assert command == 'backend_configuration_execute'
    assert Path(payload['output_dir']).parent == Path(saved['configuration']) / 'runs'
    controller.finish({'status': 'passed', 'evidence': {'measurement_mode': 'synthetic_test'}})
    window.timeout_spin.setValue(12)
    assert window._saved_configuration is None and not window.trust_box.isChecked()
    assert window._associated_history is None


def test_configuration_revision_dialog_cancellation_and_preflight_preserve_result(view, tmp_path, monkeypatch):
    from firmavex.backends.api import Request, request_to_dict
    from firmavex.product.workspace import save
    window, controller = view
    source = tmp_path / 'custom.v'
    source.write_text('module testbench; endmodule')
    saved = save(tmp_path / 'configs', 'test', request_to_dict(Request('verilog-icarus', source)))
    window._apply_configuration(saved)
    window.result_view.setPlainText('Previous evidence')
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getOpenFileName', lambda *a: ('', ''))
    window.import_revision()
    assert not controller.calls
    window.preflight()
    assert controller.calls[-1][0] == 'backend_preflight'
    controller.finish({'status': 'static_checks_passed', 'execution_performed': False, 'findings': ['syntax unverified']})
    assert window.result_view.toPlainText() == 'Previous evidence'
    assert not window.trust_box.isChecked()
    assert window._saved_configuration['identity'] == saved['identity']


@pytest.mark.parametrize('action,change', [
    ('pick_source', 'reopen'), ('pick_diagnostic_artifact', 'reopen'), ('import_revision', 'reopen'),
    ('pick_source', 'switch_profile'), ('import_revision', 'switch_profile'),
])
def test_late_file_choice_cannot_change_workspace(view, tmp_path, monkeypatch, action, change):
    from firmavex.backends.api import Request, request_to_dict
    from firmavex.product.workspace import save

    window, controller = view
    source = tmp_path / 'original.v'
    source.write_text('module testbench; endmodule')
    saved = save(tmp_path / 'configs', 'original', request_to_dict(Request('verilog-icarus', source)))
    window._apply_configuration(saved)
    original = window.source_edit.text()
    inspected = []

    def late_choice(owner, *args):
        if change == 'reopen':
            assert owner.close()
            owner.show()
        else:
            select(owner, 'riscv32-virt')
        return str(tmp_path / 'stale.v'), ''

    def inspect(path):
        inspected.append(path)
        return 'Diagnostic'

    monkeypatch.setattr('firmavex.desktop.universal.inspect_artifact', inspect)
    picker = 'firmavex.desktop.universal.QFileDialog.getOpenFileName'
    monkeypatch.setattr(picker, late_choice)
    getattr(window, action)()
    assert not controller.calls and not inspected
    if change == 'switch_profile':
        assert window.profile == 'riscv32-virt' and not window.source_edit.text()
        assert window._saved_configuration is None
        window._apply_configuration(saved)
    assert window.source_edit.text() == original and window._saved_configuration is saved

    fresh = str(tmp_path / 'fresh.v')
    monkeypatch.setattr(picker, lambda *args: (fresh, ''))
    getattr(window, action)()
    if action == 'pick_source':
        assert window.source_edit.text() == fresh
    elif action == 'pick_diagnostic_artifact':
        assert inspected == [fresh]
    else:
        (command, payload), = controller.calls
        assert command == 'backend_configurations' and payload['action'] == 'revise'
        assert payload['request']['source'] == fresh


def test_arm_context_execution_uses_pinned_selection_and_project_history(view, tmp_path):
    window, controller = view
    project = tmp_path / 'arm'
    (project / 'runs' / 'old').mkdir(parents=True)
    context = {'source': str(project / 'selected.json'), 'project': str(project),
               'sha256': 'a' * 64, 'firmware_sha256': 'b' * 64}
    window.select_arm_context(context)
    assert window.source_edit.text() == context['source'] and window.history.count() == 1
    assert not controller.calls and not window.trust_box.isChecked()
    window.check_runtime()
    controller.finish({'status': 'tools_available'})
    window.trust_box.setChecked(True)
    window.execute()
    command, payload = controller.calls[-1]
    assert command == 'backend_execute'
    assert payload['input_sha256'] == context['sha256']
    assert payload['firmware_sha256'] == context['firmware_sha256']
    assert Path(payload['output_dir']).parent == project / 'runs'
    controller.finish({'status': 'cancelled', 'evidence': {}})


def test_configuration_controls_use_existing_tab_space_without_widening_window(view):
    window, controller = view
    index = window.tabs.indexOf(window.configuration_panel)
    assert index >= 0 and window.tabs.tabText(index) == 'Configurations'
    # Measure the existing execution/review layout in the same native font/DPI.
    # An absolute pixel cutoff would mistake host scaling for a regression.
    window.tabs.removeTab(index)
    from PySide6.QtWidgets import QApplication
    QApplication.processEvents()
    baseline = window.minimumSizeHint().width()
    window.tabs.insertTab(index, window.configuration_panel, 'Configurations')
    window.tabs.setCurrentIndex(index)
    QApplication.processEvents()
    assert window.configuration_save.isVisible()
    widths = {'existing_layout': baseline, 'with_configurations': window.minimumSizeHint().width()}
    assert widths['with_configurations'] <= baseline, widths
    window._start('backend_configurations', {'action': 'list', 'root': str(window.data_root / 'configurations')})
    controller.finish({'entries': [], 'limit': 200, 'execution_performed': False})
    assert window.tabs.currentWidget() is window.configuration_panel
    assert all(command != 'backend_configuration_execute' for command, _ in controller.calls)


@pytest.mark.parametrize('profile', ['cortex-m3-mps2', 'riscv32-virt', 'verilog-icarus'])
def test_unified_diagnosis_uses_record_backend_and_preserves_evidence(view, profile):
    import copy
    window, controller = view
    window._job = 'backend_inspect'
    record = {'status': 'cancelled', 'evidence': {'admission': {'profile': {'id': profile},
              'attempt_id': 'saved-attempt'}, 'stderr': 'retained\x1b diagnostic'}}
    before = copy.deepcopy(record)
    window._result(record)
    shown = window.summary_view.toPlainText()
    assert 'Failure category: cancellation' in shown and 'saved-attempt' in shown
    assert '\x1b' not in shown and record == before
    assert window.summary_view.isReadOnly()


def test_diagnostic_artifact_picker_never_dispatches(view, tmp_path, monkeypatch):
    from firmavex.desktop import universal
    window, controller = view
    path = tmp_path / 'trace.vcd'
    path.write_text('$timescale 1 ns $end\n$var wire 1 ! ready $end\n$enddefinitions $end\n#0\n#12\n')
    original = path.read_bytes()
    monkeypatch.setattr(universal.QFileDialog, 'getOpenFileName', lambda *a: (str(path), ''))
    window.artifact_button.click()
    assert 'ready' in window.artifact_view.toPlainText()
    assert 'Last timestamp: 12' in window.artifact_view.toPlainText()
    assert window.artifact_view.isReadOnly() and not controller.calls
    assert path.read_bytes() == original


@pytest.mark.parametrize('command', ['backend_execute', 'backend_inspect'], ids=['fresh', 'saved'])
def test_rv_typed_failure_detail_uses_existing_read_only_summary_without_dispatch(view, command):
    import copy
    window, controller = view
    # This is an invented worker record, not native firmware execution evidence.
    record = {'status': 'infrastructure_failure', 'evidence': {
        'backend': 'riscv32-virt', 'measurement_mode': 'synthetic_test',
        'admission': {'profile': {'id': 'riscv32-virt'}, 'attempt_id': 'synthetic-rv-diagnostic'},
        'failure_diagnostic': {'schema_version': 1, 'backend': 'riscv32-virt',
            'stage': 'debugger_observation', 'category': 'timeout', 'tool': 'gdb', 'return_code': None}}}
    before = copy.deepcopy(record)
    window._job = command
    window._result(record)
    shown = window.summary_view.toPlainText()
    assert 'RV32 execution diagnostic' in shown
    assert 'Recorded phase: Debugger observation' in shown
    assert 'Recorded cause: Timeout' in shown
    assert 'Measurement: synthetic_test' in shown
    assert 'Build outcome: not assessed' in shown
    assert 'Assertion cause: not established' in shown
    assert window.summary_view.isReadOnly() and not controller.calls
    assert record == before


def test_rv_result_inspection_clears_stale_failure_detail_and_preserves_unknowns(view):
    window, controller = view
    def show(status, diagnostic=None):
        evidence = {'backend': 'riscv32-virt', 'measurement_mode': 'synthetic_test',
                    'admission': {'profile': {'id': 'riscv32-virt'}}}
        if diagnostic is not None:
            evidence['failure_diagnostic'] = diagnostic
        window._job = 'backend_inspect'
        window._result({'status': status, 'evidence': evidence})
        return window.summary_view.toPlainText()
    detail = {'schema_version': 1, 'backend': 'riscv32-virt', 'stage': 'qemu_startup',
              'category': 'tool_exit', 'tool': 'qemu', 'return_code': 7}
    first = show('infrastructure_failure', detail)
    assert 'Recorded cause: Tool process exited' in first and 'Recorded exit code: 7' in first
    second = show('passed')
    assert 'Recorded cause: Tool process exited' not in second and 'Recorded exit code: 7' not in second
    assert 'Recorded cause: unavailable' in second
    assert 'Failure category: no failure recorded' in second
    detail['schema_version'] = True
    third = show('infrastructure_failure', detail)
    assert 'Recorded cause: unavailable' in third
    assert 'Recorded cause: Tool process exited' not in third
    assert window.summary_view.isReadOnly() and not controller.calls


def test_rv_result_inspection_does_not_infer_cause_from_legacy_error_prose(view):
    window, controller = view
    window._job = 'backend_inspect'
    record = {'status': 'infrastructure_failure', 'evidence': {
        'backend': 'riscv32-virt', 'measurement_mode': 'synthetic_test',
        'admission': {'profile': {'id': 'riscv32-virt'}},
        'error': 'TimeoutError: assert failed in a legacy diagnostic\x1b'}}
    window._result(record)
    shown = window.summary_view.toPlainText()
    assert 'Recorded cause: unavailable' in shown and 'Recorded cause: Timeout' not in shown
    assert 'Assertion cause: not established' in shown and '\x1b' not in shown
    assert not controller.calls


def test_modal_reuse_after_worker_cleanup_and_main_navigation(qtbot, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from firmavex.desktop.window import MainWindow

    worker = Controller()
    monkeypatch.setattr("firmavex.desktop.universal.DesktopController", lambda parent: worker)
    main = MainWindow(Controller(), data_root=tmp_path)
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    child = main._universal_window
    child.inspect(tmp_path / "saved")
    assert not child.close() and worker.cancelled
    assert QApplication.activeModalWidget() is child
    assert not main.open_backend("riscv32-virt")
    assert len(worker.calls) == 1
    worker.finish(error={"category": "cancelled", "message": "cleanup complete"})
    qtbot.waitUntil(lambda: not child.isVisible())
    for row in (1, 0, 1):
        assert QApplication.activeModalWidget() is None
        assert main.open_backend("verilog-icarus")
        assert main._universal_window is child and child.controller is worker
        assert not child._closing and not child.busy
        assert QApplication.activeModalWidget() is child
        assert child.close()
        assert QApplication.activeModalWidget() is None
        nav = main.navigation
        qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=nav.visualItemRect(nav.item(row)).center())
        assert nav.currentRow() == row
    main.close()


@pytest.mark.parametrize('report_error', [False, True])
def test_rejected_verification_keeps_last_completed_session(view, monkeypatch, report_error):
    window, controller = view
    window._start('backend_verify', {'run_dir': '/old'})
    controller.finish({'status': 'verified', 'provenance': {'archive': '/old'},
                       'items': [{'name': 'old.vcd', 'state': 'hash_match'}],
                       'completed': 1, 'total': 1})
    session = window._verification_session

    def reject(*args):
        if report_error:
            controller.error.emit({'category': 'protocol_error', 'message': 'Dispatch refused'})
        return False

    monkeypatch.setattr(controller, 'start', reject)
    assert not window._start('backend_verify', {'run_dir': '/new'})
    assert window._verification_session is session
    assert '/old' in window.verification_target.text()
    assert window.verification_table.item(0, 0).text() == 'old.vcd'
    assert window.verification_progress.maximum() == window.verification_progress.value() == 1
    assert window.verification_export_button.isEnabled()
    assert 'refused' in window.status_label.text() or 'not started' in window.status_label.text()


def test_verification_rows_remain_reachable_in_small_backend_window(view, qtbot):
    window, controller = view
    select(window, 'verilog-icarus')
    window.resize(760, 580)
    window._start('backend_verify', {'run_dir': '/saved/' + 'long folder name/' * 12})
    controller.finish({'status': 'verified', 'provenance': {'archive': '/saved'},
                       'items': [{'name': 'trace.vcd', 'state': 'hash_match'}],
                       'completed': 1, 'total': 1})
    table = window.verification_table
    qtbot.waitUntil(table.isVisible)
    from PySide6.QtWidgets import QApplication
    QApplication.processEvents()
    assert table.viewport().height() >= table.rowHeight(0)
    assert window.cancel_button.isVisible()


@pytest.mark.parametrize('extension', ['html', 'pdf'])
def test_summary_buttons_save_only_selected_result(view, tmp_path, monkeypatch, extension):
    window, controller = view
    button = window.summary_buttons[extension]
    assert not button.isEnabled()
    root = tmp_path / 'saved'
    root.mkdir()
    window.active_run = root
    window.record = {'schema_version': 1, 'status': 'passed', 'evidence': {
        'admission': {'profile': {'id': 'verilog-icarus'}},
        'measurement_mode': 'synthetic_test'}}
    window._refresh()
    assert button.isEnabled() and extension.upper() in button.accessibleName()
    picker = 'firmavex.desktop.universal.QFileDialog.getExistingDirectory'
    monkeypatch.setattr(picker, lambda *args: '')
    initial = window.export_feedback_label.text()
    button.click()
    assert window.export_feedback_label.text() == initial
    monkeypatch.setattr(picker, lambda *args: str(root))
    button.click()
    assert 'failed' in window.export_feedback_label.text()
    assert not list(root.iterdir())
    monkeypatch.setattr(picker, lambda *args: str(tmp_path))
    button.click()
    saved, = tmp_path.glob('firmavex-summary-*.' + extension)
    assert str(saved) in window.export_feedback_label.text()
    assert saved.read_bytes().startswith(b'%PDF-' if extension == 'pdf' else b'<!doctype html>')
    assert not list(root.iterdir()) and controller.calls == []
    window._start('backend_check', {})
    assert not button.isEnabled()
    window.save_summary(extension)
    assert list(tmp_path.glob('firmavex-summary-*')) == [saved]


def test_summary_aborts_if_selection_changes_during_folder_picker(view, tmp_path, monkeypatch):
    window, controller = view
    window.active_run = tmp_path
    window.record = {'status': 'passed'}
    window._refresh()
    before = window.export_feedback_label.text()

    def change(*args):
        window.record = {'status': 'triggered'}
        return str(tmp_path)

    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', change)
    window.summary_buttons['html'].click()
    assert not controller.calls and window.export_feedback_label.text() == before


@pytest.mark.parametrize('session_only', [True, False])
def test_large_preview_stops_before_encoding_hidden_rows(session_only):
    import json
    from firmavex.desktop.universal import _preview

    prefix = {'artifacts': ['α' * 33000, 'β' * 33000]}
    expected = json.dumps(prefix, indent=2, sort_keys=True, ensure_ascii=False)[:65536]
    # A later non-serializable sentinel makes an eager traversal fail.
    prefix['artifacts'].append(object())
    text = _preview(prefix, session_only=session_only)
    assert text.startswith(expected + '\n[Display truncated; ')
    assert ('no verification report was saved' in text) == session_only
    assert ('remains on disk' in text) != session_only


@pytest.mark.parametrize('length', [65535, 65536, 65537])
def test_preview_exact_limit_and_unicode_match_existing_json(length):
    import json
    from firmavex.desktop.universal import _preview

    value = {'α': ''}
    padding = len(json.dumps(value, indent=2, ensure_ascii=False))
    value['α'] = '🙂' * (length - padding)
    expected = json.dumps(value, indent=2, ensure_ascii=False)
    actual = _preview(value)
    assert len(expected) == length
    assert actual[:65536] == expected[:65536]
    assert ('Display truncated' in actual) == (length > 65536)

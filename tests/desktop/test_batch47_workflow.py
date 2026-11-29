"""Synthetic desktop state transitions, not firmware or native qualification."""

import json
from pathlib import Path

import pytest

from tests.desktop.test_window import adopt, view
from tests.desktop.test_universal import view as backend_view


def observation(triggered):
    return {'state': 'completed', 'success': True, 'operation': 'observation',
            'observation_input': [2, 1] if triggered else [2, 0],
            'outcome': ('configured_failure_observed' if triggered
                        else 'configured_failure_not_observed'),
            'measurement_mode': 'synthetic_test', 'execution_evidence': 'complete',
            'triggering_input': [2, 1] if triggered else None,
            'accounting': {'execution_budget': 1, 'attempted_executions': 1,
                           'successful_executions': 1, 'infrastructure_failures': 0}}


def arm_selection(window, tmp_path):
    selected = tmp_path / 'selected valid run'
    selected.mkdir()
    sentinel = selected / 'keep.txt'
    sentinel.write_bytes(b'saved original is never rewritten by navigation')
    window.active_run = selected
    window.inspection = {'result': observation(True), 'scope': 'synthetic inspection'}
    window._show_result(observation(True), inspection=window.inspection)
    window._last_export = tmp_path / 'prior export'
    window.export_status.setText('Export complete: ' + str(window._last_export))
    window._refresh_enabled()
    return (selected, window.result_record, window.inspection,
            window.report_view.toPlainText(), window.result_text.toPlainText(),
            window._last_export, window.export_status.text(), sentinel)


def assert_arm_selection(window, previous):
    selected, record, inspection, report, raw, exported, export_text, sentinel = previous
    assert window.active_run == selected and window.result_record == record
    assert window.inspection == inspection
    assert window.report_view.toPlainText() == report
    assert window.result_text.toPlainText() == raw
    assert window._last_export == exported and window.export_status.text() == export_text
    assert sentinel.read_bytes() == b'saved original is never rewritten by navigation'


def test_observation_is_explicit_and_requires_open_project(view, tmp_path):
    window, controller = view
    assert not window.observe_button.isEnabled()
    window.observation_values_edit.setText('2, 1')
    assert not window.observe_input() and not controller.calls
    adopt(window, tmp_path)
    assert window.observe_button.isEnabled()
    assert window.observation_values_edit.text() == ''
    assert window.observation_values_edit.maxLength() == 8192
    assert controller.calls == []


@pytest.mark.parametrize('values', ['', '2', '2,1,0', '2,,1', '2;1', 'true,1',
                                    '4,0', '-1,0', '2.0,1', '0x100000000,1'],
                         ids=['empty', 'short', 'long', 'gap', 'separator', 'bool',
                              'range', 'negative', 'float', 'overflow'])
def test_invalid_observation_never_saves_or_dispatches(view, tmp_path, values):
    window, controller = view
    project = adopt(window, tmp_path)
    window.observation_values_edit.setText(values)
    assert not window.observe_input()
    assert not controller.calls and project.saved == [] and not window.busy
    assert 'exactly 2 comma-separated integer values from 0 to 3' in window.status_label.text()


@pytest.mark.parametrize('triggered', [True, False], ids=['triggering', 'non-triggering'])
def test_single_observation_keeps_saved_search_settings_and_renders_requested_vector(
        view, tmp_path, qtbot, triggered):
    window, controller = view
    project = adopt(window, tmp_path)
    before = window.configuration()
    vector = '0x2, 0x1' if triggered else '2, 0'
    window.observation_values_edit.setText(vector)
    assert window.observe_input()
    qtbot.waitUntil(lambda: controller.busy)
    command, payload = controller.calls[-1]
    assert command == 'observe'
    assert payload == {'config': str(project.root / 'commands' / 'immutable-synthetic.json'),
                       'output_dir': str(project.root / 'runs' / 'observation-synthetic'),
                       'values': [2, 1] if triggered else [2, 0]}
    assert project.saved == [before]
    assert window.configuration() == before and before.execution_budget == 16
    assert window.progress_bar.maximum() == 1
    assert not window.observe_button.isEnabled() and not window.observation_values_edit.isEnabled()
    assert window.cancel_button.isEnabled()
    window.observe_input()
    assert len(controller.calls) == 1
    controller.finish(observation(triggered))
    assert window.result_record == observation(triggered)
    assert window.navigation.currentRow() == 3 and window.export_button.isEnabled()
    assert ('[2, 1]' if triggered else '[2, 0]') in window.trigger_label.text()
    assert 'Requested input (one attempt)' in window.trigger_label.text()
    assert 'other input vectors were not searched' in window.report_view.toPlainText()
    assert 'synthetic_test' in window.evidence_label.text()
    assert not window.reproduce_button.isEnabled()
    assert window.observe_button.isEnabled() and not window.cancel_button.isEnabled()


@pytest.mark.parametrize('category', ['missing_dependency', 'unsupported_platform', 'cancelled'])
def test_observation_error_keeps_failure_explicit_and_allows_retry(
        view, tmp_path, qtbot, category):
    window, controller = view
    adopt(window, tmp_path)
    window.observation_values_edit.setText('2, 0')
    window.observe_input()
    qtbot.waitUntil(lambda: controller.busy)
    if category == 'cancelled':
        window.cancel_button.click()
        assert controller.cancelled and not window.cancel_button.isEnabled()
    controller.finish(error={'category': category, 'message': 'Synthetic observation stopped',
                             'details': {}})
    assert category in window.status_label.text()
    assert window.result_record is None and not window.export_button.isEnabled()
    assert 'Operation failed' in window.outcome_label.text()
    assert window.observe_button.isEnabled()
    assert window.observation_values_edit.text() == '2, 0'
    window.observe_input()
    qtbot.waitUntil(lambda: controller.busy)
    assert len(controller.calls) == 2
    controller.finish(observation(False))
    assert window.result_record['outcome'] == 'configured_failure_not_observed'


def test_failed_new_observation_cannot_display_prior_trigger_or_execution_evidence(
        view, tmp_path, qtbot):
    window, controller = view
    adopt(window, tmp_path)
    window._show_result(observation(True))
    window.observation_values_edit.setText('2, 0')
    window.observe_input()
    qtbot.waitUntil(lambda: controller.busy)
    assert '[2, 1]' not in window.trigger_label.text()
    assert '[2, 0]' in window.trigger_label.text()
    assert 'pending' in window.evidence_label.text()
    assert 'synthetic_test' not in window.evidence_label.text()
    controller.finish(error={'category': 'missing_dependency', 'message': 'Synthetic GDB absent',
                             'details': {}})
    assert window.trigger_label.text() == 'Triggering input: unavailable'
    assert 'unavailable' in window.evidence_label.text()
    assert window.result_record is None and not window.export_button.isEnabled()


def test_cancelled_observation_displays_retained_accounting_and_vector(view, tmp_path, qtbot, monkeypatch):
    window, controller = view
    adopt(window, tmp_path)
    window.observation_values_edit.setText('2, 1')
    window.observe_input()
    qtbot.waitUntil(lambda: controller.busy)
    partial = dict(observation(True), success=False, state='cancelled', outcome='cancelled',
                   triggering_input=None, execution_evidence='incomplete',
                   accounting={'execution_budget': 1, 'attempted_executions': 1,
                               'successful_executions': 0, 'infrastructure_failures': 1,
                               'aborted': True})
    controller.finish(error={'category': 'cancelled', 'message': 'Synthetic cancelled attempt',
                             'details': {'partial_result': {'result': partial}}})
    assert window.result_record == partial
    assert '[2, 1]' in window.trigger_label.text()
    assert not window.reproduce_button.isEnabled()
    assert window.restart_button.isEnabled() and window.export_button.isEnabled()
    assert json.loads(window.result_text.toPlainText())['result']['accounting']['aborted'] is True
    from PySide6.QtWidgets import QMessageBox
    prompts = []
    def declined(parent, title, message, buttons, default):
        prompts.append((message, default))
        return QMessageBox.No
    monkeypatch.setattr(QMessageBox, 'question', declined)
    calls_before = list(controller.calls)
    window.restart_current_run()
    assert 'Single-input observations repeat their requested vector' in prompts[0][0]
    assert prompts[0][1] == QMessageBox.No
    assert controller.calls == calls_before


@pytest.mark.parametrize('category', ['invalid_output', 'cancelled', 'worker_interrupted'])
def test_failed_arm_inspection_retains_valid_run_and_export_association(
        view, tmp_path, monkeypatch, category):
    window, controller = view
    before = arm_selection(window, tmp_path)
    assert window.open_run(tmp_path / 'rejected folder')
    assert_arm_selection(window, before)
    assert not window.export_button.isEnabled()
    controller.finish(error={'category': category, 'message': 'Synthetic inspection failure',
                             'details': {'partial_result': {'result': observation(False)}}})
    assert_arm_selection(window, before)
    assert category in window.status_label.text()
    assert window.export_button.isEnabled() and window.open_export_button.isEnabled()
    monkeypatch.setattr('firmavex.desktop.window.QFileDialog.getExistingDirectory',
                        lambda *args: str(tmp_path))
    window.export_result()
    assert controller.calls[-1][0] == 'export'
    assert controller.calls[-1][1]['run_dir'] == str(before[0])


def test_arm_inspection_refusal_keeps_valid_selection(view, tmp_path, monkeypatch):
    window, controller = view
    before = arm_selection(window, tmp_path)
    monkeypatch.setattr(controller, 'start', lambda *args: False)
    assert not window.open_run(tmp_path / 'not started')
    assert_arm_selection(window, before)
    assert window.export_button.isEnabled()


def test_successful_arm_inspection_switches_all_result_context_after_validation(view, tmp_path):
    window, controller = view
    before = arm_selection(window, tmp_path)
    new_run = tmp_path / 'new valid folder'
    window.open_run(new_run)
    assert_arm_selection(window, before)
    new_inspection = {'result': observation(False), 'scope': 'synthetic second inspection'}
    controller.finish(new_inspection)
    assert window.active_run == new_run and window.inspection == new_inspection
    assert window.result_record == observation(False)
    assert window.run_path_label.text() == str(new_run)
    assert 'configured failure not observed' in window.outcome_label.text()
    assert window._last_export is None and not window.open_export_button.isEnabled()
    assert 'this saved run selection' in window.export_status.text()
    assert window.export_button.isEnabled()
    assert before[-1].read_bytes() == b'saved original is never rewritten by navigation'


def test_reinspection_of_same_arm_run_keeps_completed_export_context(view, tmp_path):
    window, controller = view
    before = arm_selection(window, tmp_path)
    window.inspect_current_run()
    controller.finish(before[2])
    assert_arm_selection(window, before)
    assert window.open_export_button.isEnabled()


def test_changed_validated_result_at_same_folder_invalidates_export_context(view, tmp_path):
    window, controller = view
    before = arm_selection(window, tmp_path)
    window.inspect_current_run()
    controller.finish({'result': observation(False)})
    assert window.active_run == before[0] and window.result_record == observation(False)
    assert window._last_export is None and not window.open_export_button.isEnabled()


def backend_selection(window, controller, tmp_path):
    root = tmp_path / 'previous backend run'
    root.mkdir()
    sentinel = root / 'keep.log'
    sentinel.write_bytes(b'original backend evidence')
    record = {'status': 'triggered', 'evidence': {'backend': 'verilog-icarus',
              'measurement_mode': 'synthetic_test'}}
    window.inspect(root)
    controller.finish(record)
    window.export_feedback_label.setText('Exported report to previous confirmed folder.')
    return root, record, window.summary_view.toPlainText(), window.result_view.toPlainText(), sentinel


@pytest.mark.parametrize('category', ['invalid_output', 'cancelled', 'worker_interrupted'])
def test_failed_backend_inspection_preserves_valid_result_and_export_target(
        backend_view, tmp_path, monkeypatch, category):
    window, controller = backend_view
    previous = backend_selection(window, controller, tmp_path)
    root, record, summary, raw, sentinel = previous
    window.inspect(tmp_path / 'invalid selection')
    assert window.active_run == root and window.record == record
    assert window.summary_view.toPlainText() == summary and window.result_view.toPlainText() == raw
    controller.finish(error={'category': category, 'message': 'Synthetic failed inspection'})
    assert window.active_run == root and window.record == record
    assert window.summary_view.toPlainText() == summary and window.result_view.toPlainText() == raw
    assert window.export_feedback_label.text() == 'Exported report to previous confirmed folder.'
    assert sentinel.read_bytes() == b'original backend evidence'
    assert window.export_button.isEnabled()
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory',
                        lambda *args: str(tmp_path))
    window.export()
    assert controller.calls[-1][0] == 'backend_export'
    assert controller.calls[-1][1]['run_dir'] == str(root)


def test_successful_backend_inspection_changes_selection_only_after_reply(backend_view, tmp_path):
    window, controller = backend_view
    root, record, summary, raw, sentinel = backend_selection(window, controller, tmp_path)
    new_run = tmp_path / 'new HDL run'
    new_record = {'status': 'invalid_output', 'evidence': {'backend': 'verilog-icarus',
                  'measurement_mode': 'synthetic_test'}}
    window.inspect(new_run)
    assert window.active_run == root and window.record == record
    controller.finish(new_record)
    assert window.active_run == new_run and window.record == new_record
    assert json.loads(window.result_view.toPlainText()) == new_record
    assert 'invalid_output' in window.status_label.text()
    assert 'this saved run selection' in window.export_feedback_label.text()
    assert sentinel.read_bytes() == b'original backend evidence'


def test_backend_inspection_refusal_preserves_view(backend_view, tmp_path, monkeypatch):
    window, controller = backend_view
    root, record, summary, raw, sentinel = backend_selection(window, controller, tmp_path)
    monkeypatch.setattr(controller, 'start', lambda *args: False)
    window.inspect(tmp_path / 'rejected request')
    assert window.active_run == root and window.record == record
    assert window.summary_view.toPlainText() == summary and window.result_view.toPlainText() == raw
    assert 'previous result remains selected' in window.job_state_label.text()
    assert sentinel.read_bytes() == b'original backend evidence'

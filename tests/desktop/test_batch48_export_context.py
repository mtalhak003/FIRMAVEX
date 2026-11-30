"""Synthetic GUI regression coverage; never real execution or export evidence."""

from pathlib import Path

import pytest

from tests.desktop.test_universal import view


EXECUTION_COMMANDS = ('backend_execute', 'backend_configuration_execute', 'backend_reproduce')


def selected_export(window, controller, tmp_path):
    root = tmp_path / 'previous saved run'
    root.mkdir()
    record = {'status': 'passed', 'evidence': {'backend': 'riscv32-virt',
              'measurement_mode': 'synthetic_test'}}
    window.inspect(root)
    controller.finish(record)
    destination = tmp_path / 'previous confirmed report'
    window._start('backend_export', {'run_dir': str(root), 'output_dir': str(destination)},
                  output=destination)
    controller.finish({'status': 'exported', 'destination': str(destination),
                       'files': {'REPORT.md': 'a' * 64, 'result.json': 'b' * 64}})
    assert str(destination) in window.export_feedback_label.text()
    return root, record, window.export_feedback_label.text()


def request_payload(command, previous, output):
    if command == 'backend_reproduce':
        return {'run_dir': str(previous), 'output_dir': str(output), 'trust': 'trusted_project'}
    if command == 'backend_configuration_execute':
        return {'configuration': 'synthetic configuration', 'output_dir': str(output),
                'trust': 'trusted_project'}
    return {'request': {'synthetic': True}, 'output_dir': str(output), 'trust': 'trusted_project'}


@pytest.mark.parametrize('command', EXECUTION_COMMANDS)
@pytest.mark.parametrize('status', ['passed', 'triggered', 'invalid_output', 'infrastructure_failure'])
def test_new_run_invalidates_previous_export_during_execution_and_after_result(
        view, tmp_path, command, status):
    window, controller = view
    previous, _, old_feedback = selected_export(window, controller, tmp_path)
    output = tmp_path / 'new run'
    assert window._start(command, request_payload(command, previous, output), output=output)
    assert window.active_run == output and window.record is None
    assert window.export_feedback_label.text() != old_feedback
    assert 'No report export completed for this new run' in window.export_feedback_label.text()
    assert not window.export_button.isEnabled()
    record = {'status': status, 'evidence': {'measurement_mode': 'synthetic_test'}}
    controller.finish({'result': record, 'outcome_matches': True}
                      if command == 'backend_reproduce' else record)
    assert window.active_run == output and window.record == record
    assert window.export_button.isEnabled()
    assert 'previous confirmed report' not in window.export_feedback_label.text()
    assert 'No report export completed' in window.export_feedback_label.text()


@pytest.mark.parametrize('command', EXECUTION_COMMANDS)
@pytest.mark.parametrize('category', ['cancelled', 'worker_interrupted', 'invalid_input'])
def test_new_run_error_or_cancellation_never_restores_previous_export(
        view, tmp_path, command, category):
    window, controller = view
    previous, _, old_feedback = selected_export(window, controller, tmp_path)
    output = tmp_path / 'failed new run'
    assert window._start(command, request_payload(command, previous, output), output=output)
    if category == 'cancelled':
        window.cancel()
        assert controller.cancelled
    controller.finish(error={'category': category, 'message': 'Synthetic controlled failure'})
    assert window.active_run == output and window.record is None
    assert not window.export_button.isEnabled()
    assert window.export_feedback_label.text() != old_feedback
    assert 'previous confirmed report' not in window.export_feedback_label.text()


@pytest.mark.parametrize('command', EXECUTION_COMMANDS)
def test_refused_new_run_restores_previous_result_and_export_feedback(
        view, tmp_path, monkeypatch, command):
    window, controller = view
    previous, record, old_feedback = selected_export(window, controller, tmp_path)
    summary, evidence = window.summary_view.toPlainText(), window.result_view.toPlainText()
    monkeypatch.setattr(controller, 'start', lambda *args: False)
    output = tmp_path / 'not started'
    assert not window._start(command, request_payload(command, previous, output), output=output)
    assert window.active_run == previous and window.record == record
    assert window.summary_view.toPlainText() == summary
    assert window.result_view.toPlainText() == evidence
    assert window.export_feedback_label.text() == old_feedback
    assert window.export_button.isEnabled()
    assert not output.exists()


def test_public_reproduction_uses_saved_run_and_clears_previous_export(view, tmp_path):
    window, controller = view
    previous, _, old_feedback = selected_export(window, controller, tmp_path)
    window.trust_box.setChecked(True)
    window.reproduce()
    command, payload = controller.calls[-1]
    assert command == 'backend_reproduce'
    assert payload['run_dir'] == str(previous)
    assert payload['trust'] == 'trusted_project'
    assert Path(payload['output_dir']) == window.active_run != previous
    assert window.record is None and window.export_feedback_label.text() != old_feedback


@pytest.mark.parametrize('command', ['backend_check', 'backend_preflight', 'backend_history'])
def test_administrative_operation_preserves_selected_run_export(view, tmp_path, command):
    window, controller = view
    previous, record, feedback = selected_export(window, controller, tmp_path)
    assert window._start(command, {})
    assert window.active_run == previous and window.record == record
    assert window.export_feedback_label.text() == feedback
    controller.finish(error={'category': 'invalid_input', 'message': 'Synthetic administrative failure'})
    assert window.active_run == previous and window.record == record
    assert window.export_feedback_label.text() == feedback

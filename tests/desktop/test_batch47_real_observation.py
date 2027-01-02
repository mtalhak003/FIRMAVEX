"""Bounded real ARM GUI observation/replay; no research campaign or qualification."""

import hashlib
import json
import os

import pytest

from tests.desktop.process_identity import assert_process_not_running


def test_real_desktop_exact_input_inspection_reproduction_export_and_cancel(qtbot, tmp_path, monkeypatch):
    from firmavex.product.tools import discover
    try:
        discover()
    except Exception as error:
        if os.environ.get('FIRMAVEX_REQUIRE_RUNTIME') == '1':
            pytest.fail('Required real ARM runtime unavailable: ' + str(error))
        pytest.skip('Actual ARM runtime tools unavailable; no simulated firmware substitute')
    from firmavex.desktop.window import MainWindow
    from firmavex.product.config import load_config
    from firmavex.product.services import inspect_run
    from firmavex.product.store import RunStore

    window = MainWindow(data_root=tmp_path / 'desktop with spaces')
    qtbot.addWidget(window)
    window.show()
    try:
        window.prepare_builtin_example()
        qtbot.waitUntil(lambda: window.project is not None and not window.busy, timeout=30000)
        window.signature_check.setChecked(False)
        image = window.project.firmware_path.read_bytes()
        saved = []
        for vector, triggered in [('2, 1', True), ('2, 0', False)]:
            previous = window.result_record
            window.observation_values_edit.setText(vector)
            assert window.observe_input()
            qtbot.waitUntil(lambda: window.result_record is not previous and not window.busy,
                            timeout=45000)
            record, root = window.result_record, window.active_run
            assert record['success'] and record['measurement_mode'] == 'real_firmware'
            assert record['operation'] == 'observation'
            assert record['observation_input'] == ([2, 1] if triggered else [2, 0])
            assert record['outcome'] == ('configured_failure_observed' if triggered
                                         else 'configured_failure_not_observed')
            assert record['accounting']['execution_budget'] == 1
            assert record['accounting']['attempted_executions'] == 1
            assert record['accounting']['successful_executions'] == 1
            assert record['accounting']['infrastructure_failures'] == 0
            assert window.progress_bar.maximum() == 1 and window.progress_bar.value() == 1
            assert window.attempts_table.rowCount() == 1
            assert str(record['observation_input']) in window.trigger_label.text()
            assert window.reproduce_button.isEnabled() is triggered
            assert window.configuration().execution_budget == 16
            assert load_config(window.project.config_path).execution_budget == 16
            inspection = inspect_run(root)
            assert inspection['accounting_verification']['status'] == 'receipt_accounting_consistent'
            with RunStore(root) as store:
                snapshot = store.snapshot()
            assert len(snapshot['attempts']) == 1
            execution = snapshot['attempts'][0]['record']['evidence']
            assert execution['observation']['inputs_read_back'] == dict(zip(
                window.configuration().input_symbols, record['observation_input']))
            assert execution['observed_value'] == (1 if triggered else 0)
            assert execution['cleanup_verified']
            for child in execution['cleanup']['processes']:
                assert child['reaped']
                assert_process_not_running(child)
            saved.append((root, record))

        # Negative evidence can be exported, but cannot invent a triggering replay.
        assert not window.reproduce_button.isEnabled()
        negative_root = window.active_run
        before = {path.relative_to(negative_root): path.read_bytes()
                  for path in negative_root.rglob('*') if path.is_file()}
        monkeypatch.setattr('firmavex.desktop.window.QFileDialog.getExistingDirectory',
                            lambda *args: str(tmp_path))
        window.export_result()
        qtbot.waitUntil(lambda: not window.busy, timeout=15000)
        destination = window._last_export
        assert destination is not None and window.open_export_button.isEnabled()
        evidence = json.loads((destination / 'evidence.json').read_text())
        assert evidence['result'] == saved[1][1]
        for line in (destination / 'SHA256SUMS').read_text().splitlines():
            digest, name = line.split('  ', 1)
            assert hashlib.sha256((destination / name).read_bytes()).hexdigest() == digest
        assert {path.relative_to(negative_root): path.read_bytes()
                for path in negative_root.rglob('*') if path.is_file()} == before

        assert window.summary_buttons['html'].isEnabled()
        window.summary_buttons['html'].click()
        summary, = tmp_path.glob('firmavex-summary-*.html')
        text = summary.read_text(encoding='utf-8')
        assert 'configured_failure_not_observed' in text and 'Single observation' in text
        assert str(negative_root) not in text and window._last_export == destination

        # Opening a saved positive result is read-only and enables bounded replay.
        window.open_run(saved[0][0])
        qtbot.waitUntil(lambda: not window.busy, timeout=15000)
        assert window.result_record == saved[0][1] and window.reproduce_button.isEnabled()
        assert window._last_export is None
        assert window.summary_buttons['pdf'].isEnabled()
        window.summary_buttons['pdf'].click()
        pdf, = tmp_path.glob('firmavex-summary-*.pdf')
        assert pdf.read_bytes().startswith(b'%PDF-')
        window.replay_spin.setValue(1)
        window.reproduce()
        qtbot.waitUntil(lambda: not window.busy, timeout=45000)
        assert window.result_record['outcome'] == 'reproduced_in_emulator'
        assert window.result_record['reproduction']['matching_observations'] == 1
        assert window.result_record['accounting']['attempted_executions'] == 1

        assert window.summary_buttons['html'].isEnabled()
        window.summary_buttons['html'].click()
        replay, = set(tmp_path.glob('firmavex-summary-*.html')) - {summary}
        assert 'reproduced_in_emulator' in replay.read_text(encoding='utf-8')

        # A deliberately unreachable declared completion allows cancellation
        # after admission, preserving the one charged infrastructure failure.
        window.complete_edit.setText('Default_Handler')
        window.timeout_spin.setValue(5)
        window.observation_values_edit.setText('2, 1')
        window.observe_input()
        def admitted():
            if not window.controller.busy or window._job_output is None:
                return False
            try:
                with RunStore(window._job_output) as store:
                    return any(event['kind'] == 'trial_requested' for event in store.snapshot()['events'])
            except Exception:
                return False
        qtbot.waitUntil(admitted, timeout=15000)
        window.cancel_job()
        qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        cancelled = window.result_record
        assert cancelled is not None, window.validation_text.toPlainText()
        assert cancelled['state'] == 'cancelled' and not cancelled['success']
        assert cancelled['operation'] == 'observation' and cancelled['observation_input'] == [2, 1]
        assert cancelled['accounting']['execution_budget'] == 1
        assert cancelled['accounting']['attempted_executions'] == 1
        assert cancelled['accounting']['infrastructure_failures'] == 1
        assert cancelled['accounting']['aborted']
        assert not window.reproduce_button.isEnabled()
        assert window.project.firmware_path.read_bytes() == image
    finally:
        if window.busy:
            window.controller.cancel()
            qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        window.close()

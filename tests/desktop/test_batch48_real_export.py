"""Real trusted RV32/HDL workflows; retained results are not qualification."""
import hashlib
import json
from pathlib import Path

import pytest

from tests.desktop.test_real_universal import _require
from tests.desktop.process_identity import assert_process_not_running


def checked_result(window, expected, mode):
    record = window.record
    assert record['status'] == expected, window.operation_view.toPlainText()
    evidence = record['evidence']
    assert evidence['measurement_mode'] == mode
    assert evidence['cleanup_verified'] is True
    assert evidence['cleanup'] and all(child['reaped'] for child in evidence['cleanup'])
    for child in evidence['cleanup']:
        assert_process_not_running(child)
    return record


def checked_export(destination, record):
    assert json.loads((destination / 'result.json').read_text()) == record
    hashes = json.loads((destination / 'checksums.json').read_text())
    for name, expected in hashes.items():
        assert hashlib.sha256((destination / name).read_bytes()).hexdigest() == expected


@pytest.mark.parametrize('profile,positive,negative,mode', [
    ('riscv32-virt', 'triggered', 'passed', 'real_firmware'),
    ('verilog-icarus', 'passed', 'invalid_output', 'real_simulation'),
], ids=['rv32', 'icarus'])
def test_real_desktop_new_run_never_inherits_previous_export(
        qtbot, tmp_path, monkeypatch, profile, positive, negative, mode):
    from firmavex.desktop.universal import UniversalWindow
    from firmavex.backends.engine import inspect_run

    _require(profile)
    window = UniversalWindow(data_root=tmp_path / 'trusted workspace with spaces')
    qtbot.addWidget(window)
    window.show()
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory',
                        lambda *args: str(tmp_path))
    try:
        window.profile_combo.setCurrentIndex(window.profile_combo.findData(profile))
        window.check_runtime()
        qtbot.waitUntil(lambda: not window.busy, timeout=30000)
        assert window._ready
        window.prepare_example()
        qtbot.waitUntil(lambda: not window.busy, timeout=30000)
        source = Path(window.source_edit.text())
        original = source.read_bytes()
        window.trust_box.setChecked(True)
        window.execute()
        qtbot.waitUntil(lambda: not window.busy, timeout=30000)
        first = checked_result(window, positive, mode)
        first_run = window.active_run
        window.export()
        qtbot.waitUntil(lambda: not window.busy, timeout=15000)
        first_export, = tmp_path.glob('firmavex-backend-export-*')
        checked_export(first_export, first)
        assert str(first_export) in window.export_feedback_label.text()

        # The real supervised reproduction must not retain the first report's
        # success/path while the selected run already denotes another result.
        window.trust_box.setChecked(True)
        window.reproduce()
        assert window.active_run != first_run
        assert str(first_export) not in window.export_feedback_label.text()
        qtbot.waitUntil(lambda: not window.busy, timeout=30000)
        checked_result(window, positive, mode)
        assert str(first_export) not in window.export_feedback_label.text()
        assert inspect_run(first_run) == first

        if profile == 'riscv32-virt':
            window.values_edit.setText('2, 0')
        else:
            invalid = tmp_path / 'trusted missing verdict.v'
            invalid.write_text(
                'module testbench; reg value=0; initial begin\n'
                '$dumpfile("waveform.vcd"); $dumpvars(0,testbench);\n'
                '#1 value=1; #1; $finish; end endmodule\n', encoding='ascii')
            window.source_edit.setText(str(invalid))
        window.trust_box.setChecked(True)
        window.execute()
        qtbot.waitUntil(lambda: not window.busy, timeout=30000)
        final = checked_result(window, negative, mode)
        assert str(first_export) not in window.export_feedback_label.text()
        final_run = window.active_run
        if profile == 'riscv32-virt':
            assert final['evidence']['observation']['inputs_read_back'] == {'input_a': 2, 'input_b': 0}
        else:
            assert final['evidence']['artifacts'][0]['name'] == 'waveform.vcd'
            assert not window.reproduce_button.isEnabled()
        window.inspect(final_run)
        qtbot.waitUntil(lambda: not window.busy, timeout=15000)
        assert window.record == final and not window.trust_box.isChecked()
        window.export()
        qtbot.waitUntil(lambda: not window.busy, timeout=15000)
        second_export, = (p for p in tmp_path.glob('firmavex-backend-export-*') if p != first_export)
        checked_export(second_export, final)
        assert str(second_export) in window.export_feedback_label.text()
        assert source.read_bytes() == original and inspect_run(first_run) == first

        if profile == 'verilog-icarus':
            # Only this test's fresh result is altered. The saved digest remains
            # authoritative and the exporter must refuse the changed bytes.
            (final_run / 'waveform.vcd').write_bytes(b'changed test-owned artifact')
            window.export()
            qtbot.waitUntil(lambda: not window.busy, timeout=15000)
            assert 'failed' in window.export_feedback_label.text().lower()
            assert str(second_export) not in window.export_feedback_label.text()
            assert len(list(tmp_path.glob('firmavex-backend-export-*'))) == 2
            assert window.record == final and window.active_run == final_run
    finally:
        if window.busy:
            window.cancel()
            qtbot.waitUntil(lambda: not window.busy, timeout=20000)
        window.close()

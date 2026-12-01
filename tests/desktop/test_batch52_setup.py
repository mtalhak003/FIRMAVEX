"""Synthetic first-user routes; review is never execution or qualification."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from PySide6.QtCore import Qt

from tests.desktop.test_setup_wizard import setup


def select(wizard, profile):
    index = wizard.backend_combo.findData(profile)
    assert index >= 0
    wizard.backend_combo.setCurrentIndex(index)


def record_backend_open(monkeypatch, window):
    calls = []
    monkeypatch.setattr(window, 'open_backend', lambda profile: calls.append(profile), raising=False)
    return calls


def marker(window):
    return json.loads((window.data_root / 'first-launch.json').read_text())


def test_arm_default_still_requires_its_runtime_without_auto_dispatch(setup):
    window, wizard, controller = setup
    assert wizard.selected_profile == 'cortex-m3-mps2'
    assert wizard.backend_combo.accessibleName()
    assert wizard.example.isChecked() and wizard.example.isEnabled()
    assert not wizard.ready and not wizard.runtime.isComplete()
    wizard.accept()
    assert controller.calls == [] and not (window.data_root / 'first-launch.json').exists()
    wizard.check()
    controller.finish(error={'category': 'missing_dependency', 'message': 'Synthetic ARM GDB is absent'})
    wizard.accept()
    assert not wizard.ready and wizard.isVisible()
    assert [command for command, payload in controller.calls] == ['doctor']
    assert not (window.data_root / 'first-launch.json').exists()


@pytest.mark.parametrize('profile,tool', [
    ('riscv32-virt', 'qemu-system-riscv32'), ('verilog-icarus', 'iverilog'),
], ids=['rv32', 'verilog'])
def test_non_arm_review_can_finish_after_missing_arm_without_approving_tools(
        setup, monkeypatch, profile, tool):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    wizard.check()
    controller.finish(error={'category': 'missing_dependency', 'message': 'Synthetic ARM tools missing'})
    select(wizard, profile)
    assert wizard.runtime.isComplete() and not wizard.ready
    assert not wizard.example.isEnabled() and not wizard.example.isChecked()
    assert tool in wizard.runtime.guidance.text()
    assert 'review only' in wizard.runtime.status.text().lower()
    assert 'not assessed' in wizard.final_label.text()
    before = list(controller.calls)
    wizard.accept()
    assert opened == [profile] and controller.calls == before
    assert not wizard.ready and not wizard.isVisible()
    assert marker(window) == {
        'schema_version': 1, 'setup_reviewed': True, 'firmware_executed': False,
        'selected_profile': profile, 'scope': 'onboarding_review_only',
        'runtime_check': 'not_assessed', 'runtime_qualification': 'not_assessed',
    }


@pytest.mark.parametrize('profile', ['riscv32-virt', 'verilog-icarus'], ids=['rv32', 'verilog'])
def test_non_arm_review_cannot_dispatch_arm_setup_methods(setup, monkeypatch, profile):
    window, wizard, controller = setup
    monkeypatch.setattr('firmavex.desktop.setup_wizard.host', lambda: {'os': 'windows', 'arch': 'x86_64'})
    select(wizard, profile)
    wizard.runtime.consent.setChecked(True)
    wizard.runtime.generations.addItem('Synthetic verified generation', 'a' * 32)
    wizard.refresh()
    for control in (wizard.runtime.check, wizard.runtime.install, wizard.runtime.offline,
                    wizard.runtime.history, wizard.runtime.restore, wizard.runtime.consent):
        assert not control.isEnabled()
    wizard.check()
    wizard.install()
    wizard.history()
    wizard.restore()
    assert controller.calls == [] and not wizard.ready


def test_profile_changes_clear_arm_readiness_pending_check_and_install_consent(setup, monkeypatch):
    window, wizard, controller = setup
    monkeypatch.setattr('firmavex.desktop.setup_wizard.host', lambda: {'os': 'windows', 'arch': 'x86_64'})
    wizard.ready = True
    wizard.pending_check = True
    wizard.runtime.consent.setChecked(True)
    wizard.runtime.generations.addItem('Synthetic historical generation', 'a' * 32)
    select(wizard, 'verilog-icarus')
    assert not wizard.ready and not wizard.pending_check
    assert not wizard.runtime.consent.isChecked()
    assert wizard.runtime.generations.count() == 0
    select(wizard, 'cortex-m3-mps2')
    assert not wizard.ready and not wizard.runtime.isComplete()
    assert wizard.example.isChecked() and controller.calls == []
    assert not wizard.runtime.install.isEnabled()


def test_late_arm_receipt_does_not_assess_the_selected_non_arm_runtime(setup, monkeypatch):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    wizard.check()
    # Controls are disabled while busy; simulate an already queued selection.
    assert not wizard.backend_combo.isEnabled()
    select(wizard, 'verilog-icarus')
    controller.finish({'success': True, 'native_execution': 'experimental'})
    assert not wizard.ready and 'Verilog review only' in wizard.runtime.status.text()
    wizard.accept()
    assert marker(window)['runtime_check'] == 'not_assessed'
    assert opened == ['verilog-icarus']
    assert [command for command, payload in controller.calls] == ['doctor']


@pytest.mark.parametrize('state', ['worker', 'local-operation', 'closing', 'backend-worker'])
def test_busy_or_closing_owner_blocks_review_acceptance(setup, monkeypatch, state):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    select(wizard, 'verilog-icarus')
    with monkeypatch.context() as patch:
        if state == 'worker':
            controller.start('synthetic_pending_operation', {})
        elif state == 'local-operation':
            patch.setattr(window, '_local_task', object())
        elif state == 'closing':
            patch.setattr(window, '_closing', True)
        else:
            patch.setattr(window, '_universal_window', SimpleNamespace(busy=True))
        wizard.refresh()
        assert not wizard.runtime.isComplete() and not wizard.backend_combo.isEnabled()
        wizard.accept()
        assert opened == [] and not (window.data_root / 'first-launch.json').exists()
    if controller.busy:
        controller.finish(error={'category': 'cancelled', 'message': 'Synthetic test cleanup'})
    wizard.refresh()
    assert wizard.runtime.isComplete() and not wizard.ready


@pytest.mark.parametrize('profile', ['riscv32-virt', 'verilog-icarus'], ids=['rv32', 'verilog'])
def test_review_marker_write_failure_keeps_wizard_open_and_can_recover(setup, monkeypatch, profile):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    select(wizard, profile)
    from firmavex.product.runtime_pack import _atomic_json
    def denied(*args):
        raise PermissionError('Synthetic unwritable <folder>; preferences retained')
    monkeypatch.setattr('firmavex.product.runtime_pack._atomic_json', denied)
    wizard.accept()
    assert wizard.isVisible() and not wizard._completed
    assert 'Cannot save setup preferences' in wizard.runtime.status.text()
    assert wizard.runtime.status.textFormat() == Qt.PlainText
    assert '<folder>' in wizard.runtime.status.text()
    assert opened == [] and controller.calls == []
    assert not (window.data_root / 'first-launch.json').exists()
    monkeypatch.setattr('firmavex.product.runtime_pack._atomic_json', _atomic_json)
    wizard.accept()
    assert opened == [profile] and marker(window)['runtime_qualification'] == 'not_assessed'


def test_finishing_review_twice_does_not_open_or_prepare_twice(setup, monkeypatch):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    select(wizard, 'verilog-icarus')
    wizard.accept()
    before = (window.data_root / 'first-launch.json').read_bytes()
    wizard.accept()
    assert opened == ['verilog-icarus'] and controller.calls == []
    assert (window.data_root / 'first-launch.json').read_bytes() == before


def test_arm_finish_marker_records_capability_check_without_qualification(setup):
    window, wizard, controller = setup
    wizard.check()
    controller.finish({'success': True, 'native_execution': 'experimental'})
    wizard.example.setChecked(False)
    wizard.accept()
    value = marker(window)
    assert value['selected_profile'] == 'cortex-m3-mps2'
    assert value['runtime_check'] == 'passed'
    assert value['runtime_qualification'] == 'not_assessed'
    assert value['firmware_executed'] is False
    assert [command for command, payload in controller.calls] == ['doctor']


def test_cancellation_is_not_cleared_by_late_selection_or_runtime_result(setup, monkeypatch):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    wizard.check()
    wizard.reject()
    assert wizard.pending_reject and controller.cancelled
    status = wizard.runtime.status.text()
    select(wizard, 'verilog-icarus')
    controller.event.emit({'payload': {'type': 'runtime_setup', 'message': 'Late progress'}})
    assert wizard.pending_reject and wizard.runtime.status.text() == status
    controller.finish({'success': True, 'native_execution': 'experimental'})
    assert not wizard.isVisible() and not wizard.ready
    assert opened == [] and not (window.data_root / 'first-launch.json').exists()


def test_pending_rejection_cannot_be_overridden_between_busy_false_and_idle(setup, monkeypatch):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    wizard.check()
    wizard.reject()
    select(wizard, 'verilog-icarus')
    controller.busy = False
    controller.busy_changed.emit(False)
    assert wizard.pending_reject and wizard.isVisible()
    assert not wizard.runtime.isComplete()
    wizard.accept()
    assert opened == [] and not (window.data_root / 'first-launch.json').exists()
    controller.idle.emit()
    assert not wizard.isVisible() and not wizard.ready


@pytest.mark.parametrize('location', ['source-checkout', 'regular-file', 'nul-byte'])
def test_unsafe_or_invalid_preference_root_fails_before_marker_write(
        setup, monkeypatch, tmp_path, location):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    select(wizard, 'verilog-icarus')
    if location == 'source-checkout':
        # Only the approved source root is checked; no child directories are
        # enumerated and no production/private evidence locations are supplied.
        selected = Path(__file__).resolve().parents[2]
    elif location == 'regular-file':
        selected = tmp_path / 'occupied data location'
        selected.write_bytes(b'original file must remain unchanged')
    else:
        selected = Path(str(tmp_path / 'invalid data location') + '\x00')
    monkeypatch.setattr(window, 'data_root', selected)
    monkeypatch.setattr('firmavex.product.runtime_pack._atomic_json',
                        lambda *args: pytest.fail('Unsafe preferences reached the writer'))
    wizard.accept()
    assert wizard.isVisible() and not wizard._completed
    assert 'Cannot save setup preferences' in wizard.runtime.status.text()
    assert 'outside the application and source checkout' in wizard.runtime.status.text()
    assert wizard.runtime.status.textFormat() == Qt.PlainText
    assert opened == [] and controller.calls == []
    if location == 'regular-file':
        assert selected.read_bytes() == b'original file must remain unchanged'


def test_invalid_selection_cannot_finish_or_dispatch(setup, monkeypatch):
    window, wizard, controller = setup
    opened = record_backend_open(monkeypatch, window)
    wizard.backend_combo.setCurrentIndex(-1)
    wizard.accept()
    assert not wizard.runtime.isComplete()
    assert not wizard.ready and controller.calls == [] and opened == []
    assert not (window.data_root / 'first-launch.json').exists()


def test_runtime_failure_guidance_is_bounded_plain_text(setup):
    window, wizard, controller = setup
    wizard.check()
    controller.finish(error={'category': 'dependency_probe_failed',
                             'message': '<img src="synthetic-only">\x00' + 'x' * 10000})
    text = wizard.runtime.status.text()
    assert wizard.runtime.status.textFormat() == Qt.PlainText
    assert '<img src="synthetic-only">' in text
    assert '\x00' not in text and len(text) < 1800
    assert 'Next:' in text and not wizard.ready

"""Trusted ARM example transfer. Uses real bundled bytes and never runs a guest."""

from dataclasses import replace
import hashlib
import json
import shutil
import subprocess

import pytest
from PySide6.QtCore import Qt

from firmavex.desktop.projects import DesktopProject, MARKER
from firmavex.desktop.window import MainWindow
from firmavex.product.bundled_example import prepare_example
from firmavex.product.config import load_config
from firmavex.product.errors import ProductError
from firmavex.product.workspace import arm_selection
from tests.desktop.test_window import SyntheticController


def bundled_project(root):
    sample = prepare_example(root / 'local image')
    assert sample['firmware_executed'] is False
    config = load_config(sample['config_file'])
    return DesktopProject.create(root / 'local project', config.firmware, config)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def transfer(tmp_path, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail('Reviewing or importing a project launched a subprocess')

    monkeypatch.setattr(subprocess, 'Popen', unexpected)
    sender = bundled_project(tmp_path / 'sender')
    sender.save_config(replace(sender.load_config(), execution_budget=12))
    (sender.root / 'runs' / 'private.log').write_text('private test data')
    receiver = bundled_project(tmp_path / 'receiver')

    # The versioned config is the only file sent. The receiver supplies its own image.
    inbox = tmp_path / 'review copy'
    inbox.mkdir()
    config = inbox / 'project.json'
    shutil.copyfile(sender.config_path, config)
    assert digest(config) == digest(sender.config_path)
    assert digest(receiver.firmware_path) == digest(sender.firmware_path)
    shutil.copyfile(receiver.firmware_path, inbox / 'firmware.elf')
    return sender, inbox


def test_review_import_and_reopen_in_fresh_location(transfer, tmp_path, qtbot, monkeypatch):
    sender, inbox = transfer
    config = inbox / 'project.json'
    payload = json.loads(config.read_bytes())
    assert payload['schema_version'] == 1 and payload['firmware'] == 'firmware.elf'
    assert all(payload[key] is None for key in ('compiler', 'gdb', 'qemu'))
    assert all('sender' not in str(value) for value in payload.values())
    before = {item.name: digest(item) for item in inbox.iterdir()}
    assert set(before) == {'project.json', 'firmware.elf'}

    controller = SyntheticController()
    window = MainWindow(controller, data_root=tmp_path / 'receiver data')
    qtbot.addWidget(window)
    window.show()
    window.backend_action.trigger()
    workspace = window._universal_window
    monkeypatch.setattr(workspace.controller, 'start',
                        lambda *a, **k: pytest.fail('Review dispatched a backend operation'))
    workspace.profile_combo.setCurrentIndex(workspace.profile_combo.findData('cortex-m3-mps2'))
    workspace.source_edit.setText(str(config))
    assert not workspace.trust_box.isChecked()
    qtbot.mouseClick(workspace.arm_button, Qt.LeftButton)
    qtbot.waitUntil(lambda: not window.busy)
    assert window.project is None and window.budget_spin.value() == 12
    assert not window.run_button.isEnabled() and not window.observe_button.isEnabled()
    assert not (inbox / MARKER).exists()

    destination = tmp_path / 'imported project'
    window.project_dir_edit.setText(str(destination))
    assert not destination.exists()
    qtbot.mouseClick(window.create_button, Qt.LeftButton)
    qtbot.waitUntil(lambda: not window.busy)
    assert window.project is not None and window.project.root == destination.resolve()
    assert window.project.config_path.read_bytes() == config.read_bytes()
    assert not any((destination / 'runs').iterdir())
    assert len(list((destination / 'configurations').iterdir())) == 1
    marker = json.loads((destination / MARKER).read_bytes())
    assert marker['project_id'] != json.loads((sender.root / MARKER).read_bytes())['project_id']
    assert marker['source_firmware'] == str((inbox / 'firmware.elf').resolve())
    assert {item.name: digest(item) for item in inbox.iterdir()} == before
    assert (sender.root / 'runs' / 'private.log').read_text() == 'private test data'

    # Reopen the newly owned copy even when the original review directory has moved.
    inbox.rename(tmp_path / 'moved review copy')
    assert window.open_project(destination)
    qtbot.waitUntil(lambda: not window.busy)
    assert window.status_label.text().startswith('Project open.')
    assert window.project.load_config() == replace(
        sender.load_config(), firmware=destination / 'firmware.elf')
    assert controller.calls == []


@pytest.mark.parametrize('change', ['image', 'settings', 'marker-version', 'missing-history'])
def test_imported_project_rejects_altered_or_incomplete_state(transfer, tmp_path, change):
    _, inbox = transfer
    existing, config = arm_selection(inbox / 'project.json')
    assert existing is None
    project = DesktopProject.create(tmp_path / 'new local project', config.firmware, config)
    if change == 'image':
        data = project.firmware_path.read_bytes()
        project.firmware_path.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
    elif change == 'settings':
        value = json.loads(project.config_path.read_bytes())
        value['execution_budget'] += 1
        project.config_path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
    elif change == 'marker-version':
        path = project.root / MARKER
        value = json.loads(path.read_bytes())
        path.write_text(json.dumps(dict(value, schema_version=2)))
    else:
        (project.root / 'configurations').rename(project.root / 'moved history')
    with pytest.raises(ProductError) as refused:
        DesktopProject.open(project.root)
    expected = 'artifact_changed' if change == 'image' else 'desktop_project_error'
    assert refused.value.category == expected


def test_external_configuration_schema_checked_before_import(transfer):
    _, inbox = transfer
    path = inbox / 'project.json'
    value = json.loads(path.read_bytes())
    path.write_text(json.dumps(dict(value, schema_version=2)))
    with pytest.raises(ProductError, match='schema_version'):
        arm_selection(path)
    assert not (inbox / MARKER).exists()

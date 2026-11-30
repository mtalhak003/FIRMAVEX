"""Real trusted Linux demo archives; no runtime substitutes or research campaign."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

import pytest

from tests.backends.test_backends import required
from tests.product.test_packaging import distributions


pytestmark = pytest.mark.skipif(sys.platform != 'linux', reason='Actual Linux demonstration required')


@pytest.fixture(scope='module')
def completed_demo(tmp_path_factory):
    required('qemu-system-arm', 'gdb-multiarch', 'qemu-system-riscv32', 'iverilog', 'vvp')
    from firmavex.product import offline_demo
    root = tmp_path_factory.mktemp('real offline demo with spaces') / 'completed'
    result = offline_demo.run(root)
    assert result['status'] == 'completed'
    return root


def file_hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


def test_actual_six_cases_and_reports(completed_demo):
    from firmavex.product import services, offline_demo
    from firmavex.backends.engine import inspect_run
    root = completed_demo
    assert {p.name for p in (root / 'runs').iterdir()} == {
        'arm-positive', 'arm-negative', 'rv32-positive', 'rv32-negative', 'hdl-pass', 'hdl-invalid'}
    for case, expected in [('arm-positive', 'configured_failure_observed'),
                           ('arm-negative', 'configured_failure_not_observed')]:
        result = services.inspect_run(root / 'runs' / case)['result']
        assert result['measurement_mode'] == 'real_firmware' and result['outcome'] == expected
        assert result['accounting']['attempted_executions'] == 1
        assert result['accounting']['successful_executions'] == 1
        assert result['accounting']['infrastructure_failures'] == 0
    for case, expected, mode in [('rv32-positive', 'triggered', 'real_firmware'),
                                 ('rv32-negative', 'passed', 'real_firmware'),
                                 ('hdl-pass', 'passed', 'real_simulation'),
                                 ('hdl-invalid', 'invalid_output', 'real_simulation')]:
        result = inspect_run(root / 'runs' / case)
        assert result['status'] == expected and result['evidence']['measurement_mode'] == mode
        assert result['evidence']['cleanup_verified'] is True
        assert all(item['reaped'] for item in result['evidence']['cleanup'])
        report = root / 'reports' / case
        assert json.loads((report / 'result.json').read_text()) == result
        for name, digest in json.loads((report / 'checksums.json').read_text()).items():
            assert hashlib.sha256((report / name).read_bytes()).hexdigest() == digest
    assert (root / 'reports' / 'hdl-invalid' / 'waveform.vcd').is_file()
    assert offline_demo.verify(root)['status'] == 'verified'


def test_relocated_archive_verifies_readonly_without_tools(completed_demo, tmp_path, monkeypatch):
    from firmavex.product import offline_demo
    root = tmp_path / 'relocated complete archive'
    shutil.copytree(completed_demo, root)
    before = file_hashes(root)
    monkeypatch.setenv('PATH', '')
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Read-only verification launched a process'))
    paths = list(root.rglob('*'))
    try:
        for path in paths:
            path.chmod(0o555 if path.is_dir() else 0o444)
        root.chmod(0o555)
        result = offline_demo.verify(root)
        assert result['status'] == 'verified'
        assert file_hashes(root) == before
    finally:
        root.chmod(0o700)
        for path in paths:
            path.chmod(0o700 if path.is_dir() else 0o600)


@pytest.mark.parametrize('kind', ['waveform', 'missing-plan', 'unexpected-file'])
def test_real_archive_tampering_is_rejected(completed_demo, tmp_path, kind):
    from firmavex.product import offline_demo
    root = tmp_path / kind
    shutil.copytree(completed_demo, root)
    if kind == 'waveform':
        (root / 'reports' / 'hdl-invalid' / 'waveform.vcd').write_bytes(b'changed test-owned waveform')
    elif kind == 'missing-plan':
        (root / 'plan.json').unlink()
    else:
        (root / 'unexpected.txt').write_text('Not listed by the completed inventory')
    with pytest.raises(ValueError):
        offline_demo.verify(root)


def test_existing_archive_refused_before_any_tool_probe(completed_demo, monkeypatch):
    from firmavex.product import offline_demo
    from firmavex.product.errors import ProductError
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Stale output triggered a tool probe'))
    with pytest.raises(ProductError) as refused:
        offline_demo.run(completed_demo)
    assert refused.value.category == 'output_exists'


@pytest.mark.parametrize('case,name', [('rv32-positive', 'firmware.elf'),
                                      ('hdl-pass', 'testbench.v'), ('hdl-invalid', 'testbench.v')])
def test_rewritten_inventory_cannot_hide_retained_input_contradiction(
        completed_demo, tmp_path, case, name):
    from firmavex.product import offline_demo
    root = tmp_path / 'changed retained input'
    shutil.copytree(completed_demo, root)
    relative = 'runs/' + case + '/' + name
    target = root / relative
    changed = target.read_bytes() + b'\nchanged test-owned retained bytes'
    target.write_bytes(changed)
    inventory = json.loads((root / 'inventory.json').read_text())
    inventory['files'][relative] = {'sha256': hashlib.sha256(changed).hexdigest(),
                                    'size_bytes': len(changed)}
    (root / 'inventory.json').write_text(json.dumps(inventory))
    with pytest.raises(ValueError):
        offline_demo.verify(root)


def test_inventory_replacement_during_verification_is_rejected(completed_demo, tmp_path, monkeypatch):
    from firmavex.product import offline_demo
    root = tmp_path / 'observable inventory replacement'
    shutil.copytree(completed_demo, root)
    original = offline_demo._case
    changed = False
    def inspect_case(*args, **kwargs):
        nonlocal changed
        result = original(*args, **kwargs)
        if not changed:
            changed = True
            (root / 'inventory.json').write_text('{}')
        return result
    monkeypatch.setattr(offline_demo, '_case', inspect_case)
    with pytest.raises(ValueError):
        offline_demo.verify(root)
    assert changed


def test_actual_between_case_cancellation_preserves_partial(completed_demo, tmp_path):
    from firmavex.product import offline_demo, services
    cancelled = threading.Event()
    events = []
    def stop_after_first(event):
        events.append(event)
        if event.get('phase') == 'case_complete' and event.get('completed_cases') == 1:
            cancelled.set()
    root = tmp_path / 'cancelled partial'
    with pytest.raises(KeyboardInterrupt):
        offline_demo.run(root, cancel_event=cancelled, event_callback=stop_after_first)
    assert any(e.get('phase') == 'case_complete' for e in events)
    assert {p.name for p in (root / 'runs').iterdir()} == {'arm-positive'}
    result = services.inspect_run(root / 'runs' / 'arm-positive')['result']
    assert result['accounting']['attempted_executions'] == 1
    assert result['accounting']['successful_executions'] == 1
    failure = json.loads((root / 'FAILED.json').read_text())
    assert failure['status'] == 'cancelled' and failure['completed_cases'] == 1
    assert not (root / 'inventory.json').exists()
    assert (root / 'INCOMPLETE.json').is_file()
    with pytest.raises((ValueError, OSError)):
        offline_demo.verify(root)


def test_actual_installed_wheel_demo_outside_checkout(distributions, tmp_path):
    required('qemu-system-arm', 'gdb-multiarch', 'qemu-system-riscv32', 'iverilog', 'vvp')
    _, wheel, _ = distributions
    installed = tmp_path / 'installed wheel'
    environment = os.environ.copy()
    environment.pop('PYTHONHOME', None)
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    environment['PYTHONPATH'] = str(installed)
    def command(arguments, *, env=environment):
        result = subprocess.run([sys.executable, '-B', *map(str, arguments)],
                                cwd=tmp_path, env=env, capture_output=True, text=True, timeout=180)
        assert result.returncode == 0, result.stdout[-4000:] + result.stderr[-4000:]
        return result.stdout
    command(['-m', 'pip', 'install', '--no-index', '--no-deps', '--no-compile',
             '--target', installed, wheel])
    located = command(['-c', 'import firmavex; print(firmavex.__file__)'])
    assert Path(located.strip()).is_relative_to(installed)
    launcher = installed / 'bin' / 'firmavex-demo'
    assert launcher.is_file()
    archive = tmp_path / 'packaged CLI archive'
    completed = json.loads(command([launcher, 'run', '--output', archive]))
    assert completed['status'] == 'completed' and completed['completed_cases'] == 6
    copied = tmp_path / 'portable packaged archive'
    shutil.copytree(archive, copied)
    no_tools = dict(environment, PATH='')
    verified = json.loads(command([launcher, 'verify', copied], env=no_tools))
    assert verified['status'] == 'verified' and verified['firmware_dispatched'] is False

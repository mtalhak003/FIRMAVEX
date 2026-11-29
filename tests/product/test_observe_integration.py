"""Real ARM exact-input observations; no mocked firmware or frozen corpus."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from firmavex.product import runtime, services
from firmavex.product.bundled_example import prepare_example
from firmavex.product.config import load_config
from firmavex.product.errors import ProductError
from firmavex.product.store import RunStore
from tests.product.test_runtime import actual_bundled_example


@pytest.fixture
def observed_children(monkeypatch):
    original = runtime._spawn
    children = []

    def spawn(*args, **kwargs):
        owned = original(*args, **kwargs)
        children.append(owned)
        return owned

    monkeypatch.setattr(runtime, '_spawn', spawn)
    yield children
    # Original Popen objects avoid confusing recycled PIDs with owned guests.
    for child, stdout, stderr in children:
        assert child.poll() is not None
        assert not stdout.thread.is_alive() and not stderr.thread.is_alive()


@pytest.mark.parametrize('values,expected', [((2, 1), True), ((2, 0), False)],
                         ids=['configured-trigger', 'negative-control'])
def test_actual_single_input_observation_and_readonly_export(
        actual_bundled_example, tmp_path, observed_children, values, expected):
    config, _, firmware_sha = actual_bundled_example
    config = replace(config, collect_signature=False)
    output = tmp_path / 'one observed vector'
    result = services.observe_project(config, values, output)
    assert result['success'] and result['measurement_mode'] == 'real_firmware'
    assert result['outcome'] == ('configured_failure_observed' if expected
                                 else 'configured_failure_not_observed')
    assert result['observation_input'] == list(values)
    assert result['accounting']['execution_budget'] == 1
    assert result['accounting']['attempted_executions'] == 1
    assert result['accounting']['successful_executions'] == 1
    assert result['accounting']['infrastructure_failures'] == 0
    assert result['triggering_input'] == (list(values) if expected else None)
    assert result['firmware_sha256'] == firmware_sha
    with RunStore(output) as store:
        saved = store.snapshot()
    assert saved['metadata']['operation'] == 'observation'
    assert len(saved['attempts']) == 1
    evidence = saved['attempts'][0]['record']['evidence']
    assert evidence['observation']['inputs_read_back'] == dict(zip(config.input_symbols, values))
    assert evidence['observation']['observed_value'] == int(expected)
    assert all(evidence[k] is True for k in ('guest_dispatched', 'input_injected',
               'completion_reached', 'cleanup_verified'))
    assert all(p['reaped'] for p in evidence['cleanup']['processes'])
    assert len(observed_children) == 2
    before = {p.name: p.read_bytes() for p in output.iterdir() if p.is_file()}
    inspected = services.inspect_run(output)
    assert inspected['accounting_verification']['status'] == 'receipt_accounting_consistent'
    report = tmp_path / 'exported report'
    services.export_run(output, report)
    for line in (report / 'SHA256SUMS').read_text().splitlines():
        checksum, name = line.split('  ', 1)
        assert hashlib.sha256((report / name).read_bytes()).hexdigest() == checksum
    assert before == {p.name: p.read_bytes() for p in output.iterdir() if p.is_file()}
    if expected:
        replay = services.reproduce_run(output, tmp_path / 'fresh reproduction', attempts=1)
        assert replay['outcome'] == 'reproduced_in_emulator'
        assert replay['accounting']['attempted_executions'] == 1
        assert replay['reproduction']['input'] == list(values)
    else:
        with pytest.raises(ProductError) as rejected:
            services.reproduce_run(output, tmp_path / 'no invented trigger')
        assert rejected.value.category == 'no_saved_trigger'
        assert not (tmp_path / 'no invented trigger').exists()


def test_actual_supervised_observe_cli(actual_bundled_example, tmp_path):
    # Fixture performs required runtime discovery before dispatch; preparation
    # itself remains compiler-free and does not execute a guest.
    prepared = prepare_example(tmp_path / 'independent CLI example')
    config_path = Path(prepared['config_file'])
    config = replace(load_config(config_path), collect_signature=False)
    config_path.write_text(json.dumps(config.to_dict()), encoding='utf-8')
    output = tmp_path / 'supervised observation'
    completed = subprocess.run([sys.executable, '-B', '-m', 'firmavex.product.cli',
        'observe', str(config_path), '--values', '2', '1', '--output-dir', str(output)],
        capture_output=True, text=True, timeout=45)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    result = json.loads(completed.stdout)
    assert result['measurement_mode'] == 'real_firmware'
    assert result['success'] and result['observation_input'] == [2, 1]
    assert result['triggering_input'] == [2, 1]
    assert result['accounting']['attempted_executions'] == 1
    assert services.inspect_run(output)['attempts_recorded'] == 1

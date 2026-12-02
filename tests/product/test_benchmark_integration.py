"""Actual trusted Linux regression archives; separate from reported benchmark data."""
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
from firmavex.product import benchmark as bench


pytestmark = pytest.mark.skipif(sys.platform != 'linux', reason='Actual trusted Linux benchmarks required')


def hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


@pytest.fixture(scope='module')
def actual_benchmark(tmp_path_factory):
    required('qemu-system-arm', 'gdb-multiarch', 'qemu-system-riscv32', 'iverilog', 'vvp')
    root = tmp_path_factory.mktemp('trusted benchmark regression with spaces') / 'complete'
    result = bench.run(root)
    assert result['status'] == 'completed'
    return root


def test_actual_fixed_eighteen_observations_and_sixty_three_command_timings(actual_benchmark):
    result = json.loads((actual_benchmark / 'result.json').read_text())
    assert len(result['rounds']) == 3
    assert sum(len(row['cases']) for row in result['rounds']) == 18
    assert sum(len(row['commands']) for row in result['rounds']) == 63
    assert result['summary']['completed_cases'] == 18
    for row in result['rounds']:
        assert [c['status'] for c in row['cases']] == [
            'configured_failure_observed', 'configured_failure_not_observed',
            'triggered', 'passed', 'passed', 'invalid_output']
        assert all(c['recorded_lifecycle_seconds'] > 0 for c in row['cases'])
        assert all(e['elapsed_ns'] > 0 and e['outcome'] == 'returned' for e in row['commands'])
        assert row['resources']['peak_memory_bytes'] is None
    assert bench.verify(actual_benchmark)['verification'] == 'passed'


def test_actual_archive_relocation_is_readonly_without_tools_or_git(actual_benchmark, tmp_path, monkeypatch):
    copied = tmp_path / 'readonly copy'
    shutil.copytree(actual_benchmark, copied)
    before = hashes(copied)
    for p in copied.rglob('*'):
        if p.is_file(): p.chmod(0o444)
    def forbidden(*a, **k): pytest.fail('Read-only verification launched a process or context probe')
    monkeypatch.setattr(bench.demo, '_invoke', forbidden)
    monkeypatch.setattr(bench, '_source_context', forbidden)
    monkeypatch.setattr(bench, '_host_context', forbidden)
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    try:
        assert bench.verify(copied)['completed_cases'] == 18
        assert hashes(copied) == before
    finally:
        for p in copied.rglob('*'):
            if p.is_file(): p.chmod(0o644)


@pytest.mark.parametrize('mutation', ['failed-marker', 'incomplete-marker', 'missing-trace',
                                     'modified-observation', 'extra-round-entry'])
def test_tampered_or_incomplete_copies_cannot_be_completed(actual_benchmark, tmp_path, mutation):
    copied = tmp_path / 'mutated evidence copy'
    shutil.copytree(actual_benchmark, copied)
    if mutation in {'failed-marker', 'incomplete-marker'}:
        (copied / ('FAILED.json' if mutation == 'failed-marker' else 'INCOMPLETE.json')).write_text('{}')
    elif mutation == 'missing-trace':
        (copied / 'measurements.jsonl').unlink()
    elif mutation == 'modified-observation':
        p = copied / 'rounds/round-001/runs/rv32-positive/result.json'
        p.write_bytes(p.read_bytes() + b' ')
    else:
        (copied / 'rounds/unexpected.txt').write_bytes(b'not part of the protocol')
    with pytest.raises((OSError, ValueError)):
        bench.verify(copied)


def test_wrong_version_is_rejected_even_after_rehashing_a_copy(actual_benchmark, tmp_path):
    copied = tmp_path / 'wrong-version copy'
    shutil.copytree(actual_benchmark, copied)
    roundroot = copied / 'rounds/round-001'
    p = roundroot / 'preflight.json'
    ready = json.loads(p.read_text())
    ready['profiles']['riscv32-virt']['tools']['gdb-multiarch']['version'] = 'synthetic incorrect version'
    p.write_bytes(bench._encoded(ready))
    inventory = json.loads((roundroot / 'inventory.json').read_text())
    inventory.update(bench.demo._scan(roundroot))
    (roundroot / 'inventory.json').write_bytes(bench._encoded(inventory))
    # The original demo verifier compares identities, not version labels.
    assert bench.demo.verify(roundroot)['status'] == 'verified'
    outer = json.loads((copied / 'inventory.json').read_text())
    outer.update(bench._scan(copied))
    (copied / 'inventory.json').write_bytes(bench._encoded(outer))
    with pytest.raises(ValueError, match='version|identity|identit'):
        bench.verify(copied)


def test_actual_boundary_interruption_retains_one_round_without_automatic_rerun(tmp_path):
    required('qemu-system-arm', 'gdb-multiarch', 'qemu-system-riscv32', 'iverilog', 'vvp')
    cancel = threading.Event()
    events = []
    def stop(event):
        events.append(event)
        cancel.set()
    root = tmp_path / 'interrupted benchmark'
    with pytest.raises(KeyboardInterrupt):
        bench.run(root, cancel_event=cancel, event_callback=stop)
    assert events == [{'type': 'benchmark_progress', 'completed_rounds': 1, 'total_rounds': 3}]
    assert (root / 'rounds/round-001/summary.json').is_file()
    assert not (root / 'rounds/round-002').exists()
    assert json.loads((root / 'FAILED.json').read_text())['completed_rounds'] == 1
    assert not (root / 'inventory.json').exists() and not (root / 'result.json').exists()
    assert bench.demo.verify(root / 'rounds/round-001')['status'] == 'verified'
    with pytest.raises((OSError, ValueError)):
        bench.verify(root)

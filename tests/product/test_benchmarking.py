"""Synthetic failures and filesystem boundaries; no fixture is execution proof."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import threading

import pytest

from firmavex.product import benchmark as bench
from firmavex.product.errors import ProductError


@pytest.fixture
def controlled(monkeypatch):
    if sys.platform != 'linux':
        pytest.skip('Benchmark execution orchestration is Linux-only; record schemas are tested portably')
    source = {'application_version': 'synthetic-test', 'pyelftools_version': 'synthetic-test',
              'git': None, 'selected_source_files': {name: {'sha256': 'a' * 64, 'size_bytes': 1}
                                                   for name in bench._SOURCE_FILES}}
    host = bench._host_context()
    monkeypatch.setattr(bench, '_source_context', lambda: deepcopy(source))
    monkeypatch.setattr(bench, '_host_context', lambda: deepcopy(host))
    return source, host


def test_plan_cli_is_deterministic_and_starts_nothing(monkeypatch, capsys):
    monkeypatch.setattr(bench.demo, 'run', lambda *a, **k: pytest.fail('Plan dispatched execution'))
    assert bench.main(['plan']) == 0
    first = capsys.readouterr().out
    assert bench.main(['plan']) == 0
    assert first == capsys.readouterr().out
    assert json.loads(first)['repetitions'] == 3


@pytest.mark.parametrize('platform', ['darwin', 'win32'], ids=['macos', 'windows'])
def test_non_linux_run_never_accesses_output_or_tools(monkeypatch, platform):
    monkeypatch.setattr(bench.sys, 'platform', platform)
    monkeypatch.setattr(bench.demo, '_root', lambda *a, **k: pytest.fail('Unsupported run accessed paths'))
    with pytest.raises(ValueError, match='requires Linux'):
        bench.run('/synthetic/not-created')


def test_precancel_does_not_capture_source_or_create_output(controlled, tmp_path, monkeypatch):
    cancel = threading.Event(); cancel.set()
    monkeypatch.setattr(bench, '_source_context', lambda: pytest.fail('Cancelled run captured source'))
    out = tmp_path / 'never-created'
    with pytest.raises(KeyboardInterrupt):
        bench.run(out, cancel_event=cancel)
    assert not out.exists()


def test_existing_output_is_not_overwritten_or_dispatched(controlled, tmp_path, monkeypatch):
    sentinel = tmp_path / 'keep'; sentinel.write_bytes(b'original')
    monkeypatch.setattr(bench.demo, 'run', lambda *a, **k: pytest.fail('Existing output executed firmware'))
    with pytest.raises(ValueError, match='fresh'):
        bench.run(tmp_path)
    assert sentinel.read_bytes() == b'original'


def test_default_drift_is_rejected_before_output_or_execution(controlled, tmp_path, monkeypatch):
    from firmavex.product import example
    original = example.example_configuration
    def drift():
        return {**original(), 'failure_value': True}
    monkeypatch.setattr(example, 'example_configuration', drift)
    monkeypatch.setattr(bench.demo, 'run', lambda *a, **k: pytest.fail('Drift executed firmware'))
    with pytest.raises(ValueError, match='defaults'):
        bench.run(tmp_path / 'never-created')
    assert not (tmp_path / 'never-created').exists()


@pytest.mark.parametrize('error', [ValueError('private/token=do-not-publish'), KeyboardInterrupt('cancel'),
                                  SystemExit(31)], ids=['failure', 'interrupt', 'system-exit'])
def test_interruption_retains_protocol_and_partial_trace_without_completion(controlled, tmp_path, monkeypatch, error):
    out = tmp_path / 'partial'
    calls = []
    def interrupted(directory, **kwargs):
        calls.append(directory)
        kwargs['timing_callback']({'command': 'prepare_example', 'case': None, 'phase': 'prepare',
                                   'elapsed_ns': 1, 'outcome': 'raised'})
        raise error
    monkeypatch.setattr(bench.demo, 'run', interrupted)
    with pytest.raises(type(error)) as caught:
        bench.run(out)
    assert caught.value is error and len(calls) == 1
    assert (out / 'protocol.json').is_file() and (out / 'INCOMPLETE.json').is_file()
    assert not (out / 'result.json').exists() and not (out / 'inventory.json').exists()
    assert len((out / 'measurements.jsonl').read_text().splitlines()) == 1
    failure = (out / 'FAILED.json').read_text()
    assert 'do-not-publish' not in failure
    assert json.loads(failure)['completed_rounds'] == 0
    with pytest.raises((OSError, ValueError)):
        bench.verify(out)


@pytest.mark.parametrize('original,persistence,expected', [
    (KeyboardInterrupt('first'), OSError('write'), KeyboardInterrupt),
    (SystemExit(11), KeyboardInterrupt('later'), SystemExit),
    (ValueError('failure'), KeyboardInterrupt('persist cancellation'), KeyboardInterrupt),
    (ValueError('failure'), SystemExit(19), SystemExit),
], ids=['cancel-write', 'exit-cancel', 'failure-cancel', 'failure-exit'])
def test_failure_persistence_preserves_control_flow(controlled, tmp_path, monkeypatch, original, persistence, expected):
    def fail(*a, **k): raise original
    monkeypatch.setattr(bench.demo, 'run', fail)
    write = bench.demo._write
    def blocked(path, value):
        if path.name == 'FAILED.json': raise persistence
        return write(path, value)
    monkeypatch.setattr(bench.demo, '_write', blocked)
    out = tmp_path / 'partial'
    with pytest.raises(expected) as caught:
        bench.run(out)
    assert caught.value is (persistence if expected is type(persistence) and isinstance(original, Exception) else original)
    assert (out / 'INCOMPLETE.json').exists() and not (out / 'inventory.json').exists()


@pytest.mark.parametrize('control_original', [True, False], ids=['original-cancellation', 'new-note-cancellation'])
def test_note_failure_cannot_mask_control_flow(controlled, tmp_path, monkeypatch, control_original):
    later = KeyboardInterrupt('note cancellation')
    class BadInterrupt(KeyboardInterrupt):
        def add_note(self, note): raise RuntimeError('note formatting failed')
    class BadOrdinary(ValueError):
        def add_note(self, note): raise later
    original = BadInterrupt('original') if control_original else BadOrdinary('ordinary')
    def fail(*a, **k): raise original
    monkeypatch.setattr(bench.demo, 'run', fail)
    write = bench.demo._write
    def denied(path, value):
        if path.name == 'FAILED.json': raise OSError('write failure')
        return write(path, value)
    monkeypatch.setattr(bench.demo, '_write', denied)
    with pytest.raises(KeyboardInterrupt) as caught:
        bench.run(tmp_path / 'partial')
    assert caught.value is (original if control_original else later)


@pytest.mark.parametrize('field,value', [('size_bytes', True), ('size_bytes', -1), ('sha256', 'A' * 64),
                                        ('sha256', 'private/path')], ids=['bool-size', 'negative-size', 'upper-sha', 'bad-sha'])
def test_malformed_inventory_identities_are_rejected(field, value):
    identity = {'sha256': 'a' * 64, 'size_bytes': 1}; identity[field] = value
    with pytest.raises(ValueError):
        bench._file_identities({'sample': identity})


@pytest.mark.parametrize('name', ['', '/absolute', '../escape', 'a/../b', 'a//b',
                                 'a/./b', 'C:/drive', 'a\\b', 'a/'])
def test_unsafe_relative_names_are_rejected_without_access(name):
    with pytest.raises(ValueError):
        bench._relative_name(name)


@pytest.mark.parametrize('field,value', [('schema_version', True), ('warmup', False)],
                         ids=['boolean-version', 'boolean-zero'])
def test_typed_protocol_aliases_cannot_pass_before_receipt_verification(tmp_path, monkeypatch, field, value):
    protocol = bench.records.plan(); protocol[field] = value
    bench.demo._write(tmp_path / 'protocol.json', protocol)
    bench.demo._write(tmp_path / 'inventory.json', {'schema_version': 1,
        'kind': 'firmavex_trusted_benchmark_inventory', **bench._scan(tmp_path)})
    monkeypatch.setattr(bench.records, 'collect_cases', lambda *a, **k: pytest.fail('Bad protocol reached receipt verification'))
    with pytest.raises(ValueError, match='protocol'):
        bench.verify(tmp_path)


def test_unexpected_regular_round_sibling_is_rejected(tmp_path):
    (tmp_path / 'rounds').mkdir()
    (tmp_path / 'rounds/extra.txt').write_bytes(b'not-a-round')
    with pytest.raises(ValueError, match='repetition'):
        bench._scan(tmp_path)


def test_links_and_hardlinks_fail_closed(tmp_path):
    source = tmp_path / 'outside'; source.write_bytes(b'sentinel')
    root = tmp_path / 'archive'; root.mkdir()
    linked = root / 'protocol.json'
    try: linked.symlink_to(source)
    except OSError as exc: pytest.skip('Symlink creation unavailable: ' + type(exc).__name__)
    with pytest.raises(ValueError): bench._scan(root)
    assert source.read_bytes() == b'sentinel'


def test_hashing_detects_observable_mid_read_change(tmp_path, monkeypatch):
    p = tmp_path / 'sample'; p.write_bytes(b'original')
    original = hashlib.sha256
    class Changing:
        def __init__(self): self.value = original()
        def update(self, data):
            self.value.update(data)
            p.write_bytes(b'changed file length')
        def hexdigest(self): return self.value.hexdigest()
    monkeypatch.setattr(bench.hashlib, 'sha256', Changing)
    with pytest.raises(ValueError, match='changed'):
        bench._identity(p)


def test_scan_and_trace_are_bounded(tmp_path, monkeypatch):
    (tmp_path / 'protocol.json').write_bytes(b'123')
    monkeypatch.setattr(bench, 'MAX_BYTES', 2)
    with pytest.raises(ValueError, match='byte limit'):
        bench._scan(tmp_path)
    monkeypatch.setattr(bench, 'MAX_TRACE', 1)
    with (tmp_path / 'trace').open('xb') as stream:
        with pytest.raises(ValueError, match='trace'):
            bench._append(stream, {'kind': 'synthetic_test'})


def test_context_requires_consistent_git_dirty_declaration(controlled):
    source, host = controlled
    empty = hashlib.sha256(b'').hexdigest()
    context = {'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_context',
               'source': source, 'host': host, 'consistency': {'status': 'stable_observed', 'atomic': False}}
    source['git'] = {'revision': 'a' * 40, 'dirty_scoped': False, 'status_sha256': empty,
                     'staged_diff_sha256': 'b' * 64, 'unstaged_diff_sha256': empty,
                     'scope': 'Checkout excluding evidence/**; not a whole-filesystem snapshot.'}
    with pytest.raises(ValueError, match='Contradictory'):
        bench._context_record(context)


def test_missing_resource_samples_are_unknown_not_zero():
    result = bench._resource_delta(None, None)
    assert all(value is None for value in result.values())
    with pytest.raises(ValueError, match='resource'):
        bench._resource_delta((1., 0., 0., 0.), (0., 0., 0., 0.))


def test_cli_failure_is_nonzero_and_sanitized(monkeypatch, capsys):
    def fail(*a, **k): raise ProductError('missing_dependency', '/private/secret-token')
    monkeypatch.setattr(bench, 'run', fail)
    assert bench.main(['run', '/synthetic/output']) == 1
    text = capsys.readouterr().err
    assert 'secret-token' not in text and 'ProductError' in text


@pytest.mark.skipif(sys.platform != 'linux', reason='Linux host Git POSIX permission policy')
def test_host_git_hardlinks_do_not_relax_artifact_policy(tmp_path, monkeypatch):
    import os
    path = tmp_path / 'trusted-git'; path.write_bytes(b'host utility fixture, never executed')
    path.chmod(0o755)
    alias = tmp_path / 'git-alias'
    try: os.link(path, alias)
    except OSError as exc: pytest.skip('Host hard-link fixture unavailable: ' + type(exc).__name__)
    monkeypatch.setattr(bench.shutil, 'which', lambda name: str(path))
    assert bench._git_executable() == str(path)
    with pytest.raises(ValueError):
        bench.checked_path(path)
    path.chmod(0o777)
    with pytest.raises(ValueError, match='Git'):
        bench._git_executable()


def test_public_verification_cannot_request_unsealed_acceptance(tmp_path):
    with pytest.raises(TypeError):
        bench.verify(tmp_path, _sealing=True)

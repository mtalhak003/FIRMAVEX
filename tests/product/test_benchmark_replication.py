"""Readiness and refusal regressions; never a substitute for a second host."""
import hashlib
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import threading
import zipfile

import pytest

from firmavex.product import benchmark_replication as replication


REFERENCE = Path(__file__).resolve().parents[2] / 'docs/product/benchmarks/batch53-linux-developer-host'


def test_reference_is_consistency_checked_but_never_a_complete_archive(monkeypatch):
    monkeypatch.setattr(replication.benchmark, 'verify', lambda *a, **k: pytest.fail('Excerpt claimed full archive'))
    value = replication.reference(REFERENCE)
    assert value['complete_archive_verified'] is False
    assert value['context']['source']['git']['revision'] == replication.SOURCE
    assert value['result']['summary']['completed_cases'] == 18


def test_absent_candidate_never_creates_fake_measurements_or_independence(monkeypatch):
    monkeypatch.setattr(replication.statistics, 'compare_rounds', lambda *a, **k: pytest.fail('Missing run was compared'))
    result = replication.assess(REFERENCE)
    assert result['comparison'] is None and result['comparison_state'] == 'not_performed'
    assert result['candidate_complete_archive'] == 'not_supplied'
    assert result['independence'] == 'not_established'
    assert result['independent_replication_verified'] is False
    assert result['blocking_reasons'] == ['complete_original_archive_missing', 'candidate_not_supplied']


def test_partial_published_excerpt_cannot_be_used_as_candidate(tmp_path):
    copied = tmp_path / 'incomplete excerpt'
    copied.mkdir()
    for name in replication.REFERENCE_DIGESTS:
        (copied / name).write_bytes((REFERENCE / name).read_bytes())
    with pytest.raises((OSError, ValueError)):
        replication.assess(REFERENCE, candidate_archive=copied)


@pytest.mark.parametrize('name', list(replication.REFERENCE_DIGESTS))
def test_reference_tampering_fails_before_authoritative_summary(tmp_path, name):
    for item in replication.REFERENCE_DIGESTS:
        data = (REFERENCE / item).read_bytes()
        (tmp_path / item).write_bytes(data + (b' ' if item == name else b''))
    with pytest.raises(ValueError, match='identity'):
        replication.reference(tmp_path)


def test_readiness_package_is_deterministic_path_free_and_does_not_execute(tmp_path, monkeypatch):
    def forbidden(*a, **k): pytest.fail('Readiness preparation dispatched a process/guest')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(replication.benchmark, 'run', forbidden)
    first, second = tmp_path / 'first output', tmp_path / 'second output'
    report = replication.prepare(REFERENCE, first)
    replication.prepare(REFERENCE, second)
    assert report['replication_executed'] is False
    assert report['independence'] == 'not_established'
    assert not (first / 'INCOMPLETE.json').exists()
    assert (first / 'replication-readiness.zip').read_bytes() == (second / 'replication-readiness.zip').read_bytes()
    ledger = json.loads((first / 'evidence-ledger.json').read_bytes())
    assert ledger['comparison'] is None
    request = json.loads((first / 'request.json').read_bytes())
    assert request['frozen_engine_revision'] == replication.SOURCE and request['readiness_only'] is True
    with zipfile.ZipFile(first / 'replication-readiness.zip') as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(set(archive.namelist())) == 11
        assert not any('INCOMPLETE' in n for n in archive.namelist())
        for line in archive.read('SHA256SUMS').decode().splitlines():
            digest, name = line.split('  ', 1)
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
        assert str(tmp_path).encode() not in archive.read('request.json')
        assert 'not a completed experiment' in archive.read('README.md').decode().lower()


def test_existing_output_is_preserved(tmp_path):
    keep = tmp_path / 'keep.txt'
    keep.write_bytes(b'original')
    with pytest.raises((OSError, ValueError)):
        replication.prepare(REFERENCE, tmp_path)
    assert keep.read_bytes() == b'original'


def test_mid_packaging_change_cannot_produce_a_false_complete_bundle(tmp_path, monkeypatch):
    output = tmp_path / 'changed bundle'
    original = replication._write
    def changed(path, data, cancel):
        original(path, data, cancel)
        if path == output / 'SHA256SUMS':
            (output / 'request.json').write_bytes((output / 'request.json').read_bytes() + b' ')
    monkeypatch.setattr(replication, '_write', changed)
    with pytest.raises(ValueError, match='changed during packaging'):
        replication.prepare(REFERENCE, output)
    assert (output / 'INCOMPLETE.json').exists()
    # The ZIP may remain as partial evidence. It does not authorize success.
    with zipfile.ZipFile(output / 'replication-readiness.zip') as archive:
        for line in archive.read('SHA256SUMS').decode().splitlines():
            digest, name = line.split('  ', 1)
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest


def test_precancelled_preparation_never_creates_output(tmp_path):
    cancel = threading.Event()
    cancel.set()
    output = tmp_path / 'never created'
    with pytest.raises(KeyboardInterrupt):
        replication.prepare(REFERENCE, output, cancel_event=cancel)
    assert not output.exists()


@pytest.mark.parametrize('error', [KeyboardInterrupt('cancel'), SystemExit(19)], ids=['cancel', 'system-exit'])
def test_interruption_preserves_incomplete_marker_and_control_flow(tmp_path, monkeypatch, error):
    write = replication._write
    def stopped(path, value, cancel):
        if path.name == 'request.json': raise error
        return write(path, value, cancel)
    monkeypatch.setattr(replication, '_write', stopped)
    output = tmp_path / 'partial'
    with pytest.raises(type(error)) as caught:
        replication.prepare(REFERENCE, output)
    assert caught.value is error and (output / 'INCOMPLETE.json').exists()
    assert not (output / 'replication-readiness.zip').exists()


def test_output_inside_source_is_refused_before_writing(monkeypatch):
    output = Path(replication.__file__).parent / 'never-created-replication'
    with pytest.raises(ValueError, match='separate'):
        replication.prepare(REFERENCE, output)
    assert not output.exists()


def test_cli_blocked_assessment_is_nonzero_and_contains_no_fake_statistics(capsys):
    assert replication.main(['assess', '--reference', str(REFERENCE)]) == 2
    value = json.loads(capsys.readouterr().out)
    assert value['comparison'] is None and value['independent_replication_verified'] is False


def test_cli_failures_are_sanitized(monkeypatch, capsys):
    def fail(*a, **k): raise ValueError('/private/credentials=not-public')
    monkeypatch.setattr(replication, 'prepare', fail)
    assert replication.main(['prepare', '--reference', str(REFERENCE), '--output', '/not-created']) == 1
    message = capsys.readouterr().err
    assert 'credentials' not in message and 'ValueError' in message


def test_static_provenance_cli_records_missing_evidence_without_launches(tmp_path, monkeypatch, capsys):
    manifest = {'schema_version': 1, 'kind': 'firmavex_replication_tool_files',
                'tools': {role: {'selected_path': None, 'native_binary_path': None, 'package_receipt_path': None}
                          for role in replication.provenance.ROLES}}
    path = tmp_path / 'operator tool declaration.json'
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Static provenance launched a process'))
    assert replication.main(['provenance', '--tools', str(path)]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result['replication_executed'] is False and result['independent_host_verified'] is False
    assert result['tool_inventory']['state'] == 'incomplete'
    assert result['host_review']['attestation_recorded'] is False
    assert all(item['version'] == 'not_observed' for item in result['tool_inventory']['tools'].values())


@pytest.mark.parametrize('original,cleanup,expected', [
    (KeyboardInterrupt('initial cancel'), OSError('close failed'), KeyboardInterrupt),
    (ValueError('write failed'), KeyboardInterrupt('cleanup cancel'), KeyboardInterrupt),
], ids=['original-control-flow', 'cleanup-control-flow'])
def test_zip_cleanup_preserves_control_flow(tmp_path, monkeypatch, original, cleanup, expected):
    class BrokenWriter:
        def writestr(self, *a, **k): raise original
        def close(self): raise cleanup
    monkeypatch.setattr(replication.zipfile, 'ZipFile', lambda *a, **k: BrokenWriter())
    output = tmp_path / 'interrupted writer'
    with pytest.raises(expected) as caught:
        replication.prepare(REFERENCE, output)
    assert caught.value is (original if not isinstance(original, Exception) else cleanup)
    assert (output / 'INCOMPLETE.json').exists()


def test_source_check_non_linux_does_not_probe(monkeypatch):
    monkeypatch.setattr(replication.sys, 'platform', 'win32')
    monkeypatch.setattr(replication.benchmark, '_git_executable', lambda: pytest.fail('Unsupported check launched Git'))
    with pytest.raises(ValueError, match='requires Linux'):
        replication.source_check('/unused', REFERENCE)


@pytest.mark.skipif(sys.platform != 'linux', reason='Frozen engine source check is Linux-only')
@pytest.mark.parametrize('revision,dirty,expected', [
    (replication.SOURCE, False, 'ready'), ('a' * 40, False, 'blocked'),
    (replication.SOURCE, True, 'blocked'),
], ids=['synthetic-frozen', 'synthetic-other-revision', 'synthetic-dirty'])
def test_source_check_binds_revision_clean_status_and_source_hashes(tmp_path, monkeypatch, revision, dirty, expected):
    ref = replication.reference(REFERENCE)
    monkeypatch.setattr(replication.benchmark, '_git_executable', lambda: '/usr/bin/git')
    def record(path, **kwargs):
        return ref['context']['source']['selected_source_files'][Path(path).relative_to(tmp_path).as_posix()]
    monkeypatch.setattr(replication.provenance, 'file_record', record)
    calls = []
    def run(args, **kwargs):
        calls.append((args, kwargs))
        assert kwargs['stdin'] is subprocess.DEVNULL and kwargs['timeout'] == 20
        assert '--no-optional-locks' in args and 'protocol.allow=never' in args
        if '--show-toplevel' in args: output = str(tmp_path).encode()
        elif 'rev-parse' in args: output = revision.encode()
        else:
            assert ':!evidence' in args and ':!evidence/**' in args
            output = b' M synthetic.py\x00' if dirty else b''
        return subprocess.CompletedProcess(args, 0, stdout=output, stderr=b'')
    monkeypatch.setattr(subprocess, 'run', run)
    result = replication.source_check(tmp_path, REFERENCE)
    assert result['state'] == expected and result['observed_revision'] == revision
    assert str(tmp_path) not in json.dumps(result)
    assert all('shell' not in kwargs for _, kwargs in calls)


@pytest.fixture
def synthetic_archive_boundaries(tmp_path, monkeypatch):
    """Pure orchestration fixtures; no files or new execution evidence created."""
    ref = replication.reference(REFERENCE)
    original = {'root': tmp_path / 'synthetic-original', 'identity': {'sha256': '1' * 64},
                'protocol': ref['protocol'], 'context': ref['context'], 'result': ref['result']}
    candidate = deepcopy(original)
    candidate['root'] = tmp_path / 'synthetic-candidate'
    candidate['identity'] = {'sha256': '2' * 64}
    candidate['result'] = deepcopy(ref['result'])
    for row in candidate['result']['rounds']:
        row['wall_ns'] *= 2
        for event in row['commands']: event['elapsed_ns'] *= 2
        for case in row['cases']:
            case['execute_command_wall_ns'] *= 2
            case['recorded_lifecycle_seconds'] *= 2
    candidate['result']['summary'] = replication.benchmark_records.validate_rounds(candidate['result']['rounds'])
    calls, checked = [], []
    def archive(path, cancel):
        calls.append(path)
        return original if path == 'original' else candidate
    monkeypatch.setattr(replication, '_archive', archive)
    monkeypatch.setattr(replication, '_unchanged', lambda value, cancel: checked.append(value['root']))
    inventory = {'state': 'observed', 'tools': {}}
    for role, index, key in [('qemu_arm', 0, 'qemu'), ('gdb_arm', 0, 'gdb'),
                             ('qemu_rv32', 2, 'qemu'), ('gdb_rv32', 2, 'gdb'),
                             ('iverilog', 4, 'compiler'), ('vvp', 4, 'simulator')]:
        selected = candidate['result']['rounds'][0]['cases'][index]['tools'][key]
        inventory['tools'][role] = {
            'selected': {k: selected[k] for k in ('sha256', 'size_bytes')},
            'native_binary': {'format': {'machine': 62, 'class_bits': 64}}}
    monkeypatch.setattr(replication.provenance, 'tool_inventory', lambda *a, **k: inventory)
    monkeypatch.setattr(replication.provenance, 'host_review', lambda *a, **k: {
        'attestation_recorded': True, 'physical_independence_verified': False})
    return original, candidate, inventory, calls, checked


def test_synthetic_orchestration_never_promotes_review_to_verified_independence(synthetic_archive_boundaries):
    original, candidate, inventory, calls, checked = synthetic_archive_boundaries
    result = replication.assess(REFERENCE, original_archive='original', candidate_archive='candidate',
                                tool_files='synthetic-tools', review='synthetic-review')
    assert result['comparison_state'] == 'descriptive_operator_attested_records'
    assert result['independent_replication_verified'] is False
    assert result['independence'] == 'operator_attested_not_independently_authenticated'
    assert result['comparison']['paired_repetitions'] is False
    assert result['comparison']['cases'][0]['execute_command_wall_seconds']['candidate_to_reference_median_duration_ratio'] == 2
    assert calls == ['original', 'candidate'] and checked == [original['root'], candidate['root']]


@pytest.mark.parametrize('defect,reason', [
    ('revision', 'frozen_source_mismatch'), ('duplicate', 'duplicate_archive_identity'),
    ('repacked-duplicate', 'duplicate_archive_identity'),
    ('selected-identity', 'selected_tool_archive_identity_mismatch'),
    ('wrong-native-machine', 'native_binary_host_architecture_mismatch'),
    ('missing-tools', 'tool_binary_provenance_missing'), ('missing-review', 'host_review_missing'),
], ids=['source', 'duplicate', 'repacked', 'selected-identity', 'native-architecture', 'tools', 'review'])
def test_synthetic_ineligible_records_never_reach_comparison(synthetic_archive_boundaries, monkeypatch, defect, reason):
    original, candidate, inventory, calls, checked = synthetic_archive_boundaries
    if defect == 'revision': candidate['context']['source']['git']['revision'] = 'f' * 40
    if defect == 'duplicate': candidate['identity'] = original['identity']
    if defect == 'repacked-duplicate': candidate['result'] = deepcopy(original['result'])
    if defect == 'selected-identity': inventory['tools']['qemu_arm']['selected']['sha256'] = 'f' * 64
    if defect == 'wrong-native-machine': inventory['tools']['qemu_arm']['native_binary']['format']['machine'] = 243
    monkeypatch.setattr(replication.statistics, 'compare_rounds', lambda *a, **k: pytest.fail('Ineligible records compared'))
    result = replication.assess(REFERENCE, original_archive='original', candidate_archive='candidate',
                                tool_files=None if defect == 'missing-tools' else 'synthetic-tools',
                                review=None if defect == 'missing-review' else 'synthetic-review')
    assert reason in result['blocking_reasons'] and result['comparison'] is None
    assert result['independent_replication_verified'] is False


def test_verifier_failure_cannot_be_reclassified_as_a_complete_candidate(monkeypatch):
    original = ValueError('Synthetic strict verifier refusal')
    def refused(*a, **k): raise original
    monkeypatch.setattr(replication, '_archive', refused)
    with pytest.raises(ValueError) as caught:
        replication.assess(REFERENCE, candidate_archive='synthetic')
    assert caught.value is original

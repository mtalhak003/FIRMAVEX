"""Synthetic control/consistency regressions; real demos have separate tests."""
import hashlib
import json
from pathlib import Path
import threading

import pytest

from firmavex.product import offline_demo as demo
from firmavex.product.errors import ProductError


def fake_probe(command, payload, **kwargs):
    """Readiness metadata only. No synthetic observation is labelled real."""
    assert command == 'backend_check'
    if payload['profile'] == 'cortex-m3-mps2':
        return {'success': True, 'tools': {'unit_test_only': True}}
    return {'status': 'tools_available', 'cleanup_verified': True,
            'tools': {'unit_test_only': True}}


def test_plan_is_fixed_and_returns_independent_records():
    first = demo.plan()
    assert len(first['cases']) == 6
    assert first['maximum_arm_evaluator_attempts'] == 2
    assert first['automatic_retries'] is False and first['research_campaign'] is False
    assert [(r['id'], r['values']) for r in first['cases']] == [
        ('arm-positive', [2, 1]), ('arm-negative', [2, 0]),
        ('rv32-positive', [2, 1]), ('rv32-negative', [2, 0]),
        ('hdl-pass', []), ('hdl-invalid', [])]
    first['cases'][0]['values'][0] = 999
    assert demo.plan()['cases'][0]['values'] == [2, 1]


def test_pinned_package_samples_are_available_without_compilers_or_qt():
    samples = demo._sample_bytes()
    assert set(samples) == set(demo.SAMPLES)
    assert all(hashlib.sha256(data).hexdigest() == demo.SAMPLES[name][1]
               for name, data in samples.items())
    assert b'FIRMAVEX_TEST_RESULT=' not in samples['hdl-invalid']
    assert b'waveform.vcd' in samples['hdl-invalid']


def test_preflight_runs_only_existing_readiness_commands(monkeypatch):
    calls = []
    def probe(command, payload, **kwargs):
        calls.append((command, payload))
        return fake_probe(command, payload, **kwargs)
    monkeypatch.setattr(demo, '_invoke', probe)
    monkeypatch.setattr(demo.sys, 'platform', 'linux')
    result = demo.preflight()
    assert result['status'] == 'ready'
    assert calls == [('backend_check', {'profile': profile}) for profile in demo.PROFILES]
    assert result['firmware_dispatched'] is result['software_installed'] is result['network_requested'] is False
    assert result['compiler_required'] is False


@pytest.mark.parametrize('failed', demo.PROFILES)
def test_missing_runtime_is_blocked_and_diagnostics_do_not_echo_private_errors(monkeypatch, tmp_path, failed):
    secret = 'private/token=do-not-echo /private/home/credential'
    def probe(command, payload, **kwargs):
        if payload['profile'] == failed:
            raise ProductError('missing_dependency', secret)
        return fake_probe(command, payload, **kwargs)
    monkeypatch.setattr(demo, '_invoke', probe)
    monkeypatch.setattr(demo.sys, 'platform', 'linux')
    result = demo.preflight()
    assert result['status'] == 'blocked'
    assert secret not in json.dumps(result)
    assert result['profiles'][failed]['ready'] is False
    output = tmp_path / 'not-created'
    with pytest.raises(ProductError) as caught:
        demo.run(output)
    assert caught.value.category == 'missing_dependency'
    assert not output.exists()


@pytest.mark.parametrize('system', ['win32', 'darwin'])
def test_unsupported_execution_host_does_not_probe_or_create_output(monkeypatch, tmp_path, system):
    monkeypatch.setattr(demo.sys, 'platform', system)
    monkeypatch.setattr(demo, '_invoke', lambda *a, **kw: pytest.fail('Unsupported host executed a probe'))
    assert demo.preflight()['status'] == 'blocked'
    with pytest.raises(ProductError):
        demo.run(tmp_path / 'not-created')
    assert not (tmp_path / 'not-created').exists()


@pytest.mark.parametrize('suffix', ['evidence/windows-sandbox', 'evidence//windows-sandbox',
                                  'evidence/./windows-sandbox'],
                         ids=['direct', 'duplicate-slash', 'dot-alias'])
def test_protected_lexical_locations_are_rejected_before_access(monkeypatch, suffix):
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **kw: pytest.fail('Protected path reached filesystem checks'))
    with pytest.raises(ValueError, match='Protected'):
        demo._root('/synthetic/developer/' + suffix, exists=False)


def test_home_expansion_does_not_bypass_protected_location_guard(monkeypatch):
    monkeypatch.setenv('HOME', '/synthetic/evidence/./windows-sandbox')
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **kw: pytest.fail('Protected home reached filesystem checks'))
    with pytest.raises(ValueError, match='Protected'):
        demo._root('~/demo', exists=False)


@pytest.mark.parametrize('path', ['', 'x\\y', '../escape', 3, True],
                         ids=['empty', 'backslash', 'parent', 'integer', 'boolean'])
def test_unsafe_output_never_reaches_preflight(monkeypatch, path):
    monkeypatch.setattr(demo, 'preflight', lambda **kw: pytest.fail('Unsafe output reached probes'))
    with pytest.raises((ValueError, ProductError)):
        demo.run(path)


def test_output_inside_application_code_is_rejected_before_probes(monkeypatch):
    monkeypatch.setattr(demo, 'preflight', lambda **kw: pytest.fail('Source output reached probes'))
    with pytest.raises(ValueError, match='outside'):
        demo.run(Path(demo.__file__).parent / 'forbidden-output')


def test_existing_output_is_not_overwritten_or_probed(tmp_path, monkeypatch):
    sentinel = tmp_path / 'keep'
    sentinel.write_bytes(b'original')
    monkeypatch.setattr(demo, 'preflight', lambda **kw: pytest.fail('Existing output reached probes'))
    with pytest.raises(ProductError) as caught:
        demo.run(tmp_path)
    assert caught.value.category == 'output_exists'
    assert sentinel.read_bytes() == b'original'


def test_symlink_output_is_refused_before_probes(tmp_path, monkeypatch):
    output = tmp_path / 'alias'
    try:
        output.symlink_to(tmp_path / 'not-created', target_is_directory=True)
    except OSError as exc:
        pytest.skip('Symlink creation unavailable: ' + str(exc))
    monkeypatch.setattr(demo, 'preflight', lambda **kw: pytest.fail('Linked output reached probes'))
    with pytest.raises(ValueError):
        demo.run(output)


def test_precancel_never_probes_or_creates_output(tmp_path, monkeypatch):
    cancel = threading.Event(); cancel.set()
    monkeypatch.setattr(demo, 'preflight', lambda **kw: pytest.fail('Cancelled output reached probes'))
    with pytest.raises(KeyboardInterrupt):
        demo.run(tmp_path / 'not-created', cancel_event=cancel)
    assert not (tmp_path / 'not-created').exists()


@pytest.mark.parametrize('exception', [KeyboardInterrupt('unit cancellation'), SystemExit(23), GeneratorExit()],
                         ids=['keyboard', 'exit', 'generator'])
def test_control_flow_after_output_creation_retains_partial_marker_and_propagates(tmp_path, monkeypatch, exception):
    monkeypatch.setattr(demo, 'preflight', lambda **kw: {'status': 'ready'})
    def interrupt(*a, **kw): raise exception
    monkeypatch.setattr(demo, '_invoke', interrupt)
    output = tmp_path / 'partial'
    with pytest.raises(type(exception)) as caught:
        demo.run(output)
    assert caught.value is exception
    assert (output / demo._INCOMPLETE).is_file()
    assert json.loads((output / 'FAILED.json').read_text())['status'] == 'cancelled'
    assert not (output / 'inventory.json').exists()
    with pytest.raises((ValueError, FileNotFoundError)):
        demo.verify(output)


@pytest.mark.parametrize('original,persistence,expected', [
    (ValueError('ordinary'), KeyboardInterrupt('persistence cancellation'), KeyboardInterrupt),
    (ValueError('ordinary'), SystemExit(31), SystemExit),
    (KeyboardInterrupt('original cancellation'), ValueError('persistence'), KeyboardInterrupt),
    (SystemExit(11), KeyboardInterrupt('later cancellation'), SystemExit),
], ids=['failure-then-keyboard', 'failure-then-exit', 'keyboard-then-failure', 'exit-then-keyboard'])
def test_failure_persistence_never_swallows_control_flow(tmp_path, monkeypatch, original, persistence, expected):
    monkeypatch.setattr(demo, 'preflight', lambda **kw: {'status': 'ready'})
    def fail(*a, **kw): raise original
    monkeypatch.setattr(demo, '_invoke', fail)
    write = demo._write
    def blocked(path, value):
        if path.name == 'FAILED.json': raise persistence
        return write(path, value)
    monkeypatch.setattr(demo, '_write', blocked)
    output = tmp_path / 'partial'
    with pytest.raises(expected) as caught:
        demo.run(output)
    assert caught.value is (persistence if isinstance(original, Exception) else original)
    assert (output / demo._INCOMPLETE).is_file()
    assert not (output / 'summary.json').exists()


def test_scan_records_relative_hashes_and_rejects_new_or_unsafe_entries(tmp_path):
    (tmp_path / 'plan.json').write_bytes(b'{}')
    captured = demo._scan(tmp_path)
    assert captured == {'directories': [], 'files': {'plan.json': {
        'sha256': hashlib.sha256(b'{}').hexdigest(), 'size_bytes': 2}}}
    (tmp_path / 'unexpected').write_bytes(b'not admitted')
    with pytest.raises(ValueError, match='Unexpected'):
        demo._scan(tmp_path)


@pytest.mark.parametrize('kind', ['symlink', 'hardlink', 'fifo'])
def test_scan_refuses_special_or_linked_files_without_reading(tmp_path, kind):
    import os
    outside = tmp_path / 'outside'; outside.write_bytes(b'unchanged outside bytes')
    output = tmp_path / 'output'; output.mkdir()
    path = output / 'plan.json'
    try:
        if kind == 'symlink': path.symlink_to(outside)
        elif kind == 'hardlink': os.link(outside, path)
        else: os.mkfifo(path)
    except (AttributeError, OSError) as exc:
        pytest.skip('Native special/link creation unavailable: ' + str(exc))
    with pytest.raises(ValueError): demo._scan(output)
    assert outside.read_bytes() == b'unchanged outside bytes'


def test_scan_enforces_aggregate_bytes_and_count_limits(tmp_path, monkeypatch):
    (tmp_path / 'plan.json').write_bytes(b'1234')
    monkeypatch.setattr(demo, 'MAX_BYTES', 3)
    with pytest.raises(ValueError, match='byte limit'):
        demo._scan(tmp_path)
    monkeypatch.setattr(demo, 'MAX_BYTES', 10)
    monkeypatch.setattr(demo, 'MAX_FILES', 1)
    (tmp_path / 'summary.json').write_bytes(b'{}')
    with pytest.raises(ValueError, match='count limit'):
        demo._scan(tmp_path)


def test_scan_detects_observable_directory_change_while_hashing(tmp_path, monkeypatch):
    (tmp_path / 'plan.json').write_bytes(b'{}')
    original = demo.read_bytes
    def changed(path, *args, **kwargs):
        data = original(path, *args, **kwargs)
        (tmp_path / 'summary.json').write_bytes(b'new file')
        return data
    monkeypatch.setattr(demo, 'read_bytes', changed)
    with pytest.raises(ValueError, match='changed'):
        demo._scan(tmp_path)


@pytest.mark.parametrize('record', [None, [], {}, {'schema_version': True},
    {'schema_version': 1, 'kind': 'firmavex_offline_demo_inventory', 'files': [], 'directories': []}],
    ids=['none', 'list', 'empty', 'boolean-version', 'bad-files'])
def test_malformed_inventory_fails_without_probes(tmp_path, monkeypatch, record):
    (tmp_path / 'inventory.json').write_text(json.dumps(record))
    monkeypatch.setattr(demo, 'Supervisor', lambda *a: pytest.fail('Verifier launched worker'))
    with pytest.raises(ValueError): demo.verify(tmp_path)


def test_public_verify_refuses_incomplete_marker_even_with_inventory(tmp_path):
    demo._write(tmp_path / demo._INCOMPLETE, {'status': 'incomplete'})
    demo._write(tmp_path / 'inventory.json', {'schema_version': 1, 'kind': 'firmavex_offline_demo_inventory',
                                           'files': {}, 'directories': []})
    with pytest.raises(ValueError, match='Unexpected'):
        demo.verify(tmp_path)


def test_expired_worker_deadline_never_constructs_supervisor(monkeypatch):
    monkeypatch.setattr(demo, 'Supervisor', lambda *a: pytest.fail('Expired deadline started worker'))
    with pytest.raises(ValueError, match='deadline'):
        demo._invoke('doctor', {}, cancel=threading.Event(), deadline=-1)


def test_cli_help_and_verification_failure_never_probe(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(demo, 'Supervisor', lambda *a: pytest.fail('Help/verify launched worker'))
    with pytest.raises(SystemExit) as caught: demo.main(['--help'])
    assert caught.value.code == 0
    assert 'preflight' in capsys.readouterr().out
    assert demo.main(['verify', str(tmp_path)]) == 1
    assert json.loads(capsys.readouterr().out)['status'] == 'failed'


@pytest.mark.parametrize('failed,packages', [
    ((), ''),
    ((0,), 'qemu-system-arm gdb-multiarch'),
    ((1,), 'qemu-system-misc gdb-multiarch'),
    ((2,), 'iverilog'),
    ((0, 1, 2), 'qemu-system-arm gdb-multiarch qemu-system-misc iverilog'),
])
def test_summary_probes_only_and_names_relevant_ubuntu_packages(monkeypatch, capsys, failed, packages):
    calls = []

    def check(command, payload, **kwargs):
        calls.append((command, payload['profile']))
        if demo.PROFILES.index(payload['profile']) in failed:
            raise ValueError('/private/error/path')
        return fake_probe(command, payload, **kwargs)

    monkeypatch.setattr(demo.sys, 'platform', 'linux')
    monkeypatch.setattr(demo, '_invoke', check)
    assert demo.main(['preflight', '--summary']) == int(bool(failed))
    summary = capsys.readouterr().out
    assert calls == [('backend_check', name) for name in demo.PROFILES]
    assert summary.count('— ready') == 3 - len(failed)
    assert 'No firmware or testbench was run' in summary and '/private/' not in summary
    if failed:
        assert ('sudo apt install ' + packages + '\n') in summary
        assert 'Guide to your first test' not in summary
    else:
        assert 'Guide to your first test' in summary and 'sudo' not in summary


def test_summary_does_not_offer_linux_packages_on_other_hosts(monkeypatch, capsys):
    monkeypatch.setattr(demo.sys, 'platform', 'darwin')
    monkeypatch.setattr(demo, '_invoke', lambda *a, **kw: pytest.fail('Probe attempted'))
    assert demo.main(['preflight', '--summary']) == 1
    message = capsys.readouterr().out
    assert 'requires Linux' in message and 'sudo' not in message


def test_run_summary_explains_expected_results_only_after_sealing(monkeypatch, capsys):
    def run(output, *, event_callback):
        assert output == 'examples'
        for number, (name, *_) in enumerate(demo.CASES, 1):
            event_callback({'phase': 'case_complete', 'case': name, 'completed_cases': number})
            text = capsys.readouterr().out
            assert f'{number}/6 checked {name}' in text and 'matched' not in text
        return {'status': 'completed', 'completed_cases': 6, 'output': '/private/results'}

    monkeypatch.setattr(demo, 'run', run)
    assert demo.main(['run', '--summary', '--output', 'examples']) == 0
    text = capsys.readouterr().out
    assert 'All 6 examples matched' in text and 'intentional' in text
    assert 'hardware safety' in text and '/private' not in text


@pytest.mark.parametrize('failure,code,expected', [
    (ProductError('output_exists', '/private/path'), 1, 'already exists'),
    (ProductError('missing_dependency', '/private/path'), 1, 'preflight --summary'),
    (ValueError('/private/path'), 1, 'partial output'),
    (KeyboardInterrupt(), 130, 'Cancelled'),
])
def test_run_summary_keeps_partial_results_distinct(monkeypatch, capsys, failure, code, expected):
    def run(output, *, event_callback):
        if isinstance(failure, ValueError):
            event_callback({'phase': 'case_complete', 'case': 'hdl-invalid', 'completed_cases': 6})
        raise failure

    monkeypatch.setattr(demo, 'run', run)
    assert demo.main(['run', '--summary', '--output', 'examples']) == code
    text = capsys.readouterr().out
    assert expected in text and '/private' not in text and 'matched' not in text


def test_verify_summary_is_read_only_and_default_output_remains_json(monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(demo, 'Supervisor', lambda *a: pytest.fail('Unexpected worker'))
    assert demo.main(['verify', '--summary', str(tmp_path)]) == 1
    failure = capsys.readouterr().out
    assert 'Could not verify' in failure and str(tmp_path) not in failure
    receipt = {'status': 'verified', 'files_checked': 117, 'completed_cases': 6}
    monkeypatch.setattr(demo, 'verify', lambda path: receipt)
    assert demo.main(['verify', '--summary', 'examples']) == 0
    text = capsys.readouterr().out
    assert '117 saved files' in text and 'No firmware or testbench was run' in text
    assert 'cannot authenticate' in text
    assert demo.main(['verify', 'examples']) == 0
    assert json.loads(capsys.readouterr().out) == receipt

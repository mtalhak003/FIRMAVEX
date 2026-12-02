"""Schema fixtures and saved-record consistency; tests never prove execution."""
from copy import deepcopy
from dataclasses import asdict
import json

import pytest

from firmavex.product import benchmark_records as records


def tool(letter='a', version='unit-test-version'):
    return {'sha256': letter * 64, 'size_bytes': 123, 'version': version}


def rounds():
    result = []
    for repetition in (1, 2, 3):
        commands = [{'command': command, 'case': None, 'phase': 'prepare',
                     'elapsed_ns': 1000000000, 'outcome': 'returned'}
                    for command in ('prepare_example', 'backend_prepare', 'backend_prepare')]
        cases = []
        for name, sample, _, expected in records.demo.CASES:
            for phase, command in [('execute', 'observe' if sample == 'arm' else 'backend_execute'),
                                   ('inspect', 'inspect' if sample == 'arm' else 'backend_inspect'),
                                   ('export', 'export' if sample == 'arm' else 'backend_export')]:
                commands.append({'command': command, 'case': name, 'phase': phase,
                                 'elapsed_ns': 1000000000, 'outcome': 'returned'})
            roles = ('qemu', 'gdb') if sample in {'arm', 'rv32'} else ('compiler', 'simulator')
            cases.append({'id': name, 'status': expected,
                          'measurement_mode': 'real_firmware' if sample in {'arm', 'rv32'} else 'real_simulation',
                          'recorded_lifecycle_seconds': 0.25 * repetition,
                          'execute_command_wall_ns': 1000000000,
                          'tools': {role: tool() for role in roles}})
        result.append({'repetition': repetition, 'directory': f'rounds/round-{repetition:03d}',
                       'wall_ns': 25000000000,
                       'started_at_utc': f'2026-12-02T00:{repetition * 10:02d}:00Z',
                       'finished_at_utc': f'2026-12-02T00:{repetition * 10:02d}:25Z',
                       'resources': {'driver_user_seconds': 0.1, 'driver_system_seconds': 0.1,
                                     'reaped_children_user_seconds': 1.0, 'reaped_children_system_seconds': 0.5,
                                     'peak_memory_bytes': None},
                       'commands': commands, 'cases': cases})
    return result


def test_plan_is_independent_and_freezes_current_execution_settings(monkeypatch):
    from firmavex.product import example
    from firmavex.backends.api import Limits
    first = records.plan()
    assert first['id'] == 'trusted_cross_backend_v1' and first['schema_version'] == 1
    assert first['repetitions'] == 3 and first['warmup'] == 0
    assert first['automatic_retries'] is first['research_campaign'] is False
    assert [case['id'] for case in first['demo_plan']['cases']] == [
        'arm-positive', 'arm-negative', 'rv32-positive', 'rv32-negative', 'hdl-pass', 'hdl-invalid']
    assert first['execution_settings']['arm_example_configuration'] == example.example_configuration()
    assert first['execution_settings']['backend_limits'] == asdict(Limits())
    monkeypatch.setattr(example, 'example_configuration', lambda: {'drift': True})
    first['execution_settings']['backend_limits']['memory_bytes'] = 1
    assert records.plan()['execution_settings']['backend_limits']['memory_bytes'] == 2147483648
    assert 'drift' not in records.plan()['execution_settings']['arm_example_configuration']


def test_valid_summary_is_deterministic_preserves_input_and_expected_invalid_hdl():
    source = rounds()
    before = deepcopy(source)
    first = records.validate_rounds(source)
    assert source == before and first == records.validate_rounds(deepcopy(source))
    assert first['completed_rounds'] == 3 and first['completed_cases'] == 18
    assert first['round_wall_seconds']['sample_count'] == 3
    assert first['cases'][0]['recorded_lifecycle_seconds'] == {
        'sample_count': 3, 'minimum': 0.25, 'median': 0.5, 'mean': 0.5,
        'maximum': 0.75, 'p95_nearest_rank': 0.75, 'sample_stdev': 0.25}
    assert first['cases'][-1]['status'] == 'invalid_output'
    assert first['cases'][-1]['measurement_mode'] == 'real_simulation'
    assert all(case['slow_repetitions'] == [] for case in first['cases'])
    json.dumps(first, allow_nan=False)


@pytest.mark.parametrize('field', ['case', 'timeout', 'retries', 'sample'], ids=str)
def test_future_demo_contract_drift_cannot_silently_change_protocol_v1(monkeypatch, field):
    changed = records.demo.plan()
    if field == 'case': changed['cases'][0]['values'] = [0, 0]
    elif field == 'timeout': changed['timeout_seconds'] += 1
    elif field == 'retries': changed['automatic_retries'] = True
    else: changed['samples']['arm']['sha256'] = '0' * 64
    monkeypatch.setattr(records.demo, 'plan', lambda: changed)
    with pytest.raises(ValueError, match='frozen benchmark protocol'):
        records.plan()


def test_single_round_validation_can_reject_before_next_repetition():
    for source in rounds():
        assert records.validate_round(source) == {'repetition': source['repetition'], 'completed_cases': 6}
    source = rounds()[0]
    source['cases'].pop()
    with pytest.raises(ValueError, match='Incomplete'):
        records.validate_round(source)


def test_outlier_is_retained_flagged_and_included_in_all_summary_statistics():
    source = rounds()
    source[2]['commands'][3]['elapsed_ns'] = 20000000000
    source[2]['cases'][0]['execute_command_wall_ns'] = 20000000000
    source[2]['wall_ns'] = 65000000000
    summary = records.validate_rounds(source)
    stats = summary['cases'][0]['execute_command_wall_seconds']
    assert summary['cases'][0]['slow_repetitions'] == [3]
    assert stats['sample_count'] == 3 and stats['median'] == 1 and stats['maximum'] == 20
    assert stats['mean'] == pytest.approx(22 / 3)
    assert stats['p95_nearest_rank'] == 20
    assert len(source[2]['cases']) == 6 and source[2]['cases'][0]['execute_command_wall_ns'] == 20000000000


@pytest.mark.parametrize('mutation', [
    'missing-round', 'extra-round', 'duplicate-round', 'reordered-round', 'missing-case',
    'duplicate-case', 'wrong-status', 'wrong-mode', 'unexpected-round-state',
    'command-missing', 'command-extra', 'command-reordered', 'command-failed',
    'case-command-disagrees', 'command-exceeds-wall', 'lifecycle-exceeds-command',
    'wrong-directory', 'round-bool', 'backwards-utc', 'non-utc', 'overlapping-utc',
], ids=str)
def test_malformed_incomplete_or_contradictory_records_fail_closed(mutation):
    source = rounds()
    first = source[0]
    if mutation == 'missing-round': source.pop()
    elif mutation == 'extra-round': source.append(deepcopy(first))
    elif mutation == 'duplicate-round': source[1] = deepcopy(first)
    elif mutation == 'reordered-round': source.reverse()
    elif mutation == 'missing-case': first['cases'].pop()
    elif mutation == 'duplicate-case': first['cases'][1] = deepcopy(first['cases'][0])
    elif mutation == 'wrong-status': first['cases'][-1]['status'] = 'passed'
    elif mutation == 'wrong-mode': first['cases'][0]['measurement_mode'] = 'synthetic_test'
    elif mutation == 'unexpected-round-state': first['status'] = 'completed'
    elif mutation == 'command-missing': first['commands'].pop()
    elif mutation == 'command-extra': first['commands'].append(deepcopy(first['commands'][-1]))
    elif mutation == 'command-reordered': first['commands'][3:5] = reversed(first['commands'][3:5])
    elif mutation == 'command-failed': first['commands'][3]['outcome'] = 'failed'
    elif mutation == 'case-command-disagrees': first['cases'][0]['execute_command_wall_ns'] += 1
    elif mutation == 'command-exceeds-wall': first['wall_ns'] = 20000000000
    elif mutation == 'lifecycle-exceeds-command': first['cases'][0]['recorded_lifecycle_seconds'] = 1.002
    elif mutation == 'wrong-directory': first['directory'] = '../other'
    elif mutation == 'round-bool': first['repetition'] = True
    elif mutation == 'backwards-utc': first['finished_at_utc'] = '2026-12-02T00:00:00Z'
    elif mutation == 'non-utc': first['started_at_utc'] = '2026-12-02T00:10:00+05:00'
    elif mutation == 'overlapping-utc': source[1]['started_at_utc'] = first['started_at_utc']
    with pytest.raises(ValueError): records.validate_rounds(source)


@pytest.mark.parametrize('value', [True, -1, float('nan'), float('inf'), '1', None, 10**400],
                         ids=['bool', 'negative', 'nan', 'inf', 'string', 'missing', 'overflow'])
@pytest.mark.parametrize('field', ['wall_ns', 'command_ns', 'case_ns', 'lifecycle'])
def test_invalid_numeric_measurements_are_rejected(value, field):
    source = rounds()
    if field == 'wall_ns': source[0]['wall_ns'] = value
    elif field == 'command_ns': source[0]['commands'][0]['elapsed_ns'] = value
    elif field == 'case_ns': source[0]['cases'][0]['execute_command_wall_ns'] = value
    else: source[0]['cases'][0]['recorded_lifecycle_seconds'] = value
    with pytest.raises(ValueError): records.validate_rounds(source)


@pytest.mark.parametrize('mutation', ['version', 'digest', 'size', 'missing-role', 'extra-role'])
def test_tool_version_and_identity_drift_within_or_across_rounds_is_rejected(mutation):
    source = rounds()
    target = source[2]['cases'][1]['tools']
    if mutation == 'version': target['gdb']['version'] = 'different-version'
    elif mutation == 'digest': target['gdb']['sha256'] = 'b' * 64
    elif mutation == 'size': target['gdb']['size_bytes'] += 1
    elif mutation == 'missing-role': target.pop('gdb')
    else: target['unrelated'] = tool()
    with pytest.raises(ValueError): records.validate_rounds(source)


@pytest.mark.parametrize('value', [True, -1, float('nan'), float('inf'), 'unknown'],
                         ids=['bool', 'negative', 'nan', 'inf', 'string'])
def test_invalid_cpu_resource_metrics_are_rejected(value):
    source = rounds()
    source[0]['resources']['driver_user_seconds'] = value
    with pytest.raises(ValueError): records.validate_rounds(source)


def test_unmeasured_resources_remain_unknown_not_reconstructed():
    source = rounds()
    for record in source:
        record['resources'] = {key: None for key in record['resources']}
    assert records.validate_rounds(source)['completed_rounds'] == 3
    source[0]['resources']['peak_memory_bytes'] = 1024
    with pytest.raises(ValueError, match='unsupported resource'):
        records.validate_rounds(source)


@pytest.mark.parametrize('value', ['private/home/path', 'C:\\private\\tool', 'bad\nversion', 'x' * 513, None],
                         ids=['posix-path', 'windows-path', 'newline', 'oversized', 'missing'])
def test_tool_metadata_is_bounded_and_cannot_publish_paths(value):
    source = rounds()
    source[0]['cases'][0]['tools']['gdb']['version'] = value
    with pytest.raises(ValueError): records.validate_rounds(source)


def test_archived_version_and_identity_are_compared_before_private_paths_are_removed():
    identity = {'path': '/unit-only/private/tool', 'sha256': 'a' * 64, 'size_bytes': 123}
    observed = {role: {**identity, 'version': 'unit-version'} for role in ('qemu', 'gdb')}
    preflight = {'profiles': {records.demo.PROFILES[0]: {'tools': {'identities': deepcopy(observed)}}}}
    projected = records._tools(preflight, 'arm', observed)
    assert all(set(value) == {'version', 'sha256', 'size_bytes'} for value in projected.values())
    assert '/unit-only' not in json.dumps(projected)
    observed['gdb']['version'] = 'incorrect-attribution'
    with pytest.raises(ValueError, match='version or identity'):
        records._tools(preflight, 'arm', observed)
    observed['gdb']['version'] = 'unit-version'
    observed['gdb']['path'] = '/unit-only/different/tool'
    with pytest.raises(ValueError, match='version or identity'):
        records._tools(preflight, 'arm', observed)


@pytest.mark.parametrize('failure', [ValueError('Unsealed synthetic demo'), KeyboardInterrupt('unit interruption')],
                         ids=['unsealed', 'interrupted'])
def test_collect_requires_real_demo_verification_and_preserves_interruptions(tmp_path, monkeypatch, failure):
    # This fixture is intentionally not a real/complete archive. Its verifier
    # must reject it before any case can be collected or classified.
    root = tmp_path / 'incomplete synthetic archive'
    root.mkdir()
    (root / 'inventory.json').write_text('{}')
    def reject(*a, **kw): raise failure
    monkeypatch.setattr(records.demo, 'verify', reject)
    monkeypatch.setattr(records, 'read_json', lambda *a, **kw: pytest.fail('Unverified archive was read as a case'))
    with pytest.raises(type(failure)) as caught:
        records.collect_cases(root)
    assert caught.value is failure


def test_published_timing_excerpt_preserves_original_hashes_trace_and_summary():
    """Check saved-data consistency only; never substitute this for execution."""
    import hashlib
    import json
    from pathlib import Path
    from firmavex.product import benchmark

    root = Path(__file__).resolve().parents[2] / 'docs/product/benchmarks/batch53-linux-developer-host'
    identities = dict(line.split('  ', 1)[::-1] for line in (root / 'SHA256SUMS').read_text().splitlines())
    assert set(identities) == {'protocol.json', 'context-start.json', 'result.json', 'measurements.jsonl'}
    for name, digest in identities.items():
        raw = (root / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        assert not any(private in raw for private in (b'/workspace/', b'/tmp/', b'/home/', b'token='))
    encoded = benchmark._encoded
    assert encoded(json.loads((root / 'protocol.json').read_bytes())) == encoded(records.plan())
    context = json.loads((root / 'context-start.json').read_bytes())
    benchmark._context_record(context)
    assert context['source']['git']['revision'] == 'ce78176b236a6cb68d2fa2992b4da86d7ada3dc6'
    assert context['source']['git']['dirty_scoped'] is False
    result = json.loads((root / 'result.json').read_bytes())
    assert result['status'] == 'completed'
    assert encoded(result['summary']) == encoded(records.validate_rounds(result['rounds']))
    assert result['protocol_sha256'] == identities['protocol.json']
    trace = []
    for row in result['rounds']:
        trace.extend({'kind': 'command_timing', 'repetition': row['repetition'], 'record': event}
                     for event in row['commands'])
        trace.append({'kind': 'round_measurement', 'record': row})
    assert encoded([json.loads(line) for line in (root / 'measurements.jsonl').read_bytes().splitlines()]) == encoded(trace)
    assert not (root / 'inventory.json').exists()

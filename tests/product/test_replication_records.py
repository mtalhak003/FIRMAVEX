"""Synthetic declarations and timing fixtures; none proves real execution."""
from copy import deepcopy
import hashlib
import json
import math
import subprocess

import pytest

from firmavex.product import benchmark
from firmavex.product import replication_records as replication
from tests.product.test_benchmark_records import rounds


def context():
    empty = hashlib.sha256(b'').hexdigest()
    return {
        'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_context',
        'consistency': {'status': 'stable_observed', 'atomic': False},
        'source': {
            'application_version': 'synthetic-test', 'pyelftools_version': 'synthetic-test',
            'git': {'revision': replication.FROZEN_REVISION, 'dirty_scoped': False,
                    'status_sha256': empty, 'staged_diff_sha256': empty, 'unstaged_diff_sha256': empty,
                    'scope': 'Checkout excluding evidence/**; not a whole-filesystem snapshot.'},
            'selected_source_files': {name: {'sha256': 'a' * 64, 'size_bytes': 1}
                                      for name in benchmark._SOURCE_FILES},
        },
        'host': {
            'system': 'Linux', 'release': 'synthetic-kernel', 'architecture': 'synthetic-cpu',
            'python_version': '3.12.0', 'python_implementation': 'CPython',
            'logical_cpus': 2, 'affinity_cpus': 2, 'reported_cpu_model': 'synthetic-only',
            'hypervisor_flag': True, 'visible_cgroup_cpu_max': None,
            'visible_cgroup_memory_max': None, 'physical_cpu_identity_verified': False,
            'clock': {'implementation': 'synthetic-monotonic', 'resolution_seconds': 1e-9,
                      'monotonic': True, 'adjustable': False},
        },
    }


def samples(command=(1, 1, 4), lifecycle=(0.1, 0.2, 0.3)):
    values = rounds()
    for row, wall, inner in zip(values, command, lifecycle):
        row['cases'][0]['execute_command_wall_ns'] = int(wall * 1e9)
        row['cases'][0]['recorded_lifecycle_seconds'] = inner
        for event in row['commands']:
            if event['case'] == 'arm-positive' and event['phase'] == 'execute':
                event['elapsed_ns'] = int(wall * 1e9)
    return values


def test_exact_frozen_source_is_compatible_without_mutating_contexts():
    left, right = context(), context()
    before = deepcopy((left, right))
    assert replication.frozen_source(left, right) == {'compatible': True, 'source_reasons': []}
    assert (left, right) == before


@pytest.mark.parametrize('side', ['reference', 'candidate'])
def test_missing_git_context_cannot_establish_frozen_source(side):
    left, right = context(), context()
    (left if side == 'reference' else right)['source']['git'] = None
    assert replication.frozen_source(left, right) == {
        'compatible': False, 'source_reasons': [side + '_git_context_unavailable']}


@pytest.mark.parametrize('side', ['reference', 'candidate'])
def test_another_revision_is_not_an_exact_source_replication(side):
    left, right = context(), context()
    (left if side == 'reference' else right)['source']['git']['revision'] = 'b' * 40
    assert replication.frozen_source(left, right) == {
        'compatible': False, 'source_reasons': [side + '_revision_not_frozen']}


@pytest.mark.parametrize('side', ['reference', 'candidate'])
def test_dirty_checkout_remains_a_source_mismatch(side):
    left, right = context(), context()
    git = (left if side == 'reference' else right)['source']['git']
    git.update(dirty_scoped=True, status_sha256='b' * 64)
    assert replication.frozen_source(left, right) == {
        'compatible': False, 'source_reasons': [side + '_checkout_dirty']}


@pytest.mark.parametrize('field,value', [('sha256', 'b' * 64), ('size_bytes', 2)])
def test_changed_selected_source_identity_fails_even_at_the_same_revision(field, value):
    left, right = context(), context()
    right['source']['selected_source_files'][benchmark._SOURCE_FILES[0]][field] = value
    assert replication.frozen_source(left, right) == {
        'compatible': False, 'source_reasons': ['source_file_identities_differ']}


def test_application_version_mismatch_is_reported_without_echoing_values():
    left, right = context(), context()
    right['source']['application_version'] = 'synthetic-next-code'
    assert replication.frozen_source(left, right) == {
        'compatible': False, 'source_reasons': ['application_version_differs']}


def test_environment_changes_are_confounders_not_source_failures():
    left, right = context(), context()
    right['source']['pyelftools_version'] = 'synthetic-other-version'
    right['host'].update(python_version='3.11.0', reported_cpu_model='other-synthetic-cpu', logical_cpus=4)
    assert replication.frozen_source(left, right)['compatible'] is True


def test_oversized_context_number_fails_as_a_validation_error():
    left, right = context(), context()
    right['host']['clock']['resolution_seconds'] = 10 ** 1000
    with pytest.raises(ValueError):
        replication.frozen_source(left, right)


@pytest.mark.parametrize('mutation', ['bool-schema', 'missing-source', 'extra-state',
                                      'bool-size', 'dirty-contradiction'])
def test_malformed_contexts_are_errors_not_compatible_declarations(mutation):
    left, right = context(), context()
    if mutation == 'bool-schema': right['schema_version'] = True
    elif mutation == 'missing-source': del right['source']['selected_source_files']
    elif mutation == 'extra-state': right['arbitrary'] = 'private-value'
    elif mutation == 'bool-size': right['source']['selected_source_files'][benchmark._SOURCE_FILES[0]]['size_bytes'] = True
    else: right['source']['git']['staged_diff_sha256'] = 'b' * 64
    with pytest.raises(ValueError):
        replication.frozen_source(left, right)


def test_descriptive_comparison_keeps_samples_flags_scopes_and_signed_units():
    left, right = samples(), samples((2, 2, 5), (0.2, 0.4, 0.6))
    before = deepcopy((left, right))
    result = replication.compare_rounds(left, right)
    assert result['descriptive_only'] is True and result['units'] == 'seconds'
    assert result['execution_verified_by_this_function'] is False
    assert result['host_independence_verified_by_this_function'] is False
    assert result['paired_repetitions'] is result['pooled_samples'] is False
    assert len(result['cases']) == 6
    case = result['cases'][0]
    command = case['execute_command_wall_seconds']
    assert command['reference']['raw_seconds'] == [1., 1., 4.]
    assert command['candidate']['raw_seconds'] == [2., 2., 5.]
    assert command['reference']['statistics']['sample_count'] == 3
    assert command['reference']['statistics']['mean'] == 2
    assert command['reference']['statistics']['sample_stdev'] == pytest.approx(math.sqrt(3))
    assert command['reference']['statistics']['coefficient_of_variation'] == pytest.approx(math.sqrt(3) / 2)
    assert command['candidate_minus_reference_median_seconds'] == 1
    assert command['candidate_to_reference_median_duration_ratio'] == 2
    assert command['duration_ratio_state'] == 'finite'
    lifecycle = case['recorded_lifecycle_seconds']
    assert lifecycle['reference']['raw_seconds'] == [0.1, 0.2, 0.3]
    assert lifecycle['candidate_minus_reference_median_seconds'] == pytest.approx(0.2)
    assert lifecycle['candidate_to_reference_median_duration_ratio'] == 2
    assert case['slow_repetitions'] == {'reference': [3], 'candidate': []}
    assert (left, right) == before
    assert json.dumps(result, allow_nan=False)


def test_lower_candidate_duration_has_negative_difference_not_a_superiority_claim():
    result = replication.compare_rounds(samples((2, 2, 5)), samples())
    command = result['cases'][0]['execute_command_wall_seconds']
    assert command['candidate_minus_reference_median_seconds'] == -1
    assert command['candidate_to_reference_median_duration_ratio'] == 0.5
    assert result['descriptive_only'] is True


def test_different_between_host_tool_records_remain_visible_not_silently_attributed():
    left, right = samples(), samples()
    for row in right:
        for case in row['cases'][:2]:
            case['tools']['gdb'].update(version='synthetic-other-version', sha256='b' * 64)
    result = replication.compare_rounds(left, right)
    assert result['cases'][0]['selected_tool_records_identical'] is False
    assert result['cases'][0]['selected_tool_records']['candidate']['gdb']['version'] == 'synthetic-other-version'
    assert result['cases'][0]['selected_tool_records']['reference']['gdb']['version'] == 'unit-test-version'
    assert result['cases'][2]['selected_tool_records_identical'] is True
    result['cases'][0]['selected_tool_records']['candidate']['gdb']['version'] = 'changed output'
    assert right[0]['cases'][0]['tools']['gdb']['version'] == 'synthetic-other-version'


def test_zero_reference_keeps_undefined_cv_and_ratio_null():
    result = replication.compare_rounds(samples((0, 0, 0), (0, 0, 0)), samples())
    for field in ('execute_command_wall_seconds', 'recorded_lifecycle_seconds'):
        interval = result['cases'][0][field]
        assert interval['reference']['statistics']['coefficient_of_variation'] is None
        assert interval['candidate_to_reference_median_duration_ratio'] is None
        assert interval['duration_ratio_state'] == 'undefined_zero_reference_median'
    assert json.dumps(result, allow_nan=False)


def test_nonfinite_duration_ratio_is_explicitly_unavailable():
    result = replication.compare_rounds(samples((1, 1, 1), (5e-324, 5e-324, 5e-324)), samples())
    lifecycle = result['cases'][0]['recorded_lifecycle_seconds']
    assert lifecycle['candidate_to_reference_median_duration_ratio'] is None
    assert lifecycle['duration_ratio_state'] == 'outside_finite_float_range'
    assert json.dumps(result, allow_nan=False)


@pytest.mark.parametrize('mutation', ['missing-round', 'duplicate-round', 'wrong-case',
                                      'nan-duration', 'bool-timing', 'wrong-verdict', 'inconsistent-tool'])
def test_invalid_or_incomplete_samples_are_not_reconstructed(mutation):
    left, right = samples(), samples()
    if mutation == 'missing-round': right.pop()
    elif mutation == 'duplicate-round': right[1] = deepcopy(right[0])
    elif mutation == 'wrong-case': right[0]['cases'][0]['id'] = 'unknown-case'
    elif mutation == 'nan-duration': right[0]['cases'][0]['recorded_lifecycle_seconds'] = float('nan')
    elif mutation == 'bool-timing': right[0]['cases'][0]['execute_command_wall_ns'] = True
    elif mutation == 'wrong-verdict': right[0]['cases'][0]['status'] = 'passed'
    else: right[1]['cases'][0]['tools']['qemu']['version'] = 'misattributed-version'
    with pytest.raises(ValueError):
        replication.compare_rounds(left, right)


def test_comparison_is_deterministic_and_never_launches_a_process(monkeypatch):
    left, right = samples(), samples((2, 2, 5))
    def forbidden(*args, **kwargs): pytest.fail('Pure record comparison attempted execution')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(benchmark, 'run', forbidden)
    first = json.dumps(replication.compare_rounds(left, right), sort_keys=True, allow_nan=False)
    second = json.dumps(replication.compare_rounds(left, right), sort_keys=True, allow_nan=False)
    assert first == second
    assert replication.frozen_source(context(), context())['compatible'] is True

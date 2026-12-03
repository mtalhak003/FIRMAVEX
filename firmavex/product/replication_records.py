"""Pure replication record comparisons; never archive or execution attestation.

Callers must separately verify complete archives and establish host review and
provenance. These functions only validate declarations and describe supplied
observations. Repetition labels are ordering labels, not matched trial pairs.
"""
import math

from . import benchmark
from . import benchmark_records


FROZEN_REVISION = 'ce78176b236a6cb68d2fa2992b4da86d7ada3dc6'


def frozen_source(reference_context, candidate_context):
    """Compare declared frozen source, without authenticating either context.

    Invalid context schemas raise ValueError. Valid but incompatible contexts
    return fixed reason codes. Python, pyelftools and host/tool differences are
    environmental confounders for the caller's ledger, not source compatibility.
    """
    try:
        benchmark._context_record(reference_context)
        benchmark._context_record(candidate_context)
    except (KeyError, TypeError, OverflowError, RecursionError) as error:
        raise ValueError('Malformed replication context') from error
    reasons = []
    for label, context in (('reference', reference_context), ('candidate', candidate_context)):
        git = context['source']['git']
        if git is None:
            reasons.append(label + '_git_context_unavailable')
        else:
            if git['revision'] != FROZEN_REVISION:
                reasons.append(label + '_revision_not_frozen')
            if git['dirty_scoped']:
                reasons.append(label + '_checkout_dirty')
    reference_source, candidate_source = reference_context['source'], candidate_context['source']
    if reference_source['selected_source_files'] != candidate_source['selected_source_files']:
        reasons.append('source_file_identities_differ')
    if reference_source['application_version'] != candidate_source['application_version']:
        reasons.append('application_version_differs')
    return {'compatible': not reasons, 'source_reasons': reasons}


def _sample(raw, stats):
    values = dict(stats)
    values['coefficient_of_variation'] = (
        stats['sample_stdev'] / stats['mean'] if stats['mean'] else None)
    return {'raw_seconds': list(raw), 'statistics': values}


def _interval(reference_raw, candidate_raw, reference_stats, candidate_stats):
    denominator = reference_stats['median']
    if denominator == 0:
        ratio, ratio_state = None, 'undefined_zero_reference_median'
    else:
        ratio = candidate_stats['median'] / denominator
        ratio_state = 'finite' if math.isfinite(ratio) else 'outside_finite_float_range'
        if ratio_state != 'finite':
            ratio = None
    return {
        'reference': _sample(reference_raw, reference_stats),
        'candidate': _sample(candidate_raw, candidate_stats),
        'candidate_minus_reference_median_seconds': candidate_stats['median'] - denominator,
        'candidate_to_reference_median_duration_ratio': ratio,
        'duration_ratio_state': ratio_state,
    }


def compare_rounds(reference_rounds, candidate_rounds):
    """Describe all fixed observations; require external evidence gates first.

    Command intervals include supervised orchestration. Recorded lifecycle
    intervals have backend-specific scopes, including HDL compilation. Neither
    represents isolated guest/tool cost. No inference of host independence,
    execution authenticity, significance, speedup or general superiority is made.
    """
    reference = benchmark_records.validate_rounds(reference_rounds)
    candidate = benchmark_records.validate_rounds(candidate_rounds)
    cases = []
    for index, (left, right) in enumerate(zip(reference['cases'], candidate['cases'])):
        intervals = {}
        for field in ('execute_command_wall_seconds', 'recorded_lifecycle_seconds'):
            if field == 'execute_command_wall_seconds':
                reference_raw = [row['cases'][index]['execute_command_wall_ns'] / 1e9
                                 for row in reference_rounds]
                candidate_raw = [row['cases'][index]['execute_command_wall_ns'] / 1e9
                                 for row in candidate_rounds]
            else:
                reference_raw = [row['cases'][index][field] for row in reference_rounds]
                candidate_raw = [row['cases'][index][field] for row in candidate_rounds]
            intervals[field] = _interval(reference_raw, candidate_raw, left[field], right[field])
        cases.append({
            'id': left['id'], 'status': left['status'],
            'measurement_mode': left['measurement_mode'],
            'selected_tool_records': {
                'reference': {role: dict(value) for role, value in reference_rounds[0]['cases'][index]['tools'].items()},
                'candidate': {role: dict(value) for role, value in candidate_rounds[0]['cases'][index]['tools'].items()},
            },
            'selected_tool_records_identical': (
                reference_rounds[0]['cases'][index]['tools'] == candidate_rounds[0]['cases'][index]['tools']),
            **intervals,
            'slow_repetitions': {'reference': list(left['slow_repetitions']),
                                 'candidate': list(right['slow_repetitions'])},
        })
    return {
        'schema_version': 1, 'kind': 'firmavex_replication_descriptive_comparison',
        'descriptive_only': True, 'units': 'seconds',
        'execution_verified_by_this_function': False,
        'host_independence_verified_by_this_function': False,
        'paired_repetitions': False, 'pooled_samples': False,
        'cases': cases,
        'limitations': [
            'Three serial observations per case and host; no significance or generalization claim.',
            'Repetition numbers are ordering labels, not matched independent trials.',
            'All samples and diagnostic slow flags are retained; no outlier removal.',
            'Command and lifecycle scopes differ; no guest-only or tool-only timing or speedup claim.',
            'Host, Python, toolchain and environmental differences can confound duration differences.',
            'Equal selected wrapper records do not establish equal underlying binaries or dependency closure.',
            'Source, complete archive verification, host independence and provenance require separate assessment.',
        ],
    }

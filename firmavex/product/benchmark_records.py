"""Fixed trusted benchmark records; consistency checks are not execution authenticity."""
from datetime import datetime, timezone
import hashlib
import math
import json
import re
import statistics

from firmavex.backends.security import checked_path, read_bytes, read_json
from . import offline_demo as demo
from .file_state import path_state

_ROUND = {'repetition', 'directory', 'wall_ns', 'started_at_utc', 'finished_at_utc',
          'resources', 'commands', 'cases'}
_CASE = {'id', 'status', 'measurement_mode', 'recorded_lifecycle_seconds', 'tools',
         'execute_command_wall_ns'}
_COMMAND = {'command', 'case', 'phase', 'elapsed_ns', 'outcome'}
_RESOURCES = {'driver_user_seconds', 'driver_system_seconds',
              'reaped_children_user_seconds', 'reaped_children_system_seconds', 'peak_memory_bytes'}
_DIGEST = re.compile(r'[0-9a-f]{64}\Z')
_DEMO_PLAN_SHA256 = '2d71d86af2a07095a78699fdac645c6506d90bfcd01a7de5a1e7d0afc6f658a3'


def plan():
    """Return a fresh protocol; no command-line tuning or corpus selection."""
    fixed_demo = demo.plan()
    encoded = json.dumps(fixed_demo, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    if hashlib.sha256(encoded).hexdigest() != _DEMO_PLAN_SHA256:
        raise ValueError('Demo defaults differ from the frozen benchmark protocol')
    return {'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_plan',
            'id': 'trusted_cross_backend_v1', 'repetitions': 3, 'warmup': 0,
            'demo_plan': fixed_demo, 'automatic_retries': False, 'research_campaign': False,
            'outlier_policy': 'flag >3x per-case median; retain all',
            'execution_settings': {
                'arm_example_configuration': {
                    'schema_version': 1, 'firmware': 'example.elf',
                    'input_symbols': ['product_inputs[0]', 'product_inputs[1]'],
                    'input_min': 0, 'input_max': 3, 'ready_breakpoint': 'product_input_ready',
                    'completion_breakpoint': 'product_complete', 'failure_symbol': 'product_failure',
                    'failure_value': 1, 'execution_budget': 16, 'strategy': 'enumerative', 'seed': None,
                    'timeout_seconds': 10.0, 'startup_timeout_seconds': 5.0, 'collect_signature': True,
                    'guided_archive_size': 32, 'guided_mutation_attempts': 8,
                    'compiler': None, 'qemu': None, 'gdb': None},
                'backend_limits': {'timeout_seconds': 10, 'log_bytes': 524288,
                                   'artifact_bytes': 16777216, 'memory_bytes': 2147483648}}}


def _number(value, label):
    try:
        valid = type(value) in (float, int) and math.isfinite(value) and value >= 0
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('Invalid nonnegative finite ' + label)
    return float(value)


def _ns(value):
    if type(value) is not int or not 0 <= value <= 2**63 - 1:
        raise ValueError('Invalid nanosecond timing')
    return value


def _timestamp(value):
    if type(value) is not str or not 1 <= len(value) <= 40:
        raise ValueError('Invalid UTC timestamp')
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as error:
        raise ValueError('Invalid UTC timestamp') from error
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise ValueError('Timestamp must be UTC')
    return parsed


def _tool(record):
    if type(record) is not dict or set(record) != {'version', 'sha256', 'size_bytes'}:
        raise ValueError('Invalid benchmark tool record')
    version = record['version']
    if (type(version) is not str or not 1 <= len(version) <= 512 or not version.isprintable()
            or any(part in version for part in ('/', '\\', '://'))):
        raise ValueError('Invalid or private-path-bearing tool version')
    if (type(record['sha256']) is not str or not _DIGEST.fullmatch(record['sha256'])
            or type(record['size_bytes']) is not int or not 0 < record['size_bytes'] <= 2**63 - 1):
        raise ValueError('Invalid tool identity')
    return dict(record)


def _raw_tool(identity, version):
    # Compare the administrator-only path declarations, but never open them.
    raw = demo._identity(identity)
    return raw, _tool({'version': version, 'sha256': raw['sha256'], 'size_bytes': raw['size_bytes']})


def _tools(ready, sample, observed):
    """Match versions and identities before stripping private path declarations."""
    if sample == 'arm':
        expected = ready['profiles'][demo.PROFILES[0]]['tools']['identities']
        pairs = [('qemu', 'qemu'), ('gdb', 'gdb')]
    elif sample == 'rv32':
        expected = ready['profiles'][demo.PROFILES[1]]['tools']
        pairs = [('qemu', 'qemu-system-riscv32'), ('gdb', 'gdb-multiarch')]
    else:
        expected = ready['profiles'][demo.PROFILES[2]]['tools']
        pairs = [('compiler', 'iverilog'), ('simulator', 'vvp')]
    result = {}
    for role, key in pairs:
        expected_identity = expected[key] if sample == 'arm' else expected[key]['identity']
        actual_identity = observed[role] if sample == 'arm' else observed[role]['identity']
        before, declared = _raw_tool(expected_identity, expected[key]['version'])
        after, actual = _raw_tool(actual_identity, observed[role]['version'])
        if before != after or declared != actual:
            raise ValueError('Tool version or identity differs from archived preflight')
        result[role] = actual
    return result


def collect_cases(roundroot, *, cancel_event=None):
    """Read only a genuine sealed demo; never dispatch tools or archived paths."""
    root = demo._root(roundroot, exists=True)
    inventory = checked_path(root / 'inventory.json')
    original = read_bytes(inventory, demo.MAX_METADATA, cancel_event=cancel_event)
    original_state = path_state(inventory)
    demo.verify(root, cancel_event=cancel_event)
    ready = read_json(root / 'preflight.json', demo.MAX_METADATA)
    settings = plan()['execution_settings']
    configuration = read_json(root / 'samples' / 'arm' / 'project.json', demo.MAX_METADATA)
    if json.dumps(configuration, sort_keys=True) != json.dumps(settings['arm_example_configuration'], sort_keys=True):
        raise ValueError('ARM configuration differs from frozen benchmark settings')
    cases = []
    try:
        for name, sample, _, expected in demo.CASES:
            if sample == 'arm':
                saved = read_json(root / 'reports' / name / 'evidence.json', demo.MAX_METADATA)
                evidence = saved['attempts'][0]['record']['evidence']
                tools = saved['metadata']['tools']['identities']
                seconds = evidence['duration_seconds']
            else:
                saved = read_json(root / 'runs' / name / 'result.json', demo.MAX_METADATA)
                evidence, tools = saved['evidence'], saved['evidence']['tools']
                if json.dumps(evidence['admission']['limits'], sort_keys=True) != json.dumps(settings['backend_limits'], sort_keys=True):
                    raise ValueError('Backend limits differ from frozen benchmark settings')
                seconds = evidence['elapsed_seconds']
            cases.append({'id': name, 'status': expected,
                          'measurement_mode': 'real_firmware' if sample in {'arm', 'rv32'} else 'real_simulation',
                          'recorded_lifecycle_seconds': _number(seconds, 'recorded lifecycle'),
                          'tools': _tools(ready, sample, tools)})
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError('Incomplete benchmark lifecycle/tool observations') from error
    demo.verify(root, cancel_event=cancel_event)
    if (read_bytes(inventory, demo.MAX_METADATA, cancel_event=cancel_event) != original
            or path_state(checked_path(inventory)) != original_state):
        raise ValueError('Demo inventory changed during benchmark collection')
    return cases


def _stats(values):
    return {'sample_count': len(values), 'minimum': min(values), 'median': statistics.median(values),
            'mean': statistics.mean(values), 'maximum': max(values),
            'p95_nearest_rank': sorted(values)[math.ceil(0.95 * len(values)) - 1],
            'sample_stdev': statistics.stdev(values)}


def _commands(records):
    expected = [('prepare_example', None, 'prepare'), ('backend_prepare', None, 'prepare'),
                ('backend_prepare', None, 'prepare')]
    for name, sample, _, _ in demo.CASES:
        expected.extend([('observe' if sample == 'arm' else 'backend_execute', name, 'execute'),
                         ('inspect' if sample == 'arm' else 'backend_inspect', name, 'inspect'),
                         ('export' if sample == 'arm' else 'backend_export', name, 'export')])
    if type(records) is not list or len(records) != len(expected):
        raise ValueError('Incomplete benchmark command sequence')
    result = {}
    total = 0
    for record, fields in zip(records, expected):
        if (type(record) is not dict or set(record) != _COMMAND
                or any(type(record[key]) is not str for key in ('command', 'phase', 'outcome'))
                or (record['case'] is not None and type(record['case']) is not str)
                or record['outcome'] != 'returned'
                or (record['command'], record['case'], record['phase']) != fields):
            raise ValueError('Invalid benchmark command sequence')
        value = _ns(record['elapsed_ns'])
        total += value
        if record['phase'] == 'execute':
            result[record['case']] = value
    return result, total


def _round(record, index, family_tools):
    if (type(record) is not dict or set(record) != _ROUND or type(record['repetition']) is not int
            or type(record['directory']) is not str
            or record['repetition'] != index or record['directory'] != f'rounds/round-{index:03d}'):
        raise ValueError('Invalid benchmark round identity/order')
    started, finished = _timestamp(record['started_at_utc']), _timestamp(record['finished_at_utc'])
    if finished < started:
        raise ValueError('Contradictory benchmark UTC ordering')
    ns = _ns(record['wall_ns'])
    resources = record['resources']
    if type(resources) is not dict or set(resources) != _RESOURCES or resources['peak_memory_bytes'] is not None:
        raise ValueError('Invalid or unsupported resource measurement')
    for key, value in resources.items():
        if key != 'peak_memory_bytes' and value is not None:
            _number(value, 'resource CPU counter')
    executions, command_total = _commands(record['commands'])
    if command_total > ns:
        raise ValueError('Command timing exceeds outer round wall time')
    if type(record['cases']) is not list or len(record['cases']) != 6:
        raise ValueError('Incomplete benchmark case sequence')
    values = {}
    for case, (name, sample, _, status) in zip(record['cases'], demo.CASES):
        mode = 'real_firmware' if sample in {'arm', 'rv32'} else 'real_simulation'
        if (type(case) is not dict or set(case) != _CASE
                or any(type(case[key]) is not str for key in ('id', 'status', 'measurement_mode'))
                or case['id'] != name
                or case['status'] != status or case['measurement_mode'] != mode):
            raise ValueError('Unexpected benchmark case, status or measurement mode')
        duration = _number(case['recorded_lifecycle_seconds'], 'recorded lifecycle')
        execution = _ns(case['execute_command_wall_ns'])
        if execution != executions[name] or duration > execution / 1e9 + 0.001:
            raise ValueError('Contradictory execution/lifecycle timing')
        tools = case['tools']
        expected_roles = {'qemu', 'gdb'} if sample in {'arm', 'rv32'} else {'compiler', 'simulator'}
        if type(tools) is not dict or set(tools) != expected_roles:
            raise ValueError('Incomplete case tool inventory')
        tools = {role: _tool(tool) for role, tool in tools.items()}
        family = 'hdl' if sample == 'hdl-invalid' else sample
        if family in family_tools and family_tools[family] != tools:
            raise ValueError('Tool versions or identities changed within benchmark family')
        family_tools[family] = tools
        values[name] = (duration, execution / 1e9)
    return started, finished, ns / 1e9, values


def validate_round(record):
    """Reject a malformed completed round before admitting another repetition."""
    if type(record) is not dict or type(record.get('repetition')) is not int or record['repetition'] not in (1, 2, 3):
        raise ValueError('Invalid benchmark repetition')
    _round(record, record['repetition'], {})
    return {'repetition': record['repetition'], 'completed_cases': 6}


def validate_rounds(rounds):
    """Validate a complete fixed sample and summarize every observation unchanged."""
    if type(rounds) is not list or len(rounds) != 3:
        raise ValueError('Benchmark requires exactly three completed rounds')
    rows = {name: [] for name, *_ in demo.CASES}
    family_tools, wall = {}, []
    previous_finish = None
    for index, record in enumerate(rounds, 1):
        started, finished, seconds, values = _round(record, index, family_tools)
        if previous_finish is not None and started < previous_finish:
            raise ValueError('Contradictory benchmark UTC ordering')
        previous_finish = finished
        wall.append(seconds)
        for name, (duration, execution) in values.items():
            rows[name].append((index, duration, execution))
    cases = []
    for name, sample, _, status in demo.CASES:
        values = rows[name]
        lifecycle = [row[1] for row in values]
        execute = [row[2] for row in values]
        median = statistics.median(execute)
        cases.append({'id': name, 'sample_count': 3, 'status': status,
                      'measurement_mode': 'real_firmware' if sample in {'arm', 'rv32'} else 'real_simulation',
                      'recorded_lifecycle_seconds': _stats(lifecycle),
                      'execute_command_wall_seconds': _stats(execute),
                      'slow_repetitions': [row[0] for row in values if row[2] > 3 * median]})
    return {'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_summary',
            'completed_rounds': 3, 'completed_cases': 18, 'round_wall_seconds': _stats(wall), 'cases': cases}

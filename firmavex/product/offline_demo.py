"""Bounded trusted Linux demonstrations; never an installer or research campaign.

The installed package is the sample trust root. Hashes detect changed saved bytes;
they do not authenticate execution or isolate hostile concurrent filesystem writers.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
from importlib.resources import files
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import sys
import threading
import time

from firmavex.backends.security import checked_path, read_bytes, read_json, artifact_name
from .errors import ProductError
from .file_state import path_state
from .supervisor import Supervisor
from .verification import check_cancel

SCHEMA_VERSION = 1
MAX_FILES = 512
MAX_BYTES = 64 * 1024 * 1024
MAX_METADATA = 2 * 1024 * 1024
MAX_SECONDS = 300
_INCOMPLETE = 'INCOMPLETE.json'
PROFILES = ('cortex-m3-mps2', 'riscv32-virt', 'verilog-icarus')
SAMPLES = {
    'arm': ('samples/arm/example.elf', 'bdb370112a4fe834dae7127b75c3d38f7ffaf125af6dc4e02a6f24c4cae940ff'),
    'rv32': ('samples/rv32/firmware.elf', 'a032837af7682279bdf5c8002161a880a4470aaa869ec917602a21e13e79e464'),
    'hdl': ('samples/hdl/counter.v', '7f2f6ad89b7c33aada46b58cb568277a6be1a5a35a3fecb7b323cf272ed8498c'),
    'hdl-invalid': ('samples/hdl/offline_invalid_verdict.v', 'c614e0a34dd67f2ac021d715158664448140f41da15c2bde3ac72d5f3baf691d'),
}
CASES = (
    ('arm-positive', 'arm', (2, 1), 'configured_failure_observed'),
    ('arm-negative', 'arm', (2, 0), 'configured_failure_not_observed'),
    ('rv32-positive', 'rv32', (2, 1), 'triggered'),
    ('rv32-negative', 'rv32', (2, 0), 'passed'),
    ('hdl-pass', 'hdl', (), 'passed'),
    ('hdl-invalid', 'hdl-invalid', (), 'invalid_output'),
)


def plan():
    """Fixed versioned plan; never select inputs from saved results or arguments."""
    return {'schema_version': SCHEMA_VERSION, 'kind': 'firmavex_offline_demo_plan',
            'samples': {key: {'path': path, 'sha256': digest} for key, (path, digest) in SAMPLES.items()},
            'cases': [{'id': name, 'sample': sample, 'values': list(values), 'expected_status': status}
                      for name, sample, values, status in CASES],
            'maximum_arm_evaluator_attempts': 2, 'automatic_retries': False,
            'research_campaign': False, 'timeout_seconds': MAX_SECONDS}


def _root(value, *, exists):
    if not isinstance(value, (str, Path)):
        raise ValueError('Demo location must be an ordinary path')
    raw = str(value)
    if not raw or len(raw) > 4096 or '\\' in raw:
        raise ValueError('Use an ordinary Linux path')
    path = Path(value).expanduser().absolute()
    parts = tuple(part.casefold() for part in path.parts)
    if any(parts[i:i + 2] == ('evidence', 'windows-sandbox') for i in range(len(parts))):
        raise ValueError('Protected evidence is not a demo location')
    # No source checkout/site-package output. This check is lexical and happens
    # before filesystem access, including for forbidden descendants.
    code = Path(__file__).absolute().parents[2]
    if path == code or code in path.parents:
        raise ValueError('Keep demo outputs outside the application source/package directory')
    return checked_path(path, directory=True, exists=exists)


def _windows_archive_spelling(raw):
    """Validate native read-only archive spelling without filesystem access."""
    if (type(raw) is not str or not 1 <= len(raw) <= 4096
            or any(ord(c) < 32 or ord(c) == 127 for c in raw)):
        raise ValueError('Use an ordinary absolute Windows archive path')
    path = PureWindowsPath(raw)
    if (not path.is_absolute() or re.fullmatch(r'[A-Za-z]:', path.drive) is None
            or re.match(r'^[A-Za-z]:[\\/]', raw) is None or raw.count(':') != 1):
        raise ValueError('Use an ordinary absolute Windows archive path')
    parts = [part for part in re.split(r'[\\/]+', raw[3:]) if part]
    normalized = [part.casefold() for part in parts if part != '.']
    if any(a == 'evidence' and b == 'windows-sandbox'
           for a, b in zip(normalized, normalized[1:])):
        raise ValueError('Protected evidence is not a demo location')
    devices = {'con', 'prn', 'aux', 'nul', 'conin$', 'conout$',
               *(f'com{i}' for i in '123456789¹²³'), *(f'lpt{i}' for i in '123456789¹²³')}
    if any(part in {'.', '..'} or part.endswith((' ', '.')) or '~' in part
           or any(c in part for c in '<>:"|?*')
           or part.split('.', 1)[0].rstrip(' ').casefold() in devices for part in parts):
        raise ValueError('Unsafe Windows archive path')
    return path.as_posix()


def _read_root(value):
    """Accept native archive paths for readers without admitting execution."""
    if not isinstance(value, (str, Path)):
        raise ValueError('Demo location must be an ordinary path')
    if os.name == 'nt':
        value = _windows_archive_spelling(str(value))
    return _root(value, exists=True)


def _write(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')
    if len(data) > MAX_METADATA:
        raise ValueError('Demo metadata exceeds its limit')
    checked_path(path, exists=False)
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _sample_bytes():
    arm = json.loads(files('firmavex.product').joinpath('resources/example/image.json').read_text())
    rv = json.loads(files('firmavex.backends').joinpath('examples/image.json').read_text())
    source = files('firmavex.backends').joinpath('examples')
    values = {'arm': base64.b64decode(arm['image_base64'], validate=True),
              'rv32': base64.b64decode(rv['image_base64'], validate=True),
              'hdl': source.joinpath('counter.v').read_bytes(),
              'hdl-invalid': source.joinpath('offline_invalid_verdict.v').read_bytes()}
    if any(hashlib.sha256(data).hexdigest() != SAMPLES[name][1] for name, data in values.items()):
        raise ValueError('Installed demo sample checksum mismatch')
    return values


def _invoke(command, payload, *, cancel, deadline, callback=None):
    check_cancel(cancel)
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ValueError('Offline demo deadline exceeded')
    return Supervisor().execute(command, payload, cancel_event=cancel,
                                event_callback=callback, timeout=min(45, remaining))


def _measured_invoke(command, payload, *, cancel, deadline, timing_callback,
                     case=None, phase='prepare'):
    """Observe one supervised command, never a tool or pure-guest interval.

    Timings exclude the observer itself. The observer receives no command
    arguments or paths, and does not replace the worker's existing callbacks.
    """
    if timing_callback is None:
        return _invoke(command, payload, cancel=cancel, deadline=deadline)
    if not callable(timing_callback):
        raise ValueError('Timing callback must be callable.')
    started = time.monotonic_ns()

    def observed(outcome):
        timing_callback({'command': command, 'case': case, 'phase': phase,
                         'elapsed_ns': time.monotonic_ns() - started,
                         'outcome': outcome})

    try:
        result = _invoke(command, payload, cancel=cancel, deadline=deadline)
    except BaseException as original:
        try:
            observed('raised')
        except BaseException as observer:
            if isinstance(original, Exception) and not isinstance(observer, Exception):
                raise observer from original
            try:
                original.add_note('Timing observer also failed: ' + type(observer).__name__[:80])
            except BaseException as note_error:
                if isinstance(original, Exception) and not isinstance(note_error, Exception):
                    raise note_error from original
        raise
    observed('returned')
    return result


def preflight(*, cancel_event=None):
    """Bounded installed-tool probes only; no package acquisition or guest input."""
    cancel = cancel_event if cancel_event is not None else threading.Event()
    check_cancel(cancel)
    result = {'schema_version': SCHEMA_VERSION, 'kind': 'firmavex_offline_demo_preflight',
              'status': 'blocked', 'host': sys.platform, 'profiles': {},
              'firmware_dispatched': False, 'software_installed': False,
              'network_requested': False, 'compiler_required': False,
              'scope': 'Trusted host tool capability probes; not runtime qualification or publisher authentication.'}
    if not sys.platform.startswith('linux'):
        result['reason'] = 'This demonstration supports Linux only; no native admission gate is bypassed.'
        return result
    _sample_bytes()
    deadline = time.monotonic() + 120
    for profile in PROFILES:
        try:
            record = _invoke('backend_check', {'profile': profile}, cancel=cancel, deadline=deadline)
            ready = (record.get('success') is True if profile == PROFILES[0]
                     else record.get('status') == 'tools_available' and record.get('cleanup_verified') is True)
            result['profiles'][profile] = {'ready': ready, 'tools': record.get('tools', {}),
                                           'guidance': record.get('installation', {})}
        except Exception as exc:
            result['profiles'][profile] = {'ready': False, 'category': getattr(exc, 'category', 'dependency_probe_failed'),
                'message': 'Install administrator-trusted tools using the documented OS procedure, then retry. No installation was attempted.'}
        check_cancel(cancel)
    if all(item['ready'] for item in result['profiles'].values()):
        result['status'] = 'ready'
    return result


def _scan(root, *, cancel=None, sealing=False):
    """Bounded snapshot of approved directory shapes; no arbitrary recursion."""
    found, directories, total = {}, [], 0
    allowed = {'samples': {'arm', 'rv32', 'hdl'},
               'runs': {case[0] for case in CASES}, 'reports': {case[0] for case in CASES}}
    pending = [(root, ())]
    while pending:
        directory, parts = pending.pop()
        check_cancel(cancel)
        checked_path(directory, directory=True)
        before = path_state(directory)
        entries = []
        for entry in directory.iterdir():
            if len(entries) >= MAX_FILES:
                raise ValueError('Demo file/directory count limit exceeded')
            entries.append(entry)
        if len(entries) + len(found) + len(directories) > MAX_FILES:
            raise ValueError('Demo file/directory count limit exceeded')
        for path in sorted(entries):
            check_cancel(cancel)
            value = path.lstat()
            relative = (*parts, path.name)
            name = '/'.join(relative)
            if stat.S_ISDIR(value.st_mode):
                if not (len(relative) == 1 and path.name in allowed
                        or len(relative) == 2 and relative[0] in allowed and path.name in allowed[relative[0]]):
                    raise ValueError('Unexpected demo directory')
                checked_path(path, directory=True)
                directories.append(name)
                pending.append((path, relative))
            else:
                if not parts and path.name == _INCOMPLETE and sealing:
                    checked_path(path)
                    continue
                if not parts and path.name not in {'plan.json', 'preflight.json', 'summary.json', 'inventory.json'}:
                    raise ValueError('Unexpected or failed demo marker')
                checked_path(path)
                if path.name == 'inventory.json' and not parts:
                    continue
                data = read_bytes(path, MAX_BYTES - total, cancel_event=cancel)
                total += len(data)
                if total > MAX_BYTES or len(found) >= MAX_FILES:
                    raise ValueError('Demo artifact byte/count limit exceeded')
                found[name] = {'sha256': hashlib.sha256(data).hexdigest(), 'size_bytes': len(data)}
        if before != path_state(checked_path(directory, directory=True)):
            raise ValueError('Demo directory changed during capture')
    return {'files': dict(sorted(found.items())), 'directories': sorted(directories)}


def _identity(record):
    if (type(record) is not dict or type(record.get('path')) is not str
            or type(record.get('sha256')) is not str or len(record['sha256']) != 64
            or any(c not in '0123456789abcdef' for c in record['sha256'])
            or type(record.get('size_bytes')) is not int or record['size_bytes'] <= 0):
        raise ValueError('Missing or invalid recorded tool identity')
    # Paths are compared as declarations, never opened during archive review.
    return {key: record[key] for key in ('path', 'sha256', 'size_bytes')}


def _toolset(ready, sample):
    try:
        profiles = ready['profiles']
        if type(profiles) is not dict or set(profiles) != set(PROFILES) or any(
                type(value) is not dict or value.get('ready') is not True for value in profiles.values()):
            raise ValueError('Incomplete archived readiness results')
        if sample == 'arm':
            raw = profiles[PROFILES[0]]['tools']['identities']
            return {name: _identity(raw[name]) for name in ('qemu', 'gdb')}
        if sample == 'rv32':
            raw = profiles[PROFILES[1]]['tools']
            return {name: _identity(raw[key]['identity']) for name, key in
                    [('qemu', 'qemu-system-riscv32'), ('gdb', 'gdb-multiarch')]}
        raw = profiles[PROFILES[2]]['tools']
        return {name: _identity(raw[key]['identity']) for name, key in
                [('compiler', 'iverilog'), ('simulator', 'vvp')]}
    except (KeyError, TypeError) as exc:
        raise ValueError('Incomplete archived runtime identity inventory') from exc


def _check_exports(root, name, expected_record):
    report = root / 'reports' / name
    arm = name.startswith('arm-')
    if arm:
        hashes = {}
        for line in read_bytes(report / 'SHA256SUMS', MAX_METADATA).decode('ascii').splitlines():
            digest, separator, filename = line.partition('  ')
            if not separator or filename in hashes:
                raise ValueError('Malformed report checksum inventory')
            hashes[artifact_name(filename)] = digest
        expected_names = {'evidence.json', 'report.md'}
        if set(hashes) != expected_names:
            raise ValueError('ARM report inventory differs from its contract')
        exported = read_json(report / 'evidence.json', MAX_METADATA)
        if type(exported) is not dict or exported.get('result') != expected_record:
            raise ValueError('Exported ARM result disagrees')
    else:
        hashes = read_json(report / 'checksums.json', MAX_METADATA)
        if read_json(report / 'result.json', MAX_METADATA) != expected_record:
            raise ValueError('Exported backend result disagrees')
    if type(hashes) is not dict or len(hashes) > MAX_FILES or not {'report.md' if arm else 'REPORT.md'} <= hashes.keys():
        raise ValueError('Invalid report inventory')
    for filename, expected in hashes.items():
        filename = artifact_name(filename)
        if type(expected) is not str or len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
            raise ValueError('Invalid report checksum')
        if hashlib.sha256(read_bytes(report / filename, MAX_BYTES)).hexdigest() != expected:
            raise ValueError('Exported report checksum mismatch')
    expected_files = set(hashes) | {'SHA256SUMS' if arm else 'checksums.json'}
    if {p.name for p in report.iterdir()} != expected_files:
        raise ValueError('Unexpected report files')


def _case(root, declaration, ready):
    """Read saved records only. Never follow archived absolute input/tool paths."""
    name, sample, values, expected = declaration
    directory = root / 'runs' / name
    if sample == 'arm':
        from .store import RunStore
        with RunStore(directory) as store:
            saved = store.snapshot()
            artifacts = store.verify_artifacts()
        record = saved['result']
        accounting = record.get('accounting') if type(record) is dict else None
        if (saved['state'] != 'completed' or type(record) is not dict
                or record.get('success') is not True or record.get('measurement_mode') != 'real_firmware'
                or record.get('operation') != 'observation' or record.get('outcome') != expected
                or record.get('observation_input') != list(values) or record.get('execution_evidence') != 'complete'
                or type(accounting) is not dict or accounting.get('aborted') is not False
                or any(type(accounting.get(key)) is not int or accounting[key] != value for key, value in
                       [('execution_budget', 1), ('attempted_executions', 1), ('successful_executions', 1), ('infrastructure_failures', 0)])
                or len(saved['attempts']) != 1):
            raise ValueError('ARM demo receipt or accounting is incomplete/inconsistent')
        attempt = saved['attempts'][0]['record']
        if type(attempt) is not dict:
            raise ValueError('Invalid retained ARM attempt')
        evidence = attempt.get('evidence', {})
        feedback = attempt.get('feedback')
        observation = evidence.get('observation') if type(evidence) is dict else None
        if (attempt.get('input') != list(values) or attempt.get('accounting') != accounting
                or type(feedback) is not dict or feedback.get('status') != ('triggered' if values == (2, 1) else 'safe')
                or type(observation) is not dict
                or observation.get('inputs_read_back') != dict(zip(('product_inputs[0]', 'product_inputs[1]'), values))
                or type(observation.get('observed_value')) is not int
                or observation['observed_value'] != int(values == (2, 1))
                or not all(evidence.get(key) is True for key in
                           ('guest_dispatched', 'input_injected', 'completion_reached', 'cleanup_verified'))
                or record.get('firmware_sha256') != SAMPLES[sample][1]
                or artifacts.get('firmware.elf', {}).get('sha256') != SAMPLES[sample][1]
                or read_json(directory / 'result.json', MAX_METADATA) != record):
            raise ValueError('ARM observation does not match its demo input/evidence')
        triggered = values == (2, 1)
        if (saved['metadata'].get('operation') != 'observation'
                or saved['metadata'].get('observation_input') != list(values)
                or record.get('triggering_input') != (list(values) if triggered else None)
                or accounting.get('failure_found') is not triggered
                or type(accounting.get('failure_triggering_executions')) is not int
                or accounting['failure_triggering_executions'] != int(triggered)
                or accounting.get('first_failure_execution') != (1 if triggered else None)):
            raise ValueError('ARM discovery contradicts its requested vector')
        try:
            actual_tools = {name: _identity(saved['metadata']['tools']['identities'][name]) for name in ('qemu', 'gdb')}
        except (KeyError, TypeError) as exc:
            raise ValueError('ARM runtime identities are missing') from exc
        exported = read_json(root / 'reports' / name / 'evidence.json', MAX_METADATA)
        if type(exported) is not dict or any(exported.get(key) != value for key, value in saved.items()):
            raise ValueError('Exported ARM ledger differs from retained receipts')
    else:
        from firmavex.backends.engine import inspect_run
        from firmavex.backends.report import _saved_artifacts
        record = inspect_run(directory)
        evidence = record['evidence']
        profile = 'riscv32-virt' if sample == 'rv32' else 'verilog-icarus'
        mode = 'real_firmware' if sample == 'rv32' else 'real_simulation'
        key = 'firmware' if sample == 'rv32' else 'source'
        identity = evidence.get(key)
        cleanup = evidence.get('cleanup')
        if (record['status'] != expected or evidence.get('measurement_mode') != mode
                or evidence.get('cleanup_verified') is not True
                or evidence.get('admission', {}).get('profile', {}).get('id') != profile
                or evidence['admission'].get('values') != list(values)
                or type(identity) is not dict or identity.get('sha256') != SAMPLES[sample][1]
                or type(cleanup) is not list or not cleanup or len(cleanup) > 64
                or any(type(p) is not dict or p.get('reaped') is not True for p in cleanup)):
            raise ValueError('Backend demo observation is incomplete/inconsistent')
        retained = 'firmware.elf' if sample == 'rv32' else 'testbench.v'
        contents = read_bytes(directory / retained, MAX_BYTES)
        if (hashlib.sha256(contents).hexdigest() != SAMPLES[sample][1]
                or type(identity.get('size_bytes')) is not int or identity['size_bytes'] != len(contents)):
            raise ValueError('Retained backend input contradicts its recorded identity')
        if sample == 'rv32' and (evidence.get('completion_observed') is not True
                or type(evidence.get('observation')) is not dict
                or evidence['observation'].get('inputs_read_back') != dict(zip(('input_a', 'input_b'), values))
                or type(evidence['observation'].get('observed_value')) is not int
                or evidence['observation']['observed_value'] != int(values == (2, 1))):
            raise ValueError('RV32 demo lacks exact readback/completion')
        if sample != 'rv32':
            from firmavex.backends.implementations import _icarus_status
            if (type(evidence.get('stdout')) is not str or type(evidence.get('returncode')) is not int
                    or _icarus_status(evidence['stdout'], evidence['returncode']) != expected):
                raise ValueError('HDL verdict contradicts its recorded output')
        try:
            actual_tools = {name: _identity(value['identity']) for name, value in evidence['tools'].items()}
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError('Backend runtime identities are missing') from exc
        _saved_artifacts(directory, record)
        if sample != 'rv32' and not any(item.get('name') == 'waveform.vcd' for item in evidence.get('artifacts', [])):
            raise ValueError('Completed HDL demo has no verified waveform')
    _check_exports(root, name, record)
    if actual_tools != _toolset(ready, sample):
        raise ValueError('Runtime identities changed after demo preflight')
    return {'id': name, 'status': expected, 'measurement_mode': 'real_firmware' if sample in {'arm', 'rv32'} else 'real_simulation',
            'run': 'runs/' + name, 'report': 'reports/' + name}


def verify(output, *, cancel_event=None):
    """Read-only portable archive consistency. Does not probe or execute tools."""
    return _verify(output, cancel_event=cancel_event)


def _verify(output, *, cancel_event=None, sealing=False):
    root = _read_root(output)
    cancel = cancel_event if cancel_event is not None else threading.Event()
    check_cancel(cancel)
    inventory_path = checked_path(root / 'inventory.json')
    inventory_before = path_state(inventory_path)
    inventory_bytes = read_bytes(inventory_path, MAX_METADATA, cancel_event=cancel)
    manifest = read_json(inventory_path, MAX_METADATA)
    if type(manifest) is not dict or set(manifest) != {'schema_version', 'kind', 'files', 'directories'} or type(manifest.get('schema_version')) is not int or manifest['schema_version'] != 1 or manifest.get('kind') != 'firmavex_offline_demo_inventory':
        raise ValueError('Invalid demo inventory')
    if (type(manifest['files']) is not dict or len(manifest['files']) > MAX_FILES
            or type(manifest['directories']) is not list or len(manifest['directories']) > MAX_FILES
            or any(type(item) is not str for item in manifest['directories'])
            or len(set(manifest['directories'])) != len(manifest['directories'])
            or any(type(name) is not str or type(item) is not dict or set(item) != {'sha256', 'size_bytes'}
                   or type(item['size_bytes']) is not int or not 0 <= item['size_bytes'] <= MAX_BYTES
                   or type(item['sha256']) is not str or len(item['sha256']) != 64
                   or any(c not in '0123456789abcdef' for c in item['sha256'])
                   for name, item in manifest['files'].items())):
        raise ValueError('Invalid demo inventory entries')
    captured = _scan(root, cancel=cancel, sealing=sealing)
    if captured != {'files': manifest['files'], 'directories': manifest['directories']}:
        raise ValueError('Demo inventory hash/size or file set mismatch')
    if json.dumps(read_json(root / 'plan.json', MAX_METADATA), sort_keys=True) != json.dumps(plan(), sort_keys=True):
        raise ValueError('Demo plan differs from the fixed sample contract')
    for sample, (name, expected) in SAMPLES.items():
        if hashlib.sha256(read_bytes(root / name, MAX_BYTES)).hexdigest() != expected:
            raise ValueError('Saved demo sample changed')
    summary = read_json(root / 'summary.json', MAX_METADATA)
    if (type(summary) is not dict or type(summary.get('schema_version')) is not int or summary['schema_version'] != 1
            or summary.get('kind') != 'firmavex_offline_demo_result' or summary.get('status') != 'completed'
            or summary.get('atomic') is not False or summary.get('completed_cases') != 6
            or summary.get('measurement_mode') != 'real_firmware_and_simulation'):
        raise ValueError('Demo is not a completed real-observation archive')
    ready = read_json(root / 'preflight.json', MAX_METADATA)
    if type(ready) is not dict or ready.get('status') != 'ready':
        raise ValueError('Demo has no successful archived preflight')
    observations = []
    for declaration in CASES:
        check_cancel(cancel)
        observations.append(_case(root, declaration, ready))
    if summary.get('cases') != observations:
        raise ValueError('Summary or archived preflight disagrees')
    if _scan(root, cancel=cancel, sealing=sealing) != captured:
        raise ValueError('Demo changed during verification')
    if (read_bytes(inventory_path, MAX_METADATA, cancel_event=cancel) != inventory_bytes
            or path_state(checked_path(inventory_path)) != inventory_before):
        raise ValueError('Demo inventory changed during verification')
    return {'schema_version': 1, 'kind': 'firmavex_offline_demo_verification', 'status': 'verified',
            'completed_cases': 6, 'files_checked': len(captured['files']), 'atomic': False,
            'firmware_dispatched': False, 'scope': 'Saved bytes and declared receipt consistency; not execution authenticity or qualification.'}


def run(output, *, cancel_event=None, event_callback=None, timing_callback=None):
    """Run the fixed trusted sample plan once in a new private output directory."""
    if timing_callback is not None and not callable(timing_callback):
        raise ValueError('Timing callback must be callable.')
    root = _root(output, exists=False)
    if root.exists():
        raise ProductError('output_exists', 'Choose a fresh demo directory; no resume or overwrite is supported.')
    cancel = cancel_event if cancel_event is not None else threading.Event()
    check_cancel(cancel)
    ready = preflight(cancel_event=cancel)
    if ready['status'] != 'ready':
        raise ProductError('missing_dependency', 'Offline demo preflight failed. No output or guest execution was created.', ready)
    deadline = time.monotonic() + MAX_SECONDS
    root.mkdir(parents=True, mode=0o700, exist_ok=False)
    completed = []
    callback = event_callback or (lambda event: None)

    def invoke(command, payload, *, case=None, phase='prepare'):
        return _measured_invoke(command, payload, cancel=cancel, deadline=deadline,
                                timing_callback=timing_callback, case=case, phase=phase)

    try:
        _write(root / _INCOMPLETE, {'status': 'incomplete', 'automatic_resume': False})
        _write(root / 'plan.json', plan())
        _write(root / 'preflight.json', ready)
        for name in ('samples', 'runs', 'reports'):
            (root / name).mkdir()
        invoke('prepare_example', {'output_dir': str(root / 'samples/arm')})
        for profile, name in (('riscv32-virt', 'rv32'), ('verilog-icarus', 'hdl')):
            invoke('backend_prepare', {'profile': profile, 'output_dir': str(root / 'samples' / name)})
        data = _sample_bytes()
        (root / SAMPLES['hdl-invalid'][0]).write_bytes(data['hdl-invalid'])
        for declaration in CASES:
            check_cancel(cancel)
            name, sample, values, expected = declaration
            directory = str(root / 'runs' / name)
            report = str(root / 'reports' / name)
            if sample == 'arm':
                invoke('observe', {'config': str(root / 'samples/arm/project.json'), 'values': list(values), 'output_dir': directory}, case=name, phase='execute')
                invoke('inspect', {'run_dir': directory}, case=name, phase='inspect')
                invoke('export', {'run_dir': directory, 'output_dir': report}, case=name, phase='export')
            else:
                from firmavex.backends.api import Request, request_to_dict
                profile = 'riscv32-virt' if sample == 'rv32' else 'verilog-icarus'
                request = Request(profile, root / SAMPLES[sample][0], values)
                invoke('backend_execute', {'request': request_to_dict(request), 'output_dir': directory,
                    'trust': 'trusted_project' if sample == 'hdl-invalid' else 'trusted_example'}, case=name, phase='execute')
                invoke('backend_inspect', {'run_dir': directory}, case=name, phase='inspect')
                invoke('backend_export', {'run_dir': directory, 'output_dir': report}, case=name, phase='export')
            completed.append(_case(root, declaration, ready))
            callback({'type': 'demo_progress', 'phase': 'case_complete', 'case': name,
                      'completed_cases': len(completed), 'total_cases': 6})
        check_cancel(cancel)
        summary = {'schema_version': 1, 'kind': 'firmavex_offline_demo_result', 'status': 'completed',
                   'completed_cases': len(completed), 'cases': completed, 'atomic': False,
                   'measurement_mode': 'real_firmware_and_simulation',
                   'finished_at_utc': datetime.now(timezone.utc).isoformat(),
                   'limitations': 'Trusted installed tools/samples only; no hostile sandbox, hardware or native qualification.'}
        _write(root / 'summary.json', summary)
        inventory = _scan(root, cancel=cancel, sealing=True)
        _write(root / 'inventory.json', {'schema_version': 1, 'kind': 'firmavex_offline_demo_inventory', **inventory})
        _verify(root, cancel_event=cancel, sealing=True)
        check_cancel(cancel)
        if time.monotonic() >= deadline:
            raise ValueError('Offline demo deadline exceeded before sealing')
        result = {**summary, 'output': str(root)}
        checked_path(root / _INCOMPLETE).unlink()
        return result
    except BaseException as original:
        try:
            _write(root / 'FAILED.json', {'schema_version': 1, 'status': 'cancelled' if not isinstance(original, Exception) else 'failed',
                'completed_cases': len(completed), 'category': type(original).__name__,
                'message': 'Demo did not complete; preserve partial records and use a new directory.'})
        except BaseException as persistence:
            if isinstance(original, Exception) and not isinstance(persistence, Exception):
                raise
            original.add_note('Failure marker persistence failed: ' + type(persistence).__name__)
        raise


def _print_readiness(result):
    print('Runtime check only. No firmware or testbench was run.')
    if result['host'] != 'linux':
        print('The offline demo requires Linux.')
        return
    packages = []
    checks = (
        ('ARM Cortex-M3', 'qemu-system-arm', 'gdb-multiarch'),
        ('RISC-V RV32', 'qemu-system-misc', 'gdb-multiarch'),
        ('Verilog', 'iverilog'),
    )
    for profile, (label, *tools) in zip(PROFILES, checks, strict=True):
        ready = result['profiles'].get(profile, {}).get('ready') is True
        print(label, '— ready' if ready else '— check tools and compatibility')
        if not ready:
            packages.extend(tools)
    if packages:
        print('On Ubuntu 24.04, install any missing packages from trusted repositories:')
        print('sudo apt install', *dict.fromkeys(packages))
        print('Then retry the check. If blocked, run preflight without --summary for details.')
    else:
        print('Open FIRMAVEX Desktop and choose Guide to your first test (optional).')


def _print_progress(event):
    if event.get('phase') == 'case_complete':
        print(f"{event['completed_cases']}/{len(CASES)} checked {event['case']}", flush=True)


def _print_summary(command, result):
    if command == 'preflight':
        _print_readiness(result)
    elif result['status'] != {'run': 'completed', 'verify': 'verified'}[command]:
        raise ValueError('Unexpected demo outcome')
    elif command == 'run':
        # run() only returns after all observations and the saved inventory agree.
        print(f"All {result['completed_cases']} examples matched their expected outcomes.")
        print('The ARM failure, RV32 trigger and invalid Verilog output are intentional.')
        print('Open the reports folder inside your output directory to review each case.')
        print('These emulator and simulation results do not establish hardware safety.')
    else:
        print(f"Checked {result['files_checked']} saved files across {result['completed_cases']} examples.")
        print('The saved records agree. No firmware or testbench was run.')
        print('This check cannot authenticate the original execution.')


def _print_failure(command, exc):
    category = getattr(exc, 'category', None)
    if command == 'verify':
        print('Could not verify the saved demo. Keep the files and check that you selected the complete output folder.')
    elif command == 'run' and category == 'output_exists':
        print('That output folder already exists. Choose a new folder to run again or use verify to check the saved demo.')
    elif command == 'run' and category == 'missing_dependency':
        print('Runtime checks failed. Run firmavex-demo preflight --summary for setup guidance.')
    else:
        print('The check did not finish. Keep any partial output and check the Linux trial requirements.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    check = commands.add_parser('preflight', help='Probe trusted installed host tools; never install or execute guest inputs.')
    check.add_argument('--summary', action='store_true', help='Show readiness and Ubuntu setup steps instead of JSON.')
    execute = commands.add_parser('run', help='Run six fixed trusted observations in a fresh external directory.')
    execute.add_argument('--output', required=True)
    inspect = commands.add_parser('verify', help='Read-only saved archive consistency; no runtime probes or guest execution.')
    inspect.add_argument('output')
    execute.add_argument('--summary', action='store_true', help='Show progress and explain expected outcomes instead of JSON.')
    inspect.add_argument('--summary', action='store_true', help='Explain the saved-file check instead of printing JSON.')
    args = parser.parse_args(argv)
    try:
        if args.command == 'preflight':
            result = preflight()
        elif args.command == 'run':
            result = run(args.output, event_callback=_print_progress if args.summary else None)
        else:
            result = verify(args.output)
        if args.summary:
            _print_summary(args.command, result)
        else:
            print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0 if result.get('status') in {'ready', 'completed', 'verified'} else 1
    except KeyboardInterrupt:
        if args.summary:
            print('Cancelled. Keep any partial output. Nothing will restart automatically.')
            return 130
        print(json.dumps({'status': 'cancelled', 'message': 'Preserve partial output; no automatic retry.'}))
        return 130
    except (ProductError, OSError, ValueError) as exc:
        if args.summary:
            _print_failure(args.command, exc)
            return 1
        print(json.dumps({'status': 'failed', 'category': getattr(exc, 'category', type(exc).__name__),
                          'message': 'Demo/preflight verification failed. Preserve output and inspect the documented requirements.'}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())

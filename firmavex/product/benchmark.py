"""Fixed trusted Linux benchmark orchestration; never runtime qualification."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys
import threading
import time

from . import offline_demo as demo
from . import benchmark_records as records
from .file_state import path_state, handle_state
from .verification import check_cancel
from firmavex.backends.security import checked_path, read_bytes, artifact_name

MAX_ENTRIES = 2048
MAX_BYTES = 256 * 1024 * 1024
MAX_TRACE = 8 * 1024 * 1024
MAX_SECONDS = 1500
_ROOT_FILES = {'protocol.json', 'context-start.json', 'context-end.json',
               'measurements.jsonl', 'result.json', 'inventory.json'}
_SOURCE_FILES = ('firmavex/product/benchmark.py', 'firmavex/product/benchmark_records.py',
                 'firmavex/product/offline_demo.py', 'firmavex/product/supervisor.py',
                 'firmavex/product/runtime.py', 'firmavex/backends/engine.py',
                 'firmavex/backends/implementations.py', 'firmavex/backends/process.py',
                 'firmavex/backends/api.py', 'firmavex/backends/security.py')


def _relative_name(name):
    if type(name) is not str or not name or len(name) > 4096 or '\\' in name:
        raise ValueError('Unsafe benchmark relative name')
    parts = name.split('/')
    if len(parts) > 32:
        raise ValueError('Benchmark path exceeds component limit')
    folded = [part.casefold() for part in parts]
    if any(a == 'evidence' and b == 'windows-sandbox' for a, b in zip(folded, folded[1:])):
        raise ValueError('Protected evidence is not a benchmark archive entry')
    for part in parts:
        artifact_name(part)
    return name


def _file_identities(values):
    if type(values) is not dict or len(values) > MAX_ENTRIES:
        raise ValueError('Malformed benchmark identities')
    for name, value in values.items():
        _relative_name(name)
        if (type(value) is not dict or set(value) != {'sha256', 'size_bytes'}
                or type(value['sha256']) is not str or re.fullmatch('[0-9a-f]{64}', value['sha256']) is None
                or type(value['size_bytes']) is not int or not 0 <= value['size_bytes'] <= MAX_BYTES):
            raise ValueError('Malformed benchmark file identity')


def _context_record(value):
    if (type(value) is not dict or set(value) != {'schema_version', 'kind', 'source', 'host', 'consistency'}
            or type(value['schema_version']) is not int or value['schema_version'] != 1
            or value['kind'] != 'firmavex_trusted_benchmark_context'
            or _encoded(value['consistency']) != _encoded({'status': 'stable_observed', 'atomic': False})):
        raise ValueError('Malformed benchmark context')
    source = value['source']
    if type(source) is not dict or set(source) != {'application_version', 'pyelftools_version', 'git', 'selected_source_files'}:
        raise ValueError('Malformed benchmark source context')
    for key in ('application_version', 'pyelftools_version'):
        if type(source[key]) is not str or not source[key] or len(source[key]) > 200 or not source[key].isprintable() or any(c in source[key] for c in '/\\'):
            raise ValueError('Malformed version declaration')
    if type(source['selected_source_files']) is not dict or set(source['selected_source_files']) != set(_SOURCE_FILES):
        raise ValueError('Incomplete benchmark source identities')
    _file_identities(source['selected_source_files'])
    git = source['git']
    if git is not None:
        keys = {'revision', 'dirty_scoped', 'status_sha256', 'staged_diff_sha256', 'unstaged_diff_sha256', 'scope'}
        if (type(git) is not dict or set(git) != keys or type(git['revision']) is not str
                or re.fullmatch('[0-9a-f]{40}', git['revision']) is None or type(git['dirty_scoped']) is not bool
                or git['scope'] != 'Checkout excluding evidence/**; not a whole-filesystem snapshot.'):
            raise ValueError('Malformed benchmark Git declaration')
        for key in ('status_sha256', 'staged_diff_sha256', 'unstaged_diff_sha256'):
            if type(git[key]) is not str or re.fullmatch('[0-9a-f]{64}', git[key]) is None:
                raise ValueError('Malformed Git digest')
        empty = hashlib.sha256(b'').hexdigest()
        if ((not git['dirty_scoped'] and any(git[k] != empty for k in ('status_sha256', 'staged_diff_sha256', 'unstaged_diff_sha256')))
                or (git['dirty_scoped'] and git['status_sha256'] == empty)):
            raise ValueError('Contradictory Git dirty declaration')
    host = value['host']
    keys = {'system', 'release', 'architecture', 'python_version', 'python_implementation', 'logical_cpus',
            'affinity_cpus', 'reported_cpu_model', 'hypervisor_flag', 'visible_cgroup_cpu_max',
            'visible_cgroup_memory_max', 'physical_cpu_identity_verified', 'clock'}
    if type(host) is not dict or set(host) != keys or host['physical_cpu_identity_verified'] is not False:
        raise ValueError('Malformed benchmark host context')
    for key in ('system', 'release', 'architecture', 'python_version', 'python_implementation', 'reported_cpu_model'):
        if host[key] is None and key == 'reported_cpu_model':
            continue
        if type(host[key]) is not str or not host[key] or len(host[key]) > 512 or not host[key].isprintable() or any(c in host[key] for c in '/\\'):
            raise ValueError('Unsafe host description')
    for key in ('logical_cpus', 'affinity_cpus'):
        if host[key] is not None and (type(host[key]) is not int or not 0 < host[key] < 100000):
            raise ValueError('Malformed CPU count')
    if host['hypervisor_flag'] is not None and type(host['hypervisor_flag']) is not bool:
        raise ValueError('Malformed virtualization declaration')
    for key in ('visible_cgroup_cpu_max', 'visible_cgroup_memory_max'):
        if host[key] is not None and (type(host[key]) is not str or len(host[key]) > 80
                or re.fullmatch(r'(?:max|[0-9]+)(?: (?:max|[0-9]+))*', host[key]) is None):
            raise ValueError('Malformed visible cgroup limit')
    clock = host['clock']
    if (type(clock) is not dict or set(clock) != {'implementation', 'resolution_seconds', 'monotonic', 'adjustable'}
            or type(clock['implementation']) is not str or not clock['implementation'].isprintable()
            or len(clock['implementation']) > 200 or clock['monotonic'] is not True or clock['adjustable'] is not False
            or type(clock['resolution_seconds']) not in (int, float)
            or not math.isfinite(clock['resolution_seconds']) or clock['resolution_seconds'] <= 0):
        raise ValueError('Invalid monotonic clock declaration')


def _utc():
    return datetime.now(timezone.utc).isoformat()


def _encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate benchmark JSON field')
        result[key] = value
    return result


def _loads(data):
    return json.loads(data, object_pairs_hook=_pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite benchmark JSON')))


def _json(path, maximum=demo.MAX_METADATA):
    return _loads(read_bytes(path, maximum))


def _identity(path, cancel=None):
    path = checked_path(path)
    initial = path_state(path)
    total, digest = 0, hashlib.sha256()
    with path.open('rb') as stream:
        opened = handle_state(stream.fileno())
        while chunk := stream.read(1024 * 1024):
            check_cancel(cancel)
            total += len(chunk)
            if total > MAX_BYTES:
                raise ValueError('Benchmark file exceeds byte limit')
            digest.update(chunk)
        finished = handle_state(stream.fileno())
    if initial != opened or opened != finished or finished != path_state(checked_path(path)):
        raise ValueError('Benchmark file changed while hashing')
    return {'sha256': digest.hexdigest(), 'size_bytes': total}


def _scan(root, cancel=None, *, sealing=False):
    """Bounded explicit archive traversal; never follow archived absolute paths."""
    files, directories, pending, count, total = {}, [], [root], 0, 0
    while pending:
        check_cancel(cancel)
        folder = pending.pop()
        entries = []
        with os.scandir(checked_path(folder, directory=True)) as listing:
            for entry in listing:
                count += 1
                if count > MAX_ENTRIES:
                    raise ValueError('Benchmark inventory exceeds entry limit')
                entries.append(entry)
        for entry in sorted(entries, key=lambda e: e.name):
            p = Path(entry.path)
            name = p.relative_to(root).as_posix()
            _relative_name(name)
            if folder == root:
                if entry.name == 'INCOMPLETE.json' and sealing:
                    checked_path(p)
                    continue
                if entry.name == 'FAILED.json' or entry.name == 'INCOMPLETE.json':
                    raise ValueError('Benchmark is incomplete or failed')
                if entry.name not in _ROOT_FILES | {'rounds'}:
                    raise ValueError('Unexpected benchmark root entry')
            # Windows DirEntry.stat() reports st_nlink=0. Re-query the actual
            # path without following links; never interpret the cached zero as
            # an authoritative hard-link count or relax the single-link rule.
            kind = p.lstat()
            if folder == root / 'rounds' and (entry.name not in {'round-001', 'round-002', 'round-003'} or not stat.S_ISDIR(kind.st_mode)):
                raise ValueError('Unexpected benchmark repetition entry')
            if stat.S_ISDIR(kind.st_mode):
                checked_path(p, directory=True)
                if folder == root and entry.name != 'rounds':
                    raise ValueError('Unexpected benchmark root directory')
                if folder == root / 'rounds' and entry.name not in {'round-001', 'round-002', 'round-003'}:
                    raise ValueError('Unexpected benchmark repetition directory')
                directories.append(name)
                pending.append(p)
            elif stat.S_ISREG(kind.st_mode) and kind.st_nlink == 1:
                if p == root / 'inventory.json':
                    continue
                identity = _identity(p, cancel)
                total += identity['size_bytes']
                if total > MAX_BYTES:
                    raise ValueError('Benchmark archive exceeds byte limit')
                files[name] = identity
            else:
                raise ValueError('Unsafe benchmark entry')
    return {'files': files, 'directories': sorted(directories)}


def _source_context():
    code = Path(__file__).absolute().parents[2]
    sources = {name: _identity(code / name) for name in _SOURCE_FILES}
    git = None
    if (code / '.git').exists():
        executable = _git_executable()
        def command(*args):
            return subprocess.run([executable, '--no-optional-locks', '-C', str(code), *args], check=True,
                                  capture_output=True, timeout=10).stdout
        scope = ['--', '.', ':!evidence', ':!evidence/**']
        status = command('status', '--porcelain=v1', '-z', '--untracked-files=all', *scope)
        staged = command('diff', '--binary', '--no-ext-diff', '--no-textconv', '--cached', *scope)
        unstaged = command('diff', '--binary', '--no-ext-diff', '--no-textconv', *scope)
        if not status and (staged or unstaged):
            raise ValueError('Contradictory Git clean/diff state')
        git = {'revision': command('rev-parse', 'HEAD').decode('ascii').strip(),
               'dirty_scoped': bool(status),
               'status_sha256': hashlib.sha256(status).hexdigest(),
               'staged_diff_sha256': hashlib.sha256(staged).hexdigest(),
               'unstaged_diff_sha256': hashlib.sha256(unstaged).hexdigest(),
               'scope': 'Checkout excluding evidence/**; not a whole-filesystem snapshot.'}
    from firmavex import __version__
    import elftools
    return {'application_version': __version__, 'pyelftools_version': elftools.__version__,
            'git': git, 'selected_source_files': sources}


def _git_executable():
    selected = shutil.which('git')
    if selected is None:
        raise ValueError('Git is unavailable for the source checkout')
    path = Path(selected).resolve()
    checked_path(path.parent, directory=True)
    mode = path.lstat()
    # Host Git is an administrator-trusted metadata utility, not an admitted
    # workload/artifact. Git installations legitimately hard-link tool aliases.
    # Do not weaken checked_path's separate single-link artifact policy.
    if not stat.S_ISREG(mode.st_mode) or mode.st_mode & 0o022 or not os.access(path, os.X_OK):
        raise ValueError('Git must be a non-writable regular host executable')
    return str(path)


def _host_context():
    host = {'system': platform.system(), 'release': platform.release(),
            'architecture': platform.machine(), 'python_version': platform.python_version(),
            'python_implementation': platform.python_implementation(),
            'logical_cpus': os.cpu_count(), 'affinity_cpus': None,
            'reported_cpu_model': None, 'hypervisor_flag': None,
            'visible_cgroup_cpu_max': None, 'visible_cgroup_memory_max': None,
            'physical_cpu_identity_verified': False}
    if hasattr(os, 'sched_getaffinity'):
        host['affinity_cpus'] = len(os.sched_getaffinity(0))
    try:
        info = Path('/proc/cpuinfo').read_text()
        host['reported_cpu_model'] = next((s.split(':', 1)[1].strip()[:200]
                                          for s in info.splitlines() if s.startswith('model name')), None)
        host['hypervisor_flag'] = any(s.startswith('flags') and 'hypervisor' in s.split() for s in info.splitlines())
    except OSError:
        pass
    for name, key in [('cpu.max', 'visible_cgroup_cpu_max'), ('memory.max', 'visible_cgroup_memory_max')]:
        try:
            value = (Path('/sys/fs/cgroup') / name).read_text().strip()
            if len(value) <= 80 and all(part == 'max' or part.isdecimal() for part in value.split()):
                host[key] = value
        except OSError:
            pass
    clock = time.get_clock_info('monotonic')
    host['clock'] = {'implementation': clock.implementation, 'resolution_seconds': clock.resolution,
                     'monotonic': clock.monotonic, 'adjustable': clock.adjustable}
    return host


def _resources():
    try:
        import resource
        own, child = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
        return (own.ru_utime, own.ru_stime, child.ru_utime, child.ru_stime)
    except (ImportError, OSError):
        return None


def _resource_delta(before, after):
    keys = ('driver_user_seconds', 'driver_system_seconds',
            'reaped_children_user_seconds', 'reaped_children_system_seconds')
    values = [None] * 4 if before is None or after is None else [b - a for a, b in zip(before, after)]
    if any(v is not None and (not math.isfinite(v) or v < 0) for v in values):
        raise ValueError('Inconsistent resource counters')
    return {**dict(zip(keys, values)), 'peak_memory_bytes': None}


def _settings():
    from .example import example_configuration
    from firmavex.backends.api import Limits
    expected = records.plan()['execution_settings']
    if _encoded(example_configuration()) != _encoded(expected['arm_example_configuration']) or _encoded(asdict(Limits())) != _encoded(expected['backend_limits']):
        raise ValueError('Benchmark defaults differ from the fixed protocol')


def _append(stream, value):
    encoded = _encoded(value).replace(b'\n', b'') + b'\n'
    if len(encoded) > demo.MAX_METADATA or stream.tell() + len(encoded) > MAX_TRACE:
        raise ValueError('Benchmark trace exceeds its limit')
    stream.write(encoded)
    stream.flush()
    os.fsync(stream.fileno())


def verify(output, *, cancel_event=None):
    """Check saved records only; no version probe or archived executable launch."""
    return _verify(output, cancel_event=cancel_event)


def _verify(output, *, cancel_event=None, sealing=False):
    root = demo._read_root(output)
    check_cancel(cancel_event)
    inventory_path = checked_path(root / 'inventory.json')
    before = path_state(inventory_path)
    inventory_bytes = read_bytes(inventory_path, MAX_TRACE)
    inventory = _loads(inventory_bytes)
    if type(inventory) is not dict or set(inventory) != {'schema_version', 'kind', 'files', 'directories'} or inventory.get('schema_version') != 1 or type(inventory.get('schema_version')) is not int or inventory.get('kind') != 'firmavex_trusted_benchmark_inventory':
        raise ValueError('Malformed benchmark inventory')
    _file_identities(inventory['files'])
    if type(inventory['directories']) is not list or len(inventory['directories']) > MAX_ENTRIES or any(type(p) is not str for p in inventory['directories']) or len(set(inventory['directories'])) != len(inventory['directories']):
        raise ValueError('Malformed benchmark directories')
    for name in inventory['directories']:
        _relative_name(name)
    scanned = _scan(root, cancel_event, sealing=sealing)
    if scanned != {k: inventory[k] for k in ('files', 'directories')}:
        raise ValueError('Benchmark inventory mismatch')
    if _encoded(_json(root / 'protocol.json')) != _encoded(records.plan()):
        raise ValueError('Benchmark protocol differs from its fixed declaration')
    context = _json(root / 'context-start.json')
    _context_record(context)
    if _encoded(context) != _encoded(_json(root / 'context-end.json')):
        raise ValueError('Inconsistent benchmark provenance')
    result = _json(root / 'result.json')
    if type(result) is not dict or set(result) != {'schema_version', 'kind', 'status', 'protocol_sha256', 'rounds', 'summary'} or type(result['schema_version']) is not int or result['schema_version'] != 1 or result['kind'] != 'firmavex_trusted_benchmark_result' or result['status'] != 'completed' or result['protocol_sha256'] != hashlib.sha256(_encoded(records.plan())).hexdigest():
        raise ValueError('Malformed benchmark completion record')
    summary = records.validate_rounds(result['rounds'])
    if _encoded(result['summary']) != _encoded(summary):
        raise ValueError('Benchmark summary contradicts raw observations')
    trace = read_bytes(root / 'measurements.jsonl', MAX_TRACE)
    expected = []
    for row in result['rounds']:
        check_cancel(cancel_event)
        directory = root / row['directory']
        if records.collect_cases(directory, cancel_event=cancel_event) != [
                {k: v for k, v in case.items() if k != 'execute_command_wall_ns'} for case in row['cases']]:
            raise ValueError('Benchmark observations contradict retained execution records')
        expected.extend({'kind': 'command_timing', 'repetition': row['repetition'], 'record': event} for event in row['commands'])
        expected.append({'kind': 'round_measurement', 'record': row})
    if _encoded([_loads(line) for line in trace.splitlines()]) != _encoded(expected):
        raise ValueError('Benchmark trace is incomplete or inconsistent')
    if (_scan(root, cancel_event, sealing=sealing) != scanned
            or read_bytes(inventory_path, MAX_TRACE) != inventory_bytes
            or path_state(checked_path(inventory_path)) != before):
        raise ValueError('Benchmark archive changed during verification')
    return {'verification': 'passed', 'completed_rounds': 3, 'completed_cases': 18,
            'atomic': False, 'scope': 'Saved record/hash consistency; not publisher or execution authenticity.'}


def run(output, *, cancel_event=None, event_callback=None):
    """Execute exactly the fixed real plan, once, retaining failure evidence."""
    if not sys.platform.startswith('linux'):
        raise ValueError('Trusted benchmarking execution requires Linux; no native gate is bypassed')
    if event_callback is not None and not callable(event_callback):
        raise ValueError('Benchmark progress callback must be callable')
    root = demo._root(output, exists=False)
    if root.exists():
        raise ValueError('Choose a fresh benchmark directory; no overwrite or resume')
    cancel = cancel_event if cancel_event is not None else threading.Event()
    check_cancel(cancel)
    _settings()
    context = {'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_context',
               'source': _source_context(), 'host': _host_context(),
               'consistency': {'status': 'stable_observed', 'atomic': False}}
    _context_record(context)
    root.mkdir(parents=True, mode=0o700, exist_ok=False)
    rounds = []
    deadline = time.monotonic() + MAX_SECONDS
    try:
        demo._write(root / 'INCOMPLETE.json', {'status': 'incomplete', 'automatic_resume': False})
        demo._write(root / 'protocol.json', records.plan())
        demo._write(root / 'context-start.json', context)
        (root / 'rounds').mkdir()
        with (root / 'measurements.jsonl').open('xb') as trace:
            for repetition in range(1, 4):
                check_cancel(cancel)
                if time.monotonic() >= deadline:
                    raise ValueError('Benchmark admission deadline exceeded')
                directory = f'rounds/round-{repetition:03d}'
                commands = []
                def measured(event):
                    commands.append(event)
                    _append(trace, {'kind': 'command_timing', 'repetition': repetition, 'record': event})
                started_utc, resources_before = _utc(), _resources()
                started = time.monotonic_ns()
                demo.run(root / directory, cancel_event=cancel, timing_callback=measured)
                wall_ns = time.monotonic_ns() - started
                resources = _resource_delta(resources_before, _resources())
                finished_utc = _utc()
                cases = records.collect_cases(root / directory, cancel_event=cancel)
                for case in cases:
                    matched = [e for e in commands if e['case'] == case['id'] and e['phase'] == 'execute']
                    if len(matched) != 1:
                        raise ValueError('Missing execution timing')
                    case['execute_command_wall_ns'] = matched[0]['elapsed_ns']
                row = {'repetition': repetition, 'directory': directory, 'wall_ns': wall_ns,
                       'started_at_utc': started_utc, 'finished_at_utc': finished_utc,
                       'resources': resources, 'commands': commands, 'cases': cases}
                records.validate_round(row)
                _append(trace, {'kind': 'round_measurement', 'record': row})
                rounds.append(row)
                if event_callback is not None:
                    event_callback({'type': 'benchmark_progress', 'completed_rounds': repetition,
                                    'total_rounds': 3})
        check_cancel(cancel)
        _settings()
        end_context = {**context, 'source': _source_context(), 'host': _host_context()}
        demo._write(root / 'context-end.json', end_context)
        if _encoded(end_context) != _encoded(context):
            raise ValueError('Benchmark source, Git or host state changed during execution')
        result = {'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_result', 'status': 'completed',
                  'protocol_sha256': hashlib.sha256(_encoded(records.plan())).hexdigest(),
                  'rounds': rounds, 'summary': records.validate_rounds(rounds)}
        demo._write(root / 'result.json', result)
        demo._write(root / 'inventory.json', {'schema_version': 1, 'kind': 'firmavex_trusted_benchmark_inventory',
                                             **_scan(root, cancel, sealing=True)})
        _verify(root, cancel_event=cancel, sealing=True)
        check_cancel(cancel)
        if time.monotonic() >= deadline:
            raise ValueError('Benchmark deadline exceeded before sealing')
        checked_path(root / 'INCOMPLETE.json').unlink()
        return result
    except BaseException as original:
        try:
            category = getattr(original, 'category', '')
            category = category if type(category) is str and re.fullmatch('[a-z_]{1,64}', category) else type(original).__name__
            demo._write(root / 'FAILED.json', {'schema_version': 1,
                        'status': 'cancelled' if not isinstance(original, Exception) else 'failed',
                        'completed_rounds': len(rounds), 'category': category,
                        'message': 'Preserve partial evidence; no automatic rerun or missing-data reconstruction.'})
        except BaseException as persistence:
            if isinstance(original, Exception) and not isinstance(persistence, Exception):
                raise
            try:
                original.add_note('Failure marker persistence failed: ' + type(persistence).__name__[:80])
            except BaseException as note_error:
                if isinstance(original, Exception) and not isinstance(note_error, Exception):
                    raise
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description='Fixed trusted Linux benchmarks; no runtime qualification')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('plan', help='Print the fixed protocol without executing tools')
    for name in ('run', 'verify'):
        p = commands.add_parser(name)
        p.add_argument('directory', type=Path, help='Fresh output for run; existing archive for read-only verify')
    args = parser.parse_args(argv)
    try:
        result = records.plan() if args.command == 'plan' else (run(args.directory) if args.command == 'run' else verify(args.directory))
        print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
        return 0
    except KeyboardInterrupt:
        print('Benchmark interrupted; retain partial evidence. No retry was performed.', file=sys.stderr)
        return 130
    except Exception as exc:
        print('Benchmark failed: ' + type(exc).__name__ + '; retain evidence and inspect the local record.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())

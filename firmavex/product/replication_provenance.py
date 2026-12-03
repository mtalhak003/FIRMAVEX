"""Bounded static replication evidence; never execute or authenticate supplied files.

Observable consistency is not an atomic snapshot or a hostile-filesystem
containment boundary. Host independence remains an out-of-band review claim.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct

from firmavex.backends.security import checked_path, read_bytes
from . import offline_demo as demo
from .file_state import handle_state, path_state
from .verification import check_cancel

MAX_JSON = 1024 * 1024
MAX_BINARY = 128 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
ROLES = ('qemu_arm', 'qemu_rv32', 'gdb_arm', 'gdb_rv32', 'iverilog', 'vvp')
REFERENCE_HOST = 'batch53-debian-developer'
_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')


def _spelling(raw):
    if (type(raw) is not str or not raw or len(raw) > 4096
            or any(ord(c) < 32 or ord(c) == 127 for c in raw)):
        raise ValueError('Unsafe provenance path spelling')
    parts = [part.casefold() for part in raw.replace('\\', '/').split('/') if part and part != '.']
    if '..' in parts:
        raise ValueError('Provenance traversal is unsupported')
    if any(a == 'evidence' and b == 'windows-sandbox' for a, b in zip(parts, parts[1:])):
        raise ValueError('Protected evidence is not a provenance input')


def location(value, *, directory=False, exists=True):
    """Check explicit local input spelling before filesystem access; no resolve()."""
    if not isinstance(value, (str, Path)):
        raise ValueError('Provenance input must be an ordinary path')
    raw = str(value)
    _spelling(raw)
    if os.name == 'nt':
        raw = demo._windows_archive_spelling(raw)
    elif '\\' in raw:
        raise ValueError('Use an ordinary native provenance path')
    expanded = Path(raw).expanduser().absolute()
    _spelling(str(expanded))
    return checked_path(expanded, directory=directory, exists=exists)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate provenance JSON field')
        result[key] = value
    return result


def read_json(path, limit=MAX_JSON, *, cancel_event=None):
    if type(limit) is not int or not 0 < limit <= MAX_JSON:
        raise ValueError('Invalid provenance metadata limit')
    check_cancel(cancel_event)
    data = read_bytes(location(path), limit, cancel_event=cancel_event)
    try:
        value = json.loads(data.decode('utf-8'), object_pairs_hook=_pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite provenance JSON')))
    except RecursionError as error:
        raise ValueError('Provenance JSON nesting exceeds limit') from error
    pending, nodes = [(value, 0)], 0
    while pending:
        check_cancel(cancel_event)
        item, depth = pending.pop()
        nodes += 1
        if nodes > 10000 or depth > 32:
            raise ValueError('Provenance JSON complexity exceeds limit')
        if type(item) is float and not math.isfinite(item):
            raise ValueError('Nonfinite provenance JSON number')
        if type(item) is dict:
            pending.extend((child, depth + 1) for child in item.values())
        elif type(item) is list:
            pending.extend((child, depth + 1) for child in item)
    check_cancel(cancel_event)
    return value


def _format(header, required):
    if not header.startswith(b'\x7fELF'):
        if required:
            raise ValueError('Native binary requires an ELF header')
        return {'kind': 'script' if header.startswith(b'#!') else 'other'}
    if len(header) < 16 or header[4] not in (1, 2) or header[5] not in (1, 2) or header[6] != 1:
        raise ValueError('Malformed native ELF header')
    length = 52 if header[4] == 1 else 64
    if len(header) < length:
        raise ValueError('Truncated native ELF header')
    order = '<' if header[5] == 1 else '>'
    kind, machine, version = struct.unpack_from(order + 'HHI', header, 16)
    declared = struct.unpack_from(order + 'H', header, 40 if header[4] == 1 else 52)[0]
    if kind not in (2, 3) or machine == 0 or version != 1 or declared != length:
        raise ValueError('Invalid native ELF executable header')
    return {'kind': 'elf_header', 'class_bits': 32 if header[4] == 1 else 64,
            'byte_order': 'little' if header[5] == 1 else 'big', 'machine': machine}


class _Budget:
    def __init__(self, remaining):
        self.remaining = remaining

    def consume(self, count):
        if count > self.remaining:
            raise ValueError('Aggregate provenance read byte limit exceeded')
        self.remaining -= count


@contextmanager
def _stream(path, flags):
    fd = os.open(path, flags)
    stream, primary = None, None
    try:
        stream = os.fdopen(fd, 'rb', buffering=0)
        yield stream
    except BaseException as error:
        primary = error
        raise
    finally:
        try:
            os.close(fd) if stream is None else stream.close()
        except BaseException as cleanup:
            if primary is None or (isinstance(primary, Exception) and not isinstance(cleanup, Exception)):
                raise
            try:
                primary.add_note('Provenance descriptor cleanup failed: ' + type(cleanup).__name__[:80])
            except BaseException as note:
                if isinstance(primary, Exception) and not isinstance(note, Exception):
                    raise


def file_record(path, *, elf=False, maximum=MAX_BINARY, cancel_event=None, _budget=None):
    """Hash exact bytes twice and compare observable identities; no file launch.

    ELF output describes only a bounded static header, not loader compatibility,
    native execution capability, signature trust or dependency closure.
    """
    if type(elf) is not bool or type(maximum) is not int or not 0 < maximum <= MAX_BINARY:
        raise ValueError('Invalid provenance file capture policy')
    check_cancel(cancel_event)
    selected = location(path)
    before = path_state(selected)
    if before[2] > maximum:
        raise ValueError('Provenance file exceeds byte limit')
    flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NONBLOCK', 0)
    with _stream(selected, flags) as stream:
        raw = os.fstat(stream.fileno())
        if not stat.S_ISREG(raw.st_mode):
            raise ValueError('Provenance input changed to an unsafe file')
        opened = handle_state(stream.fileno())
        if before != opened or opened[2] > maximum:
            raise ValueError('Provenance file changed before reading')
        size = opened[2]
        if _budget is not None and 2 * size > _budget.remaining:
            raise ValueError('Aggregate provenance read byte limit exceeded')

        def capture(keep_header):
            digest, remaining, header = hashlib.sha256(), size, bytearray()
            while remaining:
                check_cancel(cancel_event)
                chunk = stream.read(min(1024 * 1024, remaining))
                if not chunk:
                    raise ValueError('Provenance file changed while reading')
                if _budget is not None:
                    _budget.consume(len(chunk))
                remaining -= len(chunk)
                if keep_header and len(header) < 64:
                    header.extend(chunk[:64 - len(header)])
                digest.update(chunk)
            check_cancel(cancel_event)
            return digest.hexdigest(), bytes(header)

        digest, header = capture(True)
        middle = handle_state(stream.fileno())
        stream.seek(0)
        reread, _ = capture(False)
        finished = handle_state(stream.fileno())
    if (before != middle or middle != finished or finished != path_state(location(selected))
            or digest != reread):
        raise ValueError('Provenance file changed during capture')
    check_cancel(cancel_event)
    return {'sha256': digest, 'size_bytes': size, 'format': _format(header, elf)}


def _object(value, fields, kind):
    if (type(value) is not dict or set(value) != set(fields)
            or type(value.get('schema_version')) is not int or value['schema_version'] != 1
            or value.get('kind') != kind):
        raise ValueError('Malformed provenance manifest')


def _snapshot(path, cancel):
    selected = location(path)
    before = path_state(selected)
    value = read_json(selected, cancel_event=cancel)
    if path_state(location(selected)) != before:
        raise ValueError('Provenance manifest changed during capture')
    return selected, before, value


def _unchanged(snapshot, cancel):
    selected, before, value = snapshot
    observed = read_json(selected, cancel_event=cancel)
    if (json.dumps(observed, sort_keys=True, allow_nan=False) != json.dumps(value, sort_keys=True, allow_nan=False)
            or path_state(location(selected)) != before):
        raise ValueError('Provenance manifest changed during capture')


def tool_inventory(manifest_path, *, cancel_event=None):
    """Capture explicitly declared files only; never discover or execute tools."""
    check_cancel(cancel_event)
    snapshot = _snapshot(manifest_path, cancel_event)
    value = snapshot[2]
    _object(value, ('schema_version', 'kind', 'tools'), 'firmavex_replication_tool_files')
    if type(value['tools']) is not dict or set(value['tools']) != set(ROLES):
        raise ValueError('Incomplete provenance role declaration')
    # Reserve the maximum initial/final manifest rereads. File reads below
    # consume the remaining budget, including both per-file passes and rechecks.
    budget = _Budget(MAX_TOTAL - 4 * MAX_JSON)
    captured, rows, complete = {}, {}, True
    for role in ROLES:
        check_cancel(cancel_event)
        declaration = value['tools'][role]
        fields = ('selected_path', 'native_binary_path', 'package_receipt_path')
        if (type(declaration) is not dict or set(declaration) != set(fields)
                or any(item is not None and type(item) is not str for item in declaration.values())):
            raise ValueError('Malformed provenance tool declaration')
        row = {'state': 'observed', 'selected': None, 'native_binary': None, 'package_receipt': None,
               'selected_binary_binding': 'not_assessed', 'publisher_authentication': 'not_assessed',
               'dependency_closure': 'not_established', 'version': 'not_observed'}
        for key, target, required, maximum in (
                ('selected_path', 'selected', False, MAX_BINARY),
                ('native_binary_path', 'native_binary', True, MAX_BINARY),
                ('package_receipt_path', 'package_receipt', False, MAX_JSON)):
            path = declaration[key]
            if path is None:
                row['state'], complete = 'incomplete', False
                continue
            try:
                selected = location(path)
            except FileNotFoundError:
                row['state'], complete = 'incomplete', False
                continue
            before_state = path_state(selected)
            if selected in captured:
                record, captured_state = captured[selected]
                if before_state != captured_state:
                    raise ValueError('Tool file changed across inventory capture')
                if record['size_bytes'] > maximum:
                    raise ValueError('Provenance file exceeds byte limit')
                if required and record['format']['kind'] != 'elf_header':
                    raise ValueError('Native binary requires an ELF header')
            else:
                record = file_record(selected, elf=required, maximum=maximum,
                                     cancel_event=cancel_event, _budget=budget)
                if path_state(location(selected)) != before_state:
                    raise ValueError('Tool file changed across inventory capture')
                captured[selected] = record, before_state
            if target == 'package_receipt' and not record['size_bytes']:
                raise ValueError('Supplied package receipt is empty')
            row[target] = record
        if row['selected'] is not None and row['native_binary'] is not None:
            row['selected_binary_binding'] = ('same_identity' if row['selected'] == row['native_binary']
                                               else 'operator_declared')
        rows[role] = row
    for path, (before, state) in captured.items():
        if (path_state(location(path)) != state
                or file_record(path, maximum=MAX_BINARY, cancel_event=cancel_event, _budget=budget) != before
                or path_state(location(path)) != state):
            raise ValueError('Tool file changed across inventory capture')
    _unchanged(snapshot, cancel_event)
    return {'schema_version': 1, 'kind': 'firmavex_replication_static_tool_inventory',
            'state': 'observed' if complete else 'incomplete', 'tools': rows,
            'consistency': {'status': 'stable_observed', 'atomic': False},
            'scope': 'Static file/header identities only; no versions, publisher authentication or dependency closure.'}


def _identifier(value, *, empty=False):
    if type(value) is not str or (not value and not empty) or (value and _ID.fullmatch(value) is None):
        raise ValueError('Invalid public review identifier')
    return value


def host_review(path, *, cancel_event=None):
    """Record supplied review documentation without authenticating its claims."""
    result = {'attestation_recorded': False, 'state': 'missing',
              'physical_independence_verified': False, 'reviewer_id': None,
              'reference_host': REFERENCE_HOST, 'candidate_host': None,
              'review_reference': None, 'evidence_identity': None,
              'scope': 'Supplied out-of-band review claim; not machine-authenticated independence.'}
    check_cancel(cancel_event)
    if path is None:
        return result
    try:
        selected = location(path)
    except FileNotFoundError:
        return result
    snapshot = _snapshot(selected, cancel_event)
    value = snapshot[2]
    fields = ('schema_version', 'kind', 'status', 'authorization', 'scope', 'reviewer_id',
              'reference_host', 'candidate_host', 'review_reference', 'evidence_path')
    _object(value, fields, 'firmavex_replication_host_review')
    if (value['status'] not in ('pending', 'reviewed') or type(value['status']) is not str
            or type(value['authorization']) is not bool or type(value['scope']) is not str
            or value['reference_host'] != REFERENCE_HOST):
        raise ValueError('Malformed host review state')
    for name in ('reviewer_id', 'candidate_host', 'review_reference'):
        _identifier(value[name], empty=value['status'] == 'pending')
    if value['status'] == 'pending':
        if value['authorization'] or value['scope'] != 'unreviewed' or value['evidence_path'] is not None:
            raise ValueError('Contradictory pending host review')
    else:
        if (not value['authorization'] or value['scope'] != 'physical_host'
                or value['candidate_host'] == REFERENCE_HOST or type(value['evidence_path']) is not str):
            raise ValueError('Reviewed host needs explicit authorization and documentary evidence')
        evidence_path = location(value['evidence_path'])
        before = path_state(evidence_path)
        evidence = file_record(evidence_path, maximum=MAX_JSON, cancel_event=cancel_event)
        if not evidence['size_bytes']:
            raise ValueError('Reviewed host documentary evidence is empty')
        _unchanged(snapshot, cancel_event)
        if (path_state(location(evidence_path)) != before
                or file_record(evidence_path, maximum=MAX_JSON, cancel_event=cancel_event) != evidence
                or path_state(location(evidence_path)) != before):
            raise ValueError('Review evidence changed during capture')
        result.update(attestation_recorded=True, state='operator_supplied_review',
                      reviewer_id=value['reviewer_id'], candidate_host=value['candidate_host'],
                      review_reference=value['review_reference'], evidence_identity=evidence)
    _unchanged(snapshot, cancel_event)
    return result

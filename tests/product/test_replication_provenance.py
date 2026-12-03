"""Synthetic static files and review claims; no execution or host independence."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import threading

import pytest

from firmavex.product import replication_provenance as provenance


def elf_bytes(bits=64, order='little', machine=62):
    size, cls = (64, 2) if bits == 64 else (52, 1)
    data = bytearray(size)
    data[:7] = b'\x7fELF' + bytes((cls, 1 if order == 'little' else 2, 1))
    prefix = '<' if order == 'little' else '>'
    struct.pack_into(prefix + 'HHI', data, 16, 3, machine, 1)
    struct.pack_into(prefix + 'H', data, 52 if bits == 64 else 40, size)
    return bytes(data)


def write_json(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')
    return path


def declarations(path=None, receipt=None):
    return {'schema_version': 1, 'kind': 'firmavex_replication_tool_files', 'tools': {
        role: {'selected_path': str(path) if path else None,
               'native_binary_path': str(path) if path else None,
               'package_receipt_path': str(receipt) if receipt else None}
        for role in provenance.ROLES}}


def review(status='pending', evidence=None):
    return {'schema_version': 1, 'kind': 'firmavex_replication_host_review',
            'status': status, 'authorization': status == 'reviewed',
            'scope': 'physical_host' if status == 'reviewed' else 'unreviewed',
            'reviewer_id': 'operator-1' if status == 'reviewed' else '',
            'reference_host': provenance.REFERENCE_HOST,
            'candidate_host': 'separately-reviewed-host' if status == 'reviewed' else '',
            'review_reference': 'review-001' if status == 'reviewed' else '',
            'evidence_path': str(evidence) if evidence else None}


@pytest.mark.parametrize('value', [None, True, 1, '', '../never-read', 'a\\b', 'a\x00b'],
                         ids=['none', 'bool', 'integer', 'empty', 'traversal', 'backslash', 'nul'])
def test_unsafe_spelling_is_rejected_without_filesystem_access(monkeypatch, value):
    monkeypatch.setattr(provenance, 'checked_path', lambda *a, **k: pytest.fail('Invalid spelling accessed files'))
    with pytest.raises(ValueError):
        provenance.location(value)


@pytest.mark.parametrize('value', [
    '/never-created/evidence/windows-sandbox/file',
    '/never-created/EVIDENCE/WINDOWS-SANDBOX/file',
    '/never-created/evidence/./windows-sandbox/file',
    '/never-created/evidence//windows-sandbox/file',
    r'C:\never-created\evidence\windows-sandbox\file',
], ids=['plain', 'case', 'dot', 'separator', 'windows'])
def test_protected_components_never_reach_filesystem_access(monkeypatch, value):
    monkeypatch.setattr(provenance, 'checked_path', lambda *a, **k: pytest.fail('Protected spelling accessed files'))
    with pytest.raises(ValueError, match='Protected'):
        provenance.location(value)


def test_home_expansion_is_checked_before_filesystem_access(monkeypatch):
    monkeypatch.setattr(Path, 'expanduser', lambda path: Path('/never-created/evidence/windows-sandbox/file'))
    monkeypatch.setattr(provenance, 'checked_path', lambda *a, **k: pytest.fail('Expanded protected path accessed files'))
    with pytest.raises(ValueError):
        provenance.location('~/supplied')


def test_actual_single_file_is_readonly_with_no_process_launch(tmp_path, monkeypatch, capsys):
    path = tmp_path / 'private-token-never-publish.bin'
    raw = b'private contents never published\n'
    path.write_bytes(raw)
    before = path.read_bytes()
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Static provenance launched a process'))
    output = provenance.file_record(path)
    assert output == {'sha256': hashlib.sha256(raw).hexdigest(), 'size_bytes': len(raw), 'format': {'kind': 'other'}}
    assert 'private-token' not in json.dumps(output) and 'private contents' not in json.dumps(output)
    assert path.read_bytes() == before and list(tmp_path.iterdir()) == [path]
    assert capsys.readouterr().out == ''


@pytest.mark.parametrize('bits,order,machine', [(32, 'little', 3), (64, 'little', 62),
                                              (64, 'big', 183)], ids=['elf32', 'elf64', 'big-endian'])
def test_native_file_capture_reports_header_without_execution_claim(tmp_path, bits, order, machine):
    path = tmp_path / 'synthetic.elf'
    raw = elf_bytes(bits, order, machine)
    path.write_bytes(raw)
    result = provenance.file_record(path, elf=True)
    assert result['format'] == {'kind': 'elf_header', 'class_bits': bits, 'byte_order': order, 'machine': machine}
    assert result['sha256'] == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize('change', ['magic', 'class', 'endian', 'ident-version', 'type', 'machine',
                                  'version', 'header-size', 'truncated'], ids=str)
def test_malformed_native_elf_is_rejected(tmp_path, change):
    raw = bytearray(elf_bytes())
    if change == 'magic': raw[:4] = b'#!sh'
    elif change == 'class': raw[4] = 0
    elif change == 'endian': raw[5] = 0
    elif change == 'ident-version': raw[6] = 0
    elif change == 'type': struct.pack_into('<H', raw, 16, 1)
    elif change == 'machine': struct.pack_into('<H', raw, 18, 0)
    elif change == 'version': struct.pack_into('<I', raw, 20, 0)
    elif change == 'header-size': struct.pack_into('<H', raw, 52, 63)
    else: raw = raw[:40]
    path = tmp_path / 'synthetic.elf'; path.write_bytes(raw)
    with pytest.raises(ValueError, match='ELF'):
        provenance.file_record(path, elf=True)


def test_script_is_classified_separately_from_native_binary(tmp_path):
    path = tmp_path / 'wrapper'
    path.write_bytes(b'#!/bin/sh\n# synthetic fixture, never executed\n')
    assert provenance.file_record(path)['format'] == {'kind': 'script'}
    with pytest.raises(ValueError, match='ELF'):
        provenance.file_record(path, elf=True)


@pytest.mark.parametrize('maximum', [True, 0, -1, provenance.MAX_BINARY + 1], ids=['bool', 'zero', 'negative', 'oversized'])
def test_invalid_file_limits_fail_before_open(tmp_path, maximum):
    with pytest.raises(ValueError):
        provenance.file_record(tmp_path / 'never-created', maximum=maximum)


def test_file_byte_cap_and_observable_change_during_processing(tmp_path, monkeypatch):
    path = tmp_path / 'capture'
    path.write_bytes(b'abc')
    assert provenance.file_record(path, maximum=3)['size_bytes'] == 3
    with pytest.raises(ValueError, match='byte limit'):
        provenance.file_record(path, maximum=2)
    original = hashlib.sha256

    class Changing:
        def __init__(self): self.digest = original()
        def update(self, data):
            self.digest.update(data)
            path.write_bytes(b'changed length while hashing')
        def hexdigest(self): return self.digest.hexdigest()

    monkeypatch.setattr(provenance.hashlib, 'sha256', Changing)
    with pytest.raises(ValueError, match='changed'):
        provenance.file_record(path)


def test_precancellation_does_not_access_inputs(tmp_path, monkeypatch):
    cancel = threading.Event(); cancel.set()
    monkeypatch.setattr(provenance, 'location', lambda *a, **k: pytest.fail('Cancelled operation accessed inputs'))
    for operation in (provenance.file_record, provenance.read_json, provenance.tool_inventory, provenance.host_review):
        with pytest.raises(KeyboardInterrupt): operation(tmp_path / 'never-read', cancel_event=cancel)


def test_symlink_and_hardlink_inputs_fail_closed(tmp_path):
    source = tmp_path / 'original'; source.write_bytes(b'original')
    linked = tmp_path / 'hardlink'
    os.link(source, linked)
    with pytest.raises(ValueError): provenance.file_record(linked)
    assert source.read_bytes() == b'original'
    source.unlink()
    target = tmp_path / 'target'; target.write_bytes(b'unchanged')
    try: source.symlink_to(target)
    except OSError as error: pytest.skip('Host symlink fixture unavailable: ' + type(error).__name__)
    with pytest.raises(ValueError): provenance.file_record(source)
    assert target.read_bytes() == b'unchanged'


@pytest.mark.parametrize('raw', [b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}',
                               b'{"x":1e999}', b'{"x":', b'\xff'],
                         ids=['duplicate', 'nan', 'inf', 'overflow-float', 'broken', 'encoding'])
def test_strict_json_rejects_malformed_metadata(tmp_path, raw):
    path = tmp_path / 'metadata.json'; path.write_bytes(raw)
    with pytest.raises(ValueError): provenance.read_json(path)


def test_json_size_and_depth_are_bounded(tmp_path):
    path = tmp_path / 'metadata.json'; path.write_bytes(b' ' * (provenance.MAX_JSON + 1))
    with pytest.raises(ValueError, match='byte limit'): provenance.read_json(path)
    path.write_bytes(b'[' * 34 + b'0' + b']' * 34)
    with pytest.raises(ValueError, match='complexity'): provenance.read_json(path)


def test_inventory_templates_remain_missing_not_zero_or_proven(tmp_path):
    path = write_json(tmp_path / 'tools.json', declarations())
    result = provenance.tool_inventory(path)
    assert result['state'] == 'incomplete'
    assert set(result['tools']) == set(provenance.ROLES)
    assert all(row['selected'] is row['native_binary'] is row['package_receipt'] is None
               for row in result['tools'].values())
    assert all(row['version'] == 'not_observed' for row in result['tools'].values())


def test_inventory_deduplicates_same_files_and_never_claims_authenticity(tmp_path, monkeypatch):
    native = tmp_path / 'private-native-file'; native.write_bytes(elf_bytes())
    receipt = tmp_path / 'private-receipt'; receipt.write_bytes(b'supplied receipt, not publisher proof')
    manifest = write_json(tmp_path / 'tools.json', declarations(native, receipt))
    original = provenance.file_record
    calls = []

    def tracked(*a, **k):
        calls.append(Path(a[0]))
        return original(*a, **k)

    monkeypatch.setattr(provenance, 'file_record', tracked)
    result = provenance.tool_inventory(manifest)
    assert len(calls) == 4  # Two distinct files; initial capture and consistency recheck.
    assert result['state'] == 'observed' and result['consistency'] == {'status': 'stable_observed', 'atomic': False}
    assert all(row['selected_binary_binding'] == 'same_identity' for row in result['tools'].values())
    assert all(row['publisher_authentication'] == 'not_assessed' and row['dependency_closure'] == 'not_established'
               and row['version'] == 'not_observed' for row in result['tools'].values())
    assert str(tmp_path) not in json.dumps(result) and 'private-receipt' not in json.dumps(result)


def test_wrapper_to_binary_relationship_remains_operator_declared(tmp_path):
    native = tmp_path / 'native'; native.write_bytes(elf_bytes())
    wrapper = tmp_path / 'wrapper'; wrapper.write_bytes(b'#!/bin/sh\n# not executed\n')
    value = declarations(native)
    for row in value['tools'].values(): row['selected_path'] = str(wrapper)
    result = provenance.tool_inventory(write_json(tmp_path / 'tools.json', value))
    assert result['state'] == 'incomplete'  # Package receipts were not supplied.
    assert all(row['selected_binary_binding'] == 'operator_declared' for row in result['tools'].values())


def test_explicit_empty_package_receipt_cannot_complete_inventory(tmp_path):
    native = tmp_path / 'native'; native.write_bytes(elf_bytes())
    receipt = tmp_path / 'receipt'; receipt.write_bytes(b'')
    manifest = write_json(tmp_path / 'tools.json', declarations(native, receipt))
    with pytest.raises(ValueError, match='receipt is empty'):
        provenance.tool_inventory(manifest)


def test_missing_file_is_missing_but_malformed_native_file_is_rejected(tmp_path):
    manifest = write_json(tmp_path / 'tools.json', declarations(tmp_path / 'not-present'))
    assert provenance.tool_inventory(manifest)['state'] == 'incomplete'
    invalid = tmp_path / 'not-elf'; invalid.write_bytes(b'not a native binary')
    write_json(manifest, declarations(invalid))
    with pytest.raises(ValueError, match='ELF'): provenance.tool_inventory(manifest)


@pytest.mark.parametrize('change', ['bool-schema', 'extra-role', 'shared-gdb', 'bad-field', 'bool-path'], ids=str)
def test_inventory_contract_rejects_inconsistent_declarations(tmp_path, change):
    value = declarations()
    if change == 'bool-schema': value['schema_version'] = True
    elif change == 'extra-role': value['tools']['unknown'] = {}
    elif change == 'shared-gdb': value['tools']['gdb'] = value['tools'].pop('gdb_arm')
    elif change == 'bad-field': value['tools']['gdb_arm']['extra'] = 'no'
    else: value['tools']['gdb_rv32']['selected_path'] = True
    with pytest.raises(ValueError): provenance.tool_inventory(write_json(tmp_path / 'tools.json', value))


def test_inventory_rejects_same_bytes_with_observable_metadata_change(tmp_path, monkeypatch):
    native = tmp_path / 'native'; native.write_bytes(elf_bytes())
    manifest = write_json(tmp_path / 'tools.json', declarations(native))
    original, changed = provenance.file_record, []

    def mutate(path, **kwargs):
        result = original(path, **kwargs)
        if not changed:
            changed.append(True)
            state = native.stat()
            os.utime(native, ns=(state.st_atime_ns, state.st_mtime_ns + 1_000_000_000))
        return result

    monkeypatch.setattr(provenance, 'file_record', mutate)
    with pytest.raises(ValueError, match='changed across'): provenance.tool_inventory(manifest)


def test_inventory_rejects_manifest_change_during_file_capture(tmp_path, monkeypatch):
    native = tmp_path / 'native'; native.write_bytes(elf_bytes())
    manifest = write_json(tmp_path / 'tools.json', declarations(native))
    original, changed = provenance.file_record, []

    def mutate(path, **kwargs):
        result = original(path, **kwargs)
        if not changed:
            changed.append(True)
            altered = declarations(); altered['tools']['gdb_arm']['selected_path'] = str(native)
            write_json(manifest, altered)
        return result

    monkeypatch.setattr(provenance, 'file_record', mutate)
    with pytest.raises(ValueError, match='manifest changed'): provenance.tool_inventory(manifest)


def test_typed_json_alias_change_is_rejected_even_with_constant_identity_fixture(tmp_path, monkeypatch):
    manifest = write_json(tmp_path / 'metadata.json', {'authorization': True})
    monkeypatch.setattr(provenance, 'path_state', lambda *a, **k: (1, 2, 3, 4, 5))
    snapshot = provenance._snapshot(manifest, None)
    write_json(manifest, {'authorization': 1})
    with pytest.raises(ValueError, match='manifest changed'):
        provenance._unchanged(snapshot, None)


def test_aggregate_budget_counts_initial_and_consistency_reads(tmp_path, monkeypatch):
    native = tmp_path / 'native'; native.write_bytes(elf_bytes())
    receipt = tmp_path / 'receipt'; receipt.write_bytes(b'123')
    manifest = write_json(tmp_path / 'tools.json', declarations(native, receipt))
    required = 4 * (len(native.read_bytes()) + len(receipt.read_bytes()))
    monkeypatch.setattr(provenance, 'MAX_TOTAL', 4 * provenance.MAX_JSON + required)
    assert provenance.tool_inventory(manifest)['state'] == 'observed'
    monkeypatch.setattr(provenance, 'MAX_TOTAL', 4 * provenance.MAX_JSON + required - 1)
    with pytest.raises(ValueError, match='Aggregate'): provenance.tool_inventory(manifest)


def test_pending_and_missing_reviews_cannot_establish_independence(tmp_path):
    assert provenance.host_review(None)['state'] == 'missing'
    assert provenance.host_review(tmp_path / 'absent.json')['state'] == 'missing'
    result = provenance.host_review(write_json(tmp_path / 'review.json', review()))
    assert result['state'] == 'missing' and result['attestation_recorded'] is False
    assert result['physical_independence_verified'] is False


def test_review_is_explicitly_supplied_claim_not_machine_verified_independence(tmp_path, monkeypatch):
    evidence = tmp_path / 'private-note'; evidence.write_bytes(b'operator-provided review text')
    manifest = write_json(tmp_path / 'review.json', review('reviewed', evidence))
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Host review launched a process'))
    result = provenance.host_review(manifest)
    assert result['state'] == 'operator_supplied_review' and result['attestation_recorded'] is True
    assert result['physical_independence_verified'] is False
    assert result['evidence_identity']['sha256'] == hashlib.sha256(evidence.read_bytes()).hexdigest()
    assert str(tmp_path) not in json.dumps(result) and 'private-note' not in json.dumps(result)


@pytest.mark.parametrize('field,value', [('authorization', 1), ('authorization', False),
                                       ('scope', 'container'), ('reviewer_id', ''),
                                       ('reviewer_id', 'private/token=secret'),
                                       ('candidate_host', provenance.REFERENCE_HOST),
                                       ('reference_host', 'unrelated'), ('evidence_path', None)],
                         ids=['bool-alias', 'unauthorized', 'container', 'no-reviewer', 'unsafe-id',
                              'same-host', 'wrong-reference', 'no-document'])
def test_reviewed_claim_needs_complete_noncontradictory_documentation(tmp_path, field, value):
    evidence = tmp_path / 'note'; evidence.write_bytes(b'operator note')
    record = review('reviewed', evidence); record[field] = value
    with pytest.raises(ValueError): provenance.host_review(write_json(tmp_path / 'review.json', record))


def test_pending_review_cannot_carry_approval_or_read_supplied_document(tmp_path, monkeypatch):
    value = review(); value['evidence_path'] = '/never-created/private-note'
    manifest = write_json(tmp_path / 'review.json', value)
    monkeypatch.setattr(provenance, 'file_record', lambda *a, **k: pytest.fail('Pending review accessed document'))
    with pytest.raises(ValueError, match='pending'): provenance.host_review(manifest)


def test_empty_review_document_is_not_an_attestation(tmp_path):
    evidence = tmp_path / 'empty'; evidence.write_bytes(b'')
    manifest = write_json(tmp_path / 'review.json', review('reviewed', evidence))
    with pytest.raises(ValueError, match='empty'):
        provenance.host_review(manifest)


@pytest.mark.parametrize('original,cleanup,expected', [
    (KeyboardInterrupt('original'), OSError('close'), KeyboardInterrupt),
    (ValueError('ordinary'), SystemExit(27), SystemExit),
], ids=['original-cancel', 'cleanup-control'])
def test_descriptor_failure_cleanup_preserves_control_flow(tmp_path, monkeypatch, original, cleanup, expected):
    path = tmp_path / 'input'; path.write_bytes(b'fixture')
    close = os.close
    closed = []

    def broken_fdopen(*a, **k): raise original
    def broken_close(fd):
        close(fd); closed.append(fd)
        raise cleanup

    monkeypatch.setattr(provenance.os, 'fdopen', broken_fdopen)
    monkeypatch.setattr(provenance.os, 'close', broken_close)
    with pytest.raises(expected) as caught:
        provenance.file_record(path)
    assert caught.value is (original if expected is type(original) else cleanup)
    assert len(closed) == 1
    with pytest.raises(OSError): os.fstat(closed[0])

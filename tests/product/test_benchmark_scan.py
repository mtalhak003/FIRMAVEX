"""Portable archive metadata regressions; no runtime or benchmark execution."""
import hashlib
import os
from pathlib import Path
import threading
from types import SimpleNamespace

import pytest

from firmavex.product import benchmark as bench


def cached_entries(monkeypatch, *, links):
    """Model documented Windows cached metadata, on the actual host's files."""
    original = bench.os.scandir

    class Entry:
        def __init__(self, item):
            self.name, self.path = item.name, item.path

        def stat(self, *, follow_symlinks=False):
            current = Path(self.path).lstat()
            return SimpleNamespace(st_mode=current.st_mode, st_nlink=links)

    class Listing:
        def __init__(self, path):
            self.source = original(path)

        def __enter__(self):
            return (Entry(item) for item in self.source)

        def __exit__(self, *error):
            self.source.close()

    monkeypatch.setattr(bench.os, 'scandir', Listing)


@pytest.mark.parametrize('cached_links', [0, 99], ids=['windows-zero', 'stale-nonzero'])
def test_cached_link_counts_do_not_override_fresh_regular_file_identity(tmp_path, monkeypatch, cached_links):
    payload = b'unchanged binary bytes\r\n\x00'
    (tmp_path / 'protocol.json').write_bytes(payload)
    cached_entries(monkeypatch, links=cached_links)
    assert bench._scan(tmp_path) == {'directories': [], 'files': {
        'protocol.json': {'sha256': hashlib.sha256(payload).hexdigest(), 'size_bytes': len(payload)}}}


def test_cached_single_link_cannot_admit_a_real_hardlink(tmp_path, monkeypatch):
    original = tmp_path / 'original'
    original.write_bytes(b'do not read this through its alias')
    root = tmp_path / 'archive'
    root.mkdir()
    os.link(original, root / 'protocol.json')
    cached_entries(monkeypatch, links=1)
    monkeypatch.setattr(bench, '_identity', lambda *a, **k: pytest.fail('Hardlink reached byte reading'))
    with pytest.raises(ValueError, match='Unsafe benchmark entry'):
        bench._scan(root)
    assert original.read_bytes() == b'do not read this through its alias'


def test_reparse_directory_is_rejected_before_descendant_enumeration(tmp_path, monkeypatch):
    target = tmp_path / 'rounds'
    target.mkdir()
    original = Path.lstat

    def reparse(path, *args, **kwargs):
        value = original(path, *args, **kwargs)
        if path == target:
            return SimpleNamespace(st_mode=value.st_mode, st_nlink=value.st_nlink,
                                   st_file_attributes=0x400)
        return value

    monkeypatch.setattr(Path, 'lstat', reparse)
    with pytest.raises(ValueError, match='reparse'):
        bench._scan(tmp_path)


@pytest.mark.parametrize('size', [2, 3, 4], ids=['below-cap', 'exact-cap', 'above-cap'])
def test_fresh_file_byte_limit_boundaries(tmp_path, monkeypatch, size):
    (tmp_path / 'protocol.json').write_bytes(b'x' * size)
    monkeypatch.setattr(bench, 'MAX_BYTES', 3)
    cached_entries(monkeypatch, links=0)
    if size > 3:
        with pytest.raises(ValueError, match='byte limit'):
            bench._scan(tmp_path)
    else:
        assert bench._scan(tmp_path)['files']['protocol.json']['size_bytes'] == size


def test_aggregate_byte_limit_is_preserved_with_zero_cached_links(tmp_path, monkeypatch):
    (tmp_path / 'protocol.json').write_bytes(b'123')
    (tmp_path / 'context-start.json').write_bytes(b'456')
    monkeypatch.setattr(bench, 'MAX_BYTES', 5)
    cached_entries(monkeypatch, links=0)
    with pytest.raises(ValueError, match='archive exceeds byte limit'):
        bench._scan(tmp_path)


def test_inventory_count_limit_prevents_byte_reading(tmp_path, monkeypatch):
    (tmp_path / 'protocol.json').write_bytes(b'123')
    (tmp_path / 'context-start.json').write_bytes(b'456')
    monkeypatch.setattr(bench, 'MAX_ENTRIES', 1)
    cached_entries(monkeypatch, links=0)
    monkeypatch.setattr(bench, '_identity', lambda *a, **k: pytest.fail('Count overflow reached byte reading'))
    with pytest.raises(ValueError, match='entry limit'):
        bench._scan(tmp_path)


def test_precancelled_scan_never_enumerates_a_directory(tmp_path, monkeypatch):
    cancel = threading.Event()
    cancel.set()
    monkeypatch.setattr(bench.os, 'scandir', lambda *a, **k: pytest.fail('Cancelled scan enumerated files'))
    with pytest.raises(KeyboardInterrupt):
        bench._scan(tmp_path, cancel)


@pytest.mark.parametrize('error', [KeyboardInterrupt('cancel'), SystemExit(23)], ids=['cancel', 'exit'])
def test_readonly_benchmark_root_control_flow_is_not_reclassified(tmp_path, monkeypatch, error):
    def stop(value):
        assert value == tmp_path
        raise error

    monkeypatch.setattr(bench.demo, '_read_root', stop)
    monkeypatch.setattr(bench, 'checked_path', lambda *a, **k: pytest.fail('Cancelled reader inspected files'))
    with pytest.raises(type(error)) as caught:
        bench.verify(tmp_path)
    assert caught.value is error


@pytest.mark.parametrize('name', [
    'evidence/windows-sandbox',
    'rounds/round-001/evidence/windows-sandbox/never-read',
    'rounds/round-003/EVIDENCE/WINDOWS-SANDBOX',
], ids=['direct', 'nested', 'case-alias'])
def test_protected_relative_names_are_refused_without_filesystem_access(monkeypatch, name):
    monkeypatch.setattr(Path, 'lstat', lambda *a, **k: pytest.fail('Protected spelling accessed metadata'))
    with pytest.raises(ValueError, match='Protected evidence'):
        bench._relative_name(name)

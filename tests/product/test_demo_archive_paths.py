"""Read-only native archive spelling; no runtime or Windows execution proof."""
from pathlib import Path
import subprocess

import pytest

from firmavex.product import offline_demo as demo


@pytest.mark.parametrize('raw,expected', [
    (r'C:\Users\Developer\FIRMAVEX results\archive', 'C:/Users/Developer/FIRMAVEX results/archive'),
    ('d:/Results/native archive/', 'd:/Results/native archive'),
    (r'E:\Results/mixed\archive', 'E:/Results/mixed/archive'),
], ids=['native-separators', 'forward-separators', 'mixed-separators'])
def test_windows_archive_spelling_is_pure_and_preserves_ordinary_locations(monkeypatch, raw, expected):
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **k: pytest.fail('Pure spelling validation accessed files'))
    assert demo._windows_archive_spelling(raw) == expected


@pytest.mark.parametrize('raw', [
    '', None, True, 1, 'C:relative', r'\rooted-relative', r'relative\archive', '~/archive',
    r'\\server\share\archive', '//server/share/archive', r'\\?\C:\archive', r'\\.\C:\archive',
    'C:/archive:data', 'C:/one/../archive', 'C:/one/./archive', 'C:/archive.', 'C:/archive ',
    'C:/ARCHIV~1', 'C:/nul', 'C:/one/COM1.log', 'C:/one/conin$', 'C:/one/lpt².txt',
    'C:/bad<name', 'C:/bad|name', 'C:/bad?name', 'C:/bad*name', 'C:/bad"name',
    'C:/bad\x00name', 'C:/bad\x7fname', 'C:/' + 'x' * 4097,
], ids=['empty', 'none', 'bool', 'integer', 'drive-relative', 'root-relative', 'relative', 'home',
        'unc', 'forward-unc', 'extended-device', 'device', 'ads', 'parent', 'dot', 'trailing-dot',
        'trailing-space', 'short-alias', 'reserved', 'reserved-extension', 'console', 'reserved-unicode',
        'angle', 'pipe', 'question', 'wildcard', 'quote', 'nul', 'delete', 'oversized'])
def test_windows_unsafe_archive_spellings_are_rejected_without_filesystem_access(monkeypatch, raw):
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **k: pytest.fail('Unsafe spelling accessed files'))
    with pytest.raises(ValueError):
        demo._windows_archive_spelling(raw)


@pytest.mark.parametrize('raw', [
    r'C:\private\evidence\windows-sandbox\archive',
    'C:/private/EVIDENCE/WINDOWS-SANDBOX/archive',
    'C:/private/evidence/./windows-sandbox/archive',
    r'C:\private\evidence\\windows-sandbox\archive',
], ids=['native', 'case', 'dot-alias', 'separator-alias'])
def test_windows_protected_spelling_is_rejected_by_pure_validation(monkeypatch, raw):
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **k: pytest.fail('Protected spelling accessed files'))
    with pytest.raises(ValueError, match='Protected'):
        demo._windows_archive_spelling(raw)


def test_read_root_accepts_native_existing_directory_without_processes_or_writes(tmp_path, monkeypatch):
    archive = tmp_path / 'read-only archive with spaces'
    archive.mkdir()
    sentinel = archive / 'keep.bin'
    sentinel.write_bytes(b'unchanged controlled fixture')
    before = sentinel.read_bytes()
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Reading an archive launched a process'))
    assert demo._read_root(archive) == archive
    assert sentinel.read_bytes() == before
    assert list(archive.iterdir()) == [sentinel]


@pytest.mark.parametrize('value', [None, True, 1, ''], ids=['none', 'bool', 'integer', 'empty'])
def test_invalid_read_root_never_reaches_filesystem_checks(monkeypatch, value):
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **k: pytest.fail('Invalid root accessed files'))
    with pytest.raises(ValueError):
        demo._read_root(value)


def test_read_root_preserves_protected_and_source_location_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **k: pytest.fail('Forbidden root accessed files'))
    with pytest.raises(ValueError, match='Protected'):
        demo._read_root(tmp_path / 'evidence' / 'windows-sandbox' / 'never-created')
    with pytest.raises(ValueError, match='outside'):
        demo._read_root(Path(demo.__file__).parent / 'never-created')


def test_read_root_preserves_shared_symlink_rejection(tmp_path):
    target = tmp_path / 'controlled archive'
    target.mkdir()
    sentinel = target / 'keep.bin'
    sentinel.write_bytes(b'unchanged')
    alias = tmp_path / 'linked archive'
    try:
        alias.symlink_to(target, target_is_directory=True)
    except OSError as error:
        pytest.skip('Host symlink creation unavailable: ' + type(error).__name__)
    with pytest.raises(ValueError, match='Symlink|reparse'):
        demo._read_root(alias)
    assert sentinel.read_bytes() == b'unchanged'


def test_demo_verifier_uses_read_only_root_and_preserves_control_flow(tmp_path, monkeypatch):
    cancellation = KeyboardInterrupt('controlled cancellation')
    def cancelled(value):
        assert value == tmp_path
        raise cancellation
    monkeypatch.setattr(demo, '_read_root', cancelled)
    monkeypatch.setattr(demo, 'checked_path', lambda *a, **k: pytest.fail('Cancelled verifier read files'))
    with pytest.raises(KeyboardInterrupt) as caught:
        demo.verify(tmp_path)
    assert caught.value is cancellation

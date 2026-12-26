"""Read-only Linux demo package checks using synthetic data."""
import json
import stat
import subprocess
import zipfile

import pytest

from tests.product.test_artifact_member_integrity import digest, packed
from tools import verify_linux_demo as demo


def _rows():
    payloads = [(name, ('synthetic ' + name).encode()) for name in demo.PAYLOADS]
    sums = ''.join(f'{digest(data)}  {name}\n' for name, data in payloads).encode()
    return [*payloads, ('SHA256SUMS', sums)]


@pytest.mark.parametrize('method', [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED])
def test_demo_zip_read_only_exact_inventory(tmp_path, method, monkeypatch, capsys):
    path = tmp_path / 'private path.zip'
    data = packed(_rows()[::-1], compression=method)
    path.write_bytes(data)
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **kw: pytest.fail('Launched subprocess'))
    assert demo.main(['--archive', str(path), '--archive-sha256', digest(data)]) == 0
    raw = capsys.readouterr().out
    assert 'private path' not in raw
    result = json.loads(raw)
    assert result['status'] == 'integrity_matched' and result['archive_sha256'] == digest(data)
    assert result['all_member_crc_checked'] and result['read_only']
    assert not any(result[k] for k in ('publisher_authenticated', 'installation_tested', 'production_qualified'))
    assert result['members'] == {name: {'sha256': digest(content), 'size_bytes': len(content)}
                                 for name, content in _rows()}
    assert list(tmp_path.iterdir()) == [path] and path.read_bytes() == data


@pytest.mark.parametrize('kind', ['extra', 'missing', 'directory', 'duplicate', 'alias', 'traversal',
                                  'link', 'wrong_version', 'empty', 'tamper', 'bad_crc', 'truncated',
                                  'sum_alias', 'sum_extra', 'sum_missing', 'sum_order', 'sum_crlf'])
def test_independently_pinned_zip_still_requires_intact_demo(tmp_path, kind):
    rows = _rows()
    wheel, data = rows[0]
    if kind == 'extra':
        rows.append(('other', b'x'))
    elif kind == 'missing':
        rows.pop()
    elif kind == 'directory':
        rows.append(('empty/', b''))
    elif kind == 'duplicate':
        rows[1] = rows[0]
    elif kind == 'alias':
        rows[0] = (wheel.upper(), data)
    elif kind == 'traversal':
        rows[0] = ('../outside', data)
    elif kind == 'link':
        entry = zipfile.ZipInfo(wheel)
        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
        rows[0] = (entry, data)
    elif kind == 'wrong_version':
        rows[0] = ('firmavex_desktop-9-py3-none-any.whl', data)
    elif kind in {'empty', 'tamper'}:
        rows[0] = (wheel, b'' if kind == 'empty' else data + b'x')
    elif kind.startswith('sum_'):
        name, sums = rows[-1]
        lines = sums.splitlines(keepends=True)
        rows[-1] = (name, {'sum_alias': sums.replace(b'README.md', b'./README.md'),
                           'sum_extra': sums + lines[0], 'sum_missing': b''.join(lines[1:]),
                           'sum_order': b''.join(reversed(lines)), 'sum_crlf': sums.replace(b'\n', b'\r\n')}[kind])
    raw = packed(rows)
    if kind == 'bad_crc':
        raw = raw.replace(b'synthetic', b'SYNTHETIC', 1)
    if kind == 'truncated':
        raw = raw[:-1]
    path = tmp_path / 'demo.zip'
    path.write_bytes(raw)
    result = demo.verify(path, expected_sha256=digest(raw))
    assert result['status'] == 'blocked' and result['failure']
    assert 'members' not in result
    assert path.read_bytes() == raw


def test_refuse_outer_digest_before_parsing(tmp_path, monkeypatch, capsys):
    path = tmp_path / 'demo.zip'
    path.write_bytes(packed(_rows()))
    monkeypatch.setattr(demo, '_check_members', lambda data: pytest.fail('Parsed before matching digest'))
    assert demo.main(['--archive', str(path), '--archive-sha256', '0' * 64]) == 2
    assert json.loads(capsys.readouterr().out)['failure'] == 'archive_digest_mismatch'


def test_refuse_changed_archive_before_return(tmp_path, monkeypatch):
    path = tmp_path / 'demo.zip'
    data = packed(_rows())
    path.write_bytes(data)
    check = demo._check_members

    def replace(raw):
        path.write_bytes(b'changed test archive')
        return check(raw)

    monkeypatch.setattr(demo, '_check_members', replace)
    assert demo.verify(path, expected_sha256=digest(data))['status'] == 'blocked'


def test_refuse_invalid_digest_and_protected_path_before_access(monkeypatch):
    monkeypatch.setattr(demo.integrity, '_snapshot', lambda *a: pytest.fail('Attempted file access'))
    assert demo.verify('demo.zip', expected_sha256='A' * 64)['failure'] == 'invalid_archive_digest'
    result = demo.verify('evidence/windows-sandbox/never-open.zip', expected_sha256='0' * 64)
    assert result['failure'] == 'unsafe_archive_path'

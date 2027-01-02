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


@pytest.mark.parametrize('bad_pin', [True, False])
def test_install_stops_before_writing_or_starting_pip(tmp_path, monkeypatch, bad_pin):
    from tools import install_linux_trial as trial
    rows = _rows()
    if not bad_pin:
        rows[0] = (rows[0][0], b'tampered wheel')
    data = packed(rows)
    path = tmp_path / 'demo.zip'
    path.write_bytes(data)
    monkeypatch.setattr(trial.tempfile, 'mkdtemp', lambda **kw: pytest.fail('Created trial'))
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: pytest.fail('Started installer'))
    with pytest.raises(ValueError, match='integrity check failed'):
        trial.install(path, '0' * 64 if bad_pin else digest(data), wheelhouse=None, download=True)


@pytest.mark.parametrize('offline', [True, False])
def test_install_consumes_only_verified_wheel_and_requires_hashes(tmp_path, monkeypatch, offline):
    from tools import install_linux_trial as trial
    home = tmp_path.resolve()
    path = home / 'demo.zip'
    data = packed(_rows())
    path.write_bytes(data)
    verify = trial._verify_snapshot

    def changed_after_check(*args, **kwargs):
        result = verify(*args, **kwargs)
        path.write_bytes(b'untrusted replacement')
        return result

    calls = []
    monkeypatch.setattr(trial, '_verify_snapshot', changed_after_check)
    monkeypatch.setattr(trial.Path, 'home', lambda: home)
    monkeypatch.setenv('PYTHONPATH', 'unexpected')
    monkeypatch.setattr(subprocess, 'run', lambda args, **kw: calls.append((args, kw)))
    root = trial.install(path, digest(data), wheelhouse=home if offline else None, download=not offline)
    name, wheel = _rows()[0]
    assert root.parent == home and list(root.iterdir()) == [root / name]
    assert (root / name).read_bytes() == wheel
    create, deps, app, check, smoke = [args for args, _ in calls]
    assert create[1:4] == ('-I', '-m', 'venv')
    assert '--require-hashes' in deps and '--only-binary=:all:' in deps and deps[-1] == str(trial.LOCK)
    assert ('--no-index' in deps) == ('--find-links' in deps) == offline
    assert app[-4:] == ('--no-index', '--no-deps', '--no-compile', str(root / name))
    assert check[-1] == 'check'
    assert smoke == (str(root / 'venv' / 'bin' / 'firmavex-desktop'), '--smoke-test')
    for _, options in calls:
        assert options['check'] and options['cwd'] == root and options['timeout'] <= 300
        assert 'PYTHONPATH' not in options['env'] and options['env']['QT_QPA_PLATFORM'] == 'offscreen'


def test_bundled_setup_is_repeatable_and_reads_only_locked_payloads(tmp_path):
    from tools.build_linux_setup import build, SOURCES
    from tools.install_linux_trial import LOCK

    root = tmp_path.resolve()
    wheel = root / demo.PAYLOADS[0]
    wheel.write_bytes(b'identity check only')
    (root / 'private.log').write_text('private')
    first = root / 'first.pyz'
    second = root / 'second.pyz'
    revision = 'f' * 40
    assert build(wheel, revision, first) == build(wheel, revision, second) == digest(first.read_bytes())
    with zipfile.ZipFile(first) as package:
        assert sorted(package.namelist()) == sorted([
            *SOURCES, '__main__.py', 'tools/__init__.py', LOCK.name, wheel.name])
        assert package.read(LOCK.name) == LOCK.read_bytes()
        assert package.read(wheel.name) == wheel.read_bytes()
    with pytest.raises((FileExistsError, ValueError)):
        build(wheel, revision, first)
    assert first.read_bytes() == second.read_bytes()
    with pytest.raises(ValueError):
        build(wheel, "not a fixed revision", root / 'bad.pyz')
    assert not (root / 'bad.pyz').exists()


def test_setup_info_outside_checkout_needs_no_packages_and_catches_changed_payloads(tmp_path):
    import sys
    from tools.build_linux_setup import build
    from tools.install_linux_trial import LOCK

    root = tmp_path.resolve()
    wheel = root / demo.PAYLOADS[0]
    wheel.write_bytes(b'never execute this fake wheel')
    script = root / 'setup with spaces.pyz'
    build(wheel, '9' * 40, script)
    def info(path, flags='-IS'):
        return subprocess.run([sys.executable, flags, str(path), '--info'], cwd=root,
                              capture_output=True, text=True, timeout=20)
    observed = info(script)
    assert observed.returncode == 0, observed.stderr
    assert '9' * 40 in observed.stdout and digest(wheel.read_bytes()) in observed.stdout
    assert info(script, '-I').returncode != 0
    for member in (wheel.name, LOCK.name):
        changed = root / (member + '.pyz')
        with zipfile.ZipFile(script) as package, zipfile.ZipFile(changed, 'x') as output:
            for item in package.namelist():
                data = package.read(item)
                if item == member:
                    data = bytes([data[0] ^ 1]) + data[1:]
                output.writestr(item, data)
        rejected = info(changed)
        assert rejected.returncode == 1 and 'checksum failed' in rejected.stderr
    assert not list(root.glob('firmavex-trial-*'))


def test_installer_prints_quoted_opt_in_example_commands(tmp_path, capsys):
    import shlex
    from tools import install_linux_trial

    root = tmp_path / "user's trial & results"
    install_linux_trial._instructions(root)
    lines = capsys.readouterr().out.splitlines()
    demo = str(root / 'venv' / 'bin' / 'firmavex-demo')
    output = str(root / 'demo')
    assert shlex.split(lines[-3]) == [demo, 'preflight', '--summary']
    assert shlex.split(lines[-1]) == [
        demo, 'run', '--summary', '--output', output, '&&', demo, 'verify', '--summary', output]
    assert not root.exists()


@pytest.mark.parametrize('index,bad', [
    (0, 'A' * 40), (1, '0'), (1, '1\n::warning::oops'), (2, 'a' * 63), (3, 'b' * 64 + "'"),
])
def test_setup_summary_rejects_invalid_identifiers(index, bad):
    from tools.linux_setup_summary import render

    pins = ['9' * 40, '1234', 'a' * 64, 'b' * 64]
    pins[index] = bad
    with pytest.raises(ValueError):
        render(*pins)


@pytest.mark.parametrize('case', ['ok', 'wrong_zip', 'wrong_installer', 'extra', 'renamed', 'missing'])
def test_generated_download_check_only_writes_verified_bytes(tmp_path, case):
    import os
    import sys
    from tools.linux_setup_summary import render

    home = tmp_path / "operator's home"
    home.mkdir()
    revision = 'a' * 40
    archive = tmp_path / f'firmavex-linux-setup-{revision}.zip'
    filename = 'FIRMAVEX-Setup.pyz'
    payload = b'raise SystemExit("Do not run downloaded code")'
    with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED) as package:
        package.writestr('../other' if case == 'renamed' else filename, payload)
        if case == 'extra':
            package.writestr('extra', b'not allowed')
    original = archive.read_bytes()
    if case == 'wrong_zip':
        archive.write_bytes(b'not a ZIP')
    if case == 'missing':
        archive.rename(tmp_path / 'other.zip')
    summary = render(revision, '1234', digest(original), digest(b'changed' if case == 'wrong_installer' else payload))
    snippet = summary.split("python3 -IS - <<'PY'\n", 1)[1].split("\nPY\n", 1)[0]
    proc = subprocess.run([sys.executable, '-IS', '-'], input=snippet, text=True,
                          cwd=tmp_path, capture_output=True, timeout=15,
                          env=dict(os.environ, HOME=str(home), USERPROFILE=str(home)))
    if case != 'ok':
        assert proc.returncode != 0 and not list(home.iterdir())
        assert not (tmp_path / 'other').exists() and 'Verified installer folder' not in proc.stdout
        if case == 'wrong_zip':
            assert 'ZIP mismatch' in proc.stderr and 'BadZipFile' not in proc.stderr
        return
    assert proc.returncode == 0, proc.stderr
    folder, = home.iterdir()
    assert list(folder.iterdir()) == [folder / filename]
    assert (folder / filename).read_bytes() == payload and archive.read_bytes() == original
    assert str(folder) in proc.stdout
    if os.name == 'posix':
        assert stat.S_IMODE(folder.stat().st_mode) == 0o700

"""Offline fixtures for the compact Linux installation audit."""
import base64
import hashlib
import io
import json
import sys
import zipfile

import pytest

from tools import linux_trial_inventory as audit


def wheel(filename, site, *, omitted=False, wrong_hash=False, extra_row=False):
    name, version, *_ = filename.split('-')
    info = f'{name}-{version}.dist-info'
    members = {
        f'{info}/METADATA': f'Name: {name}\nVersion: {version}\nLicense: MIT\n'.encode(),
        f'{name}/module.py': b'raise AssertionError("must never import trial code")',
    }
    if name == 'pyside6_essentials':
        members[f'{name}/helper'] = b'\x7fELFtest'
    else:
        members[f'{info}/licenses/Third-party.txt'] = b'sample notice'
    entries = []
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as package:
        for member, payload in members.items():
            path = site / member
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            package.writestr(member, payload)
            digest = hashlib.sha256(b'other' if wrong_hash else payload).digest()
            encoded = base64.urlsafe_b64encode(digest).decode().rstrip('=')
            entries.append(f'{member},sha256={encoded},{len(payload)}')
        if omitted:
            entries.pop()
        if extra_row:
            entries.append(entries[0])
        record = f'{info}/RECORD'
        package.writestr(record, '\n'.join([*entries, record + ',,']))
    return buf.getvalue()


@pytest.fixture
def trial(tmp_path, monkeypatch):
    root = tmp_path.resolve() / 'private trial'
    site = root / 'venv' / 'lib' / f'python{sys.version_info.major}.{sys.version_info.minor}' / 'site-packages'
    cache = tmp_path.resolve() / 'wheels'
    cache.mkdir()
    rows = []
    for package in ('pyelftools', 'pyside6_essentials', 'shiboken6'):
        filename = package + '-1.0-py3-none-any.whl'
        data = wheel(filename, site)
        (cache / filename).write_bytes(data)
        rows.append(f'{package}==1.0 --hash=sha256:{hashlib.sha256(data).hexdigest()}')
    (cache / 'pyside6_addons-1.0-py3-none-any.whl').write_bytes(b'not part of the trial')
    lock = tmp_path.resolve() / audit.LOCK.name
    monkeypatch.setattr(audit, 'LOCK', lock)
    lock.write_text('\n'.join(rows), encoding='ascii')
    (root / lock.name).write_bytes(lock.read_bytes())
    app = wheel(audit.PAYLOADS[0], site)
    (root / audit.PAYLOADS[0]).write_bytes(app)
    revision = 'f' * 40
    digest = hashlib.sha256(audit.setup_bytes(revision, app, lock.read_bytes())).hexdigest()
    return (root, cache, revision, digest), site


def test_exact_trial_has_repeatable_private_path_free_review(trial):
    args, site = trial
    result = audit.inventory(*args)
    assert result == audit.inventory(*args)
    assert result['release_approved'] is False and str(site.parents[4]) not in json.dumps(result)
    assert result['elf_files_checked'] == 1 and result['installed_members_checked'] == 12
    assert result['package_directories_checked'] == 11
    assert result['without_notice_files'] == ['pyside6-essentials']
    assert len(result['packages']) == 4
    assert result['packages'][0]['notice_files'][0]['path'].endswith('/Third-party.txt')
    entry, = [p for p in result['packages'] if p['name'] == 'pyside6-essentials']
    assert entry['elf_files'][0]['path'] == 'pyside6_essentials/helper'
    assert entry['declared_license'] == 'MIT'


@pytest.mark.parametrize('drift', ['revision', 'digest', 'lock', 'wheel', 'dependency',
                                   'missing', 'duplicate', 'installed', 'notice'])
def test_trial_rejects_drift(trial, drift):
    (root, cache, revision, digest), site = trial
    dependency = cache / 'shiboken6-1.0-py3-none-any.whl'
    if drift == 'revision':
        revision = 'c' * 40
    elif drift == 'digest':
        digest = 'd' * 64
    elif drift == 'lock':
        (root / audit.LOCK.name).write_text('incomplete')
    elif drift == 'wheel':
        (root / audit.PAYLOADS[0]).write_bytes(b'unexpected')
    elif drift == 'dependency':
        dependency.write_bytes(b'bad zip')
    elif drift == 'missing':
        dependency.rename(cache / 'held-back')
    elif drift == 'duplicate':
        (cache / 'shiboken6-1.0-1-py3-none-any.whl').write_bytes(dependency.read_bytes())
    elif drift == 'installed':
        (site / 'pyside6_essentials/helper').write_bytes(b'\x7fELFedit')
    elif drift == 'notice':
        next(site.glob('pyelftools-*.dist-info/licenses/Third-party.txt')).write_bytes(b'edited')
    with pytest.raises(ValueError):
        audit.inventory(root, cache, revision, digest)


@pytest.mark.parametrize('change', ['omitted', 'wrong_hash', 'extra_row'])
def test_each_wheel_requires_complete_record_coverage(tmp_path, change):
    name = 'pyelftools-1.0-py3-none-any.whl'
    data = wheel(name, tmp_path.resolve(), **{change: True})
    with pytest.raises(ValueError, match='RECORD'):
        audit._verify_wheel(name, data, tmp_path.resolve(), set())


def test_unsafe_inputs_rejected_before_directory_access(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, 'checked_path', lambda *a, **kw: pytest.fail('unexpected access'))
    with pytest.raises(ValueError):
        audit.inventory(tmp_path / '..' / 'trial', tmp_path, 'f' * 40, 'a' * 64)


@pytest.mark.parametrize('relative', [
    'pyside6_essentials/extra.so',
    'pyside6_essentials/unlisted-helper',
    'pyelftools/new.py',
    'shiboken6/__pycache__/module.so',
    'shiboken6/__pycache__/unknown.cpython-312.pyc',
    'shiboken6-1.0.dist-info/extra',
    'shiboken6-1.0.dist-info/licenses/INSTALLER',
])
def test_unlisted_package_entries_are_rejected(trial, relative):
    args, site = trial
    path = site / relative
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(b'inert test data')
    with pytest.raises(ValueError, match='Unexpected installed entry'):
        audit.inventory(*args)


def test_unknown_directory_is_never_traversed(trial, monkeypatch):
    args, site = trial
    extra = site / 'pyside6_essentials' / 'plugins'
    extra.mkdir()
    original = audit.os.scandir

    def guarded(directory):
        assert directory not in (site, extra)
        return original(directory)

    with monkeypatch.context() as patch:
        patch.setattr(audit.os, 'scandir', guarded)
        with pytest.raises(ValueError, match='Unexpected installed entry'):
            audit.inventory(*args)


def test_only_expected_generated_files_are_ignored(trial):
    args, site = trial
    before = audit.inventory(*args)
    cache = site / 'pyelftools' / '__pycache__'
    cache.mkdir()
    (cache / f'module.{sys.implementation.cache_tag}.pyc').write_bytes(b'generated cache')
    info = site / 'shiboken6-1.0.dist-info'
    for filename in ('RECORD', 'INSTALLER', 'REQUESTED', 'direct_url.json'):
        (info / filename).write_bytes(b'generated metadata')
    assert audit.inventory(*args) == before


@pytest.mark.parametrize('relative', ['__pycache__', 'module.py'])
def test_generated_cache_paths_cannot_be_links(trial, relative):
    args, site = trial
    package = site / 'pyelftools'
    cache = package / '__pycache__'
    if relative == '__pycache__':
        cache.symlink_to(site / 'shiboken6', target_is_directory=True)
    else:
        cache.mkdir()
        (cache / f'module.{sys.implementation.cache_tag}.pyc').symlink_to(package / relative)
    with pytest.raises(ValueError):
        audit.inventory(*args)


def test_generated_metadata_cannot_be_a_hard_link(trial):
    args, site = trial
    external = site.parent / 'outside'
    external.write_bytes(b'generated metadata')
    (site / 'shiboken6-1.0.dist-info' / 'INSTALLER').hardlink_to(external)
    with pytest.raises(ValueError, match='regular file'):
        audit.inventory(*args)

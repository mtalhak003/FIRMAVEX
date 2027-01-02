"""Audit a fresh, trusted Linux trial against its tested setup digest and pinned wheels.

Run from the reviewed checkout with the build venv. Never import the trial,
execute its binaries, or extract a wheel. Output contains no local paths.
"""
import argparse
import base64
import csv
from email.parser import BytesParser
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
import zipfile

from packaging.utils import canonicalize_name, parse_wheel_filename

from firmavex.backends.security import checked_path, read_bytes
from tools.build_linux_setup import LOCK, PAYLOADS, setup_bytes
from tools.windows_runtime_preflight import _lexical_path


MIB = 1024 * 1024
DEPENDENCIES = {'pyelftools', 'pyside6-essentials', 'shiboken6'}


def _pins(lock):
    pins = {}
    for line in lock.decode('ascii').replace('\\\n', '').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        requirement, *hashes = line.split()
        name, version = requirement.split('==')
        name = canonicalize_name(name)
        if (name in pins or not hashes or not version
                or not all(re.fullmatch('--hash=sha256:[0-9a-f]{64}', h) for h in hashes)):
            raise ValueError('Expected unique exact requirements with SHA-256 hashes')
        pins[name] = (version, {h.partition(':')[2] for h in hashes})
    if set(pins) != DEPENDENCIES:
        raise ValueError('Unexpected compact trial dependency list')
    return pins


def _dependency_wheels(directory, lock):
    remaining = _pins(lock)
    # The same CI cache supplies the full Qt build. Never count Addons or
    # the PySide6 metapackage as compact trial inputs.
    for path in sorted(directory.glob('*.whl')):
        name, version, _, _ = parse_wheel_filename(path.name)
        if name not in DEPENDENCIES:
            continue
        if name not in remaining:
            raise ValueError('Ambiguous dependency wheel selection')
        pin, allowed = remaining.pop(name)
        data = read_bytes(_lexical_path(path.name, directory), 128 * MIB)
        if str(version) != pin or sha256(data).hexdigest() not in allowed:
            raise ValueError(f'Wheel differs from lock for {name}')
        yield path.name, data
    if remaining:
        raise ValueError('Missing locked wheels: ' + ', '.join(sorted(remaining)))


def _members(archive):
    files = archive.infolist()
    if len(files) > 10000 or sum(item.file_size for item in files) > 512 * MIB:
        raise ValueError('Unexpected wheel size')
    names = set()
    for item in files:
        name = item.filename
        if (name in names or item.orig_filename != name or '\\' in name
                or any(part in ('', '.', '..') for part in name.split('/'))
                or stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG)
                or item.file_size > 64 * MIB):
            raise ValueError('Unsafe or duplicate wheel member')
        names.add(name)
    return names


def _verify_wheel(filename, data, site, owners):
    name, version, _, _ = parse_wheel_filename(filename)
    native, notices = [], []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = _members(archive)
        record, = [n for n in names if n.endswith('.dist-info/RECORD')]
        prefix = record.removesuffix('RECORD')
        header = BytesParser().parsebytes(archive.read(prefix + 'METADATA'), headersonly=True)
        if (canonicalize_name(header.get('Name', '')) != name or header.get('Version') != str(version)
                or len(header.get_all('Name', [])) != 1 or len(header.get_all('Version', [])) != 1):
            raise ValueError('Wheel filename and metadata disagree')
        seen = set()
        for member, digest, size in csv.reader(io.StringIO(archive.read(record).decode('utf-8'))):
            if member in seen or member not in names:
                raise ValueError('Unexpected or duplicate RECORD row')
            seen.add(member)
            if member == record:  # pip rewrites RECORD at installation time.
                if digest or size:
                    raise ValueError('Invalid RECORD self entry')
                continue
            raw = archive.read(member)
            hashed = sha256(raw)
            encoded = base64.urlsafe_b64encode(hashed.digest()).decode('ascii').rstrip('=')
            if digest != 'sha256=' + encoded or size != str(len(raw)):
                raise ValueError('Wheel member differs from RECORD')
            target = _lexical_path(member, site)
            if not target.is_relative_to(site):
                raise ValueError('Wheel target outside site-packages')
            expected = raw
            # pip relocates the sole script and replaces its #!python line.
            if name == 'pyelftools' and member == f'pyelftools-{version}.data/scripts/readelf.py':
                if not raw.startswith(b'#!python\n'):
                    raise ValueError('Unexpected readelf script header')
                bin_dir = site.parents[2] / 'bin'
                target = bin_dir / 'readelf.py'
                expected = b'#!' + bytes(bin_dir / 'python') + raw[len(b'#!python'):]
            if target in owners or read_bytes(target, len(expected)) != expected:
                raise ValueError(f'Installed file differs or has duplicate owners: {member}')
            owners.add(target)
            identity = {'path': member, 'sha256': hashed.hexdigest(), 'size_bytes': len(raw)}
            if raw.startswith(b'\x7fELF'):
                native.append(identity)
            if (member.startswith(prefix + 'licenses/')
                    or re.search(r'license|copying|notice', Path(member).name, re.I)):
                notices.append(identity)
        if seen != names:
            raise ValueError('Incomplete wheel RECORD')
    return {
        'name': name, 'version': str(version), 'wheel': filename,
        'wheel_sha256': sha256(data).hexdigest(), 'wheel_bytes': len(data),
        'installed_members_checked': len(seen) - 1,
        'declared_license': header.get('License-Expression') or header.get('License'),
        'notice_files': sorted(notices, key=lambda item: item['path']),
        'elf_files': sorted(native, key=lambda item: item['path']),
    }


def _check_package_trees(site, owners):
    """Check only wheel-owned directories, never descend into unknown entries."""
    directories, caches, generated = set(), set(), set()
    for path in owners:
        if not path.is_relative_to(site) or path.parent == site:
            continue  # No enumeration of bin or site-packages itself.
        parent = path.parent
        while parent != site and parent not in directories:
            directories.add(parent)
            parent = parent.parent
        if path.suffix == '.py':
            cache = path.parent / '__pycache__'
            caches.add(cache)
            generated.add(cache / f'{path.stem}.{sys.implementation.cache_tag}.pyc')
        if path.name == 'METADATA' and path.parent.parent == site and path.parent.name.endswith('.dist-info'):
            generated.update(path.parent / name for name in ('RECORD', 'INSTALLER', 'REQUESTED', 'direct_url.json'))

    pending = list(directories)
    while pending:
        folder = checked_path(pending.pop(), directory=True)
        with os.scandir(folder) as entries:
            for entry in entries:
                path = folder / entry.name
                if path in owners or path in directories:
                    continue  # Payload bytes already checked, directories checked when opened.
                if path in caches:
                    pending.append(path)
                elif path in generated:
                    checked_path(path)  # Require a regular, single-link file.
                else:
                    raise ValueError('Unexpected installed entry in a wheel-owned directory')
    return len(directories)


def inventory(trial, wheelhouse, revision, setup_sha256):
    trial = checked_path(_lexical_path(str(trial), Path.cwd()), directory=True)
    wheelhouse = checked_path(_lexical_path(str(wheelhouse), Path.cwd()), directory=True)
    app = read_bytes(trial / PAYLOADS[0], 16 * MIB)
    lock = read_bytes(trial / LOCK.name, 64 * 1024)
    if lock != read_bytes(LOCK, 64 * 1024):
        raise ValueError('Installed lock differs from this checkout')
    if sha256(setup_bytes(revision, app, lock)).hexdigest() != setup_sha256:
        raise ValueError('Trial inputs do not reproduce the expected setup SHA-256')
    site = trial / 'venv' / 'lib' / f'python{sys.version_info.major}.{sys.version_info.minor}' / 'site-packages'
    site = checked_path(site, directory=True)
    owners = set()
    packages = [_verify_wheel(PAYLOADS[0], app, site, owners)]
    for filename, data in _dependency_wheels(wheelhouse, lock):
        packages.append(_verify_wheel(filename, data, site, owners))
    return {
        'schema_version': 1, 'kind': 'firmavex_linux_trial_inventory',
        'revision': revision, 'setup_sha256': setup_sha256,
        'lock_sha256': sha256(lock).hexdigest(), 'packages': packages,
        'installed_members_checked': len(owners),
        'package_directories_checked': _check_package_trees(site, owners),
        'elf_files_checked': sum(len(p['elf_files']) for p in packages),
        'elf_bytes': sum(item['size_bytes'] for p in packages for item in p['elf_files']),
        'without_notice_files': [p['name'] for p in packages if not p['notice_files']],
        'release_approved': False,
        'scope': 'Wheel payloads and entries in wheel-owned directories. Excludes generated metadata and '
                 'bytecode contents, sibling trees, launchers, interpreter, OS and external tools. '
                 'Notice filenames do not verify license coverage.',
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for argument in ('trial', 'wheelhouse', 'revision', 'setup-sha256'):
        parser.add_argument('--' + argument, required=True)
    print(json.dumps(inventory(**vars(parser.parse_args())), sort_keys=True, indent=2))

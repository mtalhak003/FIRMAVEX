"""Install one trusted Linux demo in a new private venv, without running a guest."""
import argparse
import hashlib
import io
import os
import platform
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import zipfile

from firmavex.backends.security import checked_path
from tools.verify_linux_demo import PAYLOADS, _verify_snapshot
from tools.windows_runtime_preflight import _lexical_path

LOCK = Path(__file__).resolve().parents[1] / 'packaging' / 'linux-essentials.lock'


def _directory(value):
    return checked_path(_lexical_path(os.fspath(value), Path.cwd()), directory=True)


def install(archive, digest, *, wheelhouse, download):
    """Use a reviewed checkout, independent ZIP pin and trusted dependency source."""
    if download == (wheelhouse is not None):
        raise ValueError('Choose either local wheels or dependency download.')
    report, snapshot = _verify_snapshot(archive, expected_sha256=digest)
    if snapshot is None:
        raise ValueError('Demo integrity check failed: ' + report['failure'])
    name = PAYLOADS[0]
    with zipfile.ZipFile(io.BytesIO(snapshot)) as package:
        wheel = package.read(name)
    if hashlib.sha256(wheel).hexdigest() != report['members'][name]['sha256']:
        raise ValueError('Wheel differs from the verified inventory.')

    return _install_wheel(wheel, wheelhouse, download)


def _install_wheel(wheel, wheelhouse, download, *, lock_bytes=None):
    name = PAYLOADS[0]
    source = [] if download else ['--no-index', '--find-links', str(_directory(wheelhouse))]
    lock = checked_path(LOCK) if lock_bytes is None else None
    root = Path(tempfile.mkdtemp(prefix='firmavex-trial-', dir=_directory(Path.home())))
    print('Keep this private trial directory:', root, flush=True)
    # No archive-supplied paths, source builds, system installs or project data.
    with (root / name).open('xb') as target:
        target.write(wheel)
    if lock_bytes is not None:
        lock = root / LOCK.name
        with lock.open('xb') as target:
            target.write(lock_bytes)
    bin_dir = root / 'venv' / 'bin'
    python = str(bin_dir / 'python')
    env = dict(os.environ, PIP_CONFIG_FILE=os.devnull, QT_QPA_PLATFORM='offscreen')
    for key in ('PYTHONHOME', 'PYTHONPATH', 'FIRMAVEX_QT_DIAGNOSTICS_FILE'):
        env.pop(key, None)

    def run(*args, timeout=300):
        subprocess.run(args, env=env, cwd=root, check=True, timeout=timeout)

    run(sys.executable, '-I', '-m', 'venv', str(root / 'venv'))
    pip = [python, '-I', '-m', 'pip', '--isolated', '--disable-pip-version-check']
    run(*pip, 'install', *source, '--only-binary=:all:', '--require-hashes', '-r', str(lock))
    run(*pip, 'install', '--no-index', '--no-deps', '--no-compile', str(root / name))
    run(*pip, 'check')
    run(str(bin_dir / 'firmavex-desktop'), '--smoke-test', timeout=30)
    return root


def _payloads(path, pins):
    # Read the two fixed members once. Never extract archive paths or import
    # from the wheel. Trust in installer code requires the external .pyz pin.
    names = (PAYLOADS[0], LOCK.name)
    if set(pins) != set(names):
        raise ValueError('Invalid installer inventory.')
    data = []
    with zipfile.ZipFile(path) as package:
        inventory = package.namelist()
        for name in names:
            size, digest = pins[name]
            if inventory.count(name) != 1 or package.getinfo(name).file_size != size:
                raise ValueError('Missing, duplicate or resized installation file.')
            payload = package.read(name)
            if hashlib.sha256(payload).hexdigest() != digest:
                raise ValueError('Installation payload checksum failed.')
            data.append(payload)
    return data


def _instructions(root):
    print('Desktop smoke check passed. No firmware was run.')
    print('To launch from a graphical terminal:')
    print(shlex.quote(str(root / 'venv' / 'bin' / 'firmavex-desktop')))
    print('To check trusted runtime tools without executing firmware:')
    demo = shlex.quote(str(root / 'venv' / 'bin' / 'firmavex-demo'))
    output = shlex.quote(str(root / 'demo'))
    print(demo, 'preflight --summary')
    print('To run the six trusted examples once and check the saved results (optional)')
    print(demo, 'run --summary --output', output, '&&', demo, 'verify --summary', output)


def _dependency_options(parser, *, info=False):
    source = parser.add_mutually_exclusive_group(required=True)
    if info:
        source.add_argument('--info', action='store_true', help='Check embedded files without installing')
    source.add_argument('--wheelhouse', help='Local directory of trusted dependency wheels')
    source.add_argument('--download-dependencies', action='store_true',
                        help='Allow pip to fetch the three locked Python wheels')


def _host(parser):
    if (sys.platform != 'linux' or platform.machine() != 'x86_64'
            or sys.version_info[:2] not in ((3, 11), (3, 12))):
        parser.error('Use x86-64 Linux with Python 3.11 or 3.12.')
    if os.geteuid() == 0:
        parser.error('Run the trial as your ordinary desktop user, without sudo.')


def bundled_main(revision, pins):
    """Entry point for an independently checked CI zipapp on a trusted host."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    _dependency_options(parser, info=True)
    args = parser.parse_args()
    if not sys.flags.isolated or not sys.flags.no_site:
        parser.error('Run with python3 -IS FIRMAVEX-Setup.pyz')
    try:
        path = checked_path(_lexical_path(sys.argv[0], Path.cwd()))
        wheel, lock = _payloads(path, pins)
        print('Linux development trial from Git revision', revision)
        print('Application wheel SHA-256', pins[PAYLOADS[0]][1])
        if args.info:
            return 0
        _host(parser)
        root = _install_wheel(wheel, args.wheelhouse, args.download_dependencies, lock_bytes=lock)
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'Installation stopped. Keep any trial folder for inspection. {exc}', file=sys.stderr)
        return 1
    _instructions(root)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--archive', required=True)
    parser.add_argument('--archive-sha256', required=True, help='Independent Actions ZIP SHA-256')
    _dependency_options(parser)
    args = parser.parse_args(argv)
    _host(parser)
    try:
        root = install(args.archive, args.archive_sha256, wheelhouse=args.wheelhouse,
                       download=args.download_dependencies)
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'Installation stopped. Keep any trial folder for inspection. {exc}', file=sys.stderr)
        return 1
    _instructions(root)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

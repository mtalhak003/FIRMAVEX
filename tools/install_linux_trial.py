"""Install one trusted Linux demo in a new private venv, without running a guest."""
import argparse
import hashlib
import io
import os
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

    source = [] if download else ['--no-index', '--find-links', str(_directory(wheelhouse))]
    lock = checked_path(LOCK)
    root = Path(tempfile.mkdtemp(prefix='firmavex-trial-', dir=_directory(Path.home())))
    print('Keep this private trial directory:', root, flush=True)
    # No archive-supplied paths, source builds, system installs or project data.
    with (root / name).open('xb') as target:
        target.write(wheel)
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--archive', required=True)
    parser.add_argument('--archive-sha256', required=True, help='Independent Actions ZIP SHA-256')
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--wheelhouse', help='Local directory of trusted dependency wheels')
    source.add_argument('--download-dependencies', action='store_true',
                        help='Allow pip to fetch the three locked Python wheels')
    args = parser.parse_args(argv)
    if sys.platform != 'linux' or sys.version_info[:2] not in ((3, 11), (3, 12)):
        parser.error('Use Linux with Python 3.11 or 3.12.')
    if os.geteuid() == 0:
        parser.error('Run the trial as your ordinary desktop user, without sudo.')
    try:
        root = install(args.archive, args.archive_sha256, wheelhouse=args.wheelhouse,
                       download=args.download_dependencies)
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'Installation stopped. Keep any trial folder for inspection. {exc}', file=sys.stderr)
        return 1
    print('Desktop smoke check passed. No firmware was run.')
    print('To launch from a graphical terminal:')
    print(shlex.quote(str(root / 'venv' / 'bin' / 'firmavex-desktop')))
    print('To check runtime readiness without executing firmware:')
    print(shlex.quote(str(root / 'venv' / 'bin' / 'firmavex-demo')), 'preflight')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

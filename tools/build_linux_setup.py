"""Build the Linux trial installer from this job's checked application wheel.

The installer itself is executable code. Publish its digest through the
independent Actions summary. Internal pins only detect payload inconsistency.
"""
import argparse
from hashlib import sha256
import io
from pathlib import Path
import re
import zipfile

from firmavex.backends.security import checked_path
from tools.install_linux_trial import LOCK
from tools.verify_linux_demo import PAYLOADS
from tools.windows_runtime_preflight import _lexical_path


ROOT = Path(__file__).resolve().parents[1]
# Explicit import closure for the existing installer and filesystem policies.
# No recursive checkout, developer settings, generated data or dependency wheels.
SOURCES = (
    'LICENSE', 'firmavex/__init__.py',
    'firmavex/backends/__init__.py', 'firmavex/backends/api.py',
    'firmavex/backends/security.py', 'firmavex/backends/engine.py',
    'firmavex/backends/process.py', 'firmavex/product/__init__.py',
    'firmavex/product/file_state.py', 'firmavex/product/verification.py',
    'firmavex/product/errors.py', 'firmavex/product/platform_support.py',
    'tools/install_linux_trial.py', 'tools/verify_linux_demo.py',
    'tools/artifact_member_integrity.py', 'tools/product_ci_tests.py',
    'tools/windows_runtime_preflight.py', 'tools/windows_candidate_closure.py',
)


def setup_bytes(revision, wheel, lock):
    """Reproduce the setup archive from bounded inputs without writing or launching it."""
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Expected a full Git revision.')
    if not (0 < len(wheel) <= 16 * 1024 * 1024 and 0 < len(lock) <= 64 * 1024):
        raise ValueError('Unexpected setup payload size.')
    entries = {name: checked_path(ROOT / name).read_bytes() for name in SOURCES}
    entries['tools/__init__.py'] = b''
    pins = {}
    for name, payload in ((PAYLOADS[0], wheel), (LOCK.name, lock)):
        entries[name] = payload
        pins[name] = (len(payload), sha256(payload).hexdigest())
    entries['__main__.py'] = (
        'from tools.install_linux_trial import bundled_main\n'
        f'raise SystemExit(bundled_main({revision!r}, {pins!r}))\n'
    ).encode('ascii')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', allowZip64=False) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def build(wheel, revision, output):
    wheel = checked_path(_lexical_path(str(wheel), Path.cwd()))
    output = checked_path(_lexical_path(str(output), Path.cwd()), exists=False)
    if wheel.name != PAYLOADS[0] or output.suffix != '.pyz':
        raise ValueError('Expected the current application wheel and a fresh .pyz destination.')
    with wheel.open('rb') as app, checked_path(LOCK).open('rb') as lock:
        data = setup_bytes(revision, app.read(16 * 1024 * 1024 + 1), lock.read(64 * 1024 + 1))
    with output.open('xb') as stream:
        stream.write(data)
    return sha256(output.read_bytes()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--wheel', required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    print(build(args.wheel, args.revision, args.output))

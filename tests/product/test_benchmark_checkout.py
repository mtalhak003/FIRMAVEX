"""Checkout-byte regressions using an isolated Git index, never firmware."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

from tools import windows_preflight_validation as validation
from firmavex.product import benchmark


ROOT = Path(__file__).resolve().parents[2]
EXCERPT = Path('docs/product/benchmarks/batch53-linux-developer-host')
EXPECTED = {
    'protocol.json': 'aaa3046f38880466d513615f47100deb6f60a41f14a9d8181f8c2f639be69d04',
    'context-start.json': '58b161a0e2f42c2e585cb03063c96fb00d41e592811f8ca6b29251d18c25792b',
    'result.json': 'b746e5da1a32a9d071fda7688c319c4a6d6696f472cd870ce04fa2b1d9c400ff',
    'measurements.jsonl': '7f04d351f6914ba3880e2c4a16daf7a357d51e9578a12dc7e277f96203c99807',
    'SHA256SUMS': 'a7178c03850a57f060f4526aec922351e0c0d9783fbfcadcff68f080a1ea81d3',
}


def test_crlf_checkout_preserves_frozen_benchmark_bytes_and_checksums(tmp_path):
    repository = tmp_path / 'isolated Git fixture with spaces'
    repository.mkdir()
    if os.name == 'nt':
        selected = shutil.which('git')
        assert selected is not None, 'Existing trusted Git is required for this checkout regression'
        executable = validation._validated_git(repository, str(Path(selected).absolute()))
    else:
        # Administrator-trusted POSIX host utilities can have hard-linked
        # aliases. Reuse their existing policy, not the workload-file policy.
        # This never changes checked_path's single-link artifact requirement.
        executable = Path(benchmark._git_executable())
    assert executable.is_absolute()
    environment = validation._git_environment()
    empty_template = tmp_path / 'empty Git template'
    empty_template.mkdir()

    def git(*args):
        result = subprocess.run(
            [str(executable), '--no-optional-locks', '--no-pager',
             '-c', 'core.hooksPath=' + str(executable),
             '-c', 'core.fsmonitor=false', '-c', 'core.attributesFile=' + os.devnull,
             '-c', 'protocol.allow=never', '-c', 'core.autocrlf=true',
             '-c', 'core.eol=crlf', '-c', 'gc.auto=0',
             '-C', str(repository), *args],
            env=environment, stdin=subprocess.DEVNULL, capture_output=True, timeout=15,
        )
        assert result.returncode == 0, result.stderr.decode('utf-8', errors='replace')
        assert len(result.stdout) + len(result.stderr) <= 1024 * 1024
        return result.stdout

    snapshots = {name: (ROOT / EXCERPT / name).read_bytes() for name in EXPECTED}
    attributes = (ROOT / '.gitattributes').read_bytes()
    assert all(hashlib.sha256(raw).hexdigest() == EXPECTED[name]
               for name, raw in snapshots.items())

    git('init', '--quiet', '--template=' + str(empty_template))
    (repository / '.gitattributes').write_bytes(attributes)
    (repository / EXCERPT).mkdir(parents=True)
    for name, raw in snapshots.items():
        (repository / EXCERPT / name).write_bytes(raw)
    control = b'unprotected synthetic text\nsecond line\n'
    (repository / 'unprotected-control.txt').write_bytes(control)
    git('add', '--', '.gitattributes', EXCERPT.as_posix(), 'unprotected-control.txt')

    output = tmp_path / 'fresh checkout with spaces'
    output.mkdir()
    # Git's prefix is a directory spelling and requires a trailing slash on
    # Windows as well as POSIX. Arguments remain an explicit list, never a shell.
    git('checkout-index', '--all', '--prefix=' + output.as_posix() + '/')
    assert (output / 'unprotected-control.txt').read_bytes() == control.replace(b'\n', b'\r\n')
    for name, original in snapshots.items():
        checked_out = (output / EXCERPT / name).read_bytes()
        assert checked_out == original
        assert b'\r\n' not in checked_out
        assert hashlib.sha256(checked_out).hexdigest() == EXPECTED[name]
    assert {name: (ROOT / EXCERPT / name).read_bytes() for name in EXPECTED} == snapshots
    assert (ROOT / '.gitattributes').read_bytes() == attributes

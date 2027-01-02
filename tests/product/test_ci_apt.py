"""Exercise the real CI shell block with fake apt/sleep; no packages or network."""
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2]
PACKAGES = (
    'gcc', 'gcc-arm-none-eabi', 'gcc-riscv64-unknown-elf', 'qemu-system-arm',
    'qemu-system-misc', 'gdb-multiarch', 'iverilog', 'libegl1', 'libgl1',
    'libopengl0', 'libxkbcommon-x11-0', 'libxcb-cursor0', 'bubblewrap',
    'libxcb-icccm4', 'libxcb-keysyms1', 'xvfb', 'xauth', 'dbus-daemon',
    'x11-utils', 'xfwm4', 'xdotool',
)
OPTIONS = ['-o', 'Acquire::Retries=0', '-o', 'Acquire::http::Timeout=30',
           '-o', 'Acquire::https::Timeout=30']


def _step():
    text = (ROOT / '.github/workflows/product.yml').read_text()
    job = text.split('  linux-real-firmware:\n', 1)[1]
    step = job.split('      - name: Install actual ARM, RV32 and HDL tools\n', 1)[1]
    return step.split('      - name:', 1)[0]


def _script():
    return '\n'.join(line[10:] for line in _step().split('        run: |\n', 1)[1].splitlines()) + '\n'


def _run(tmp_path, statuses, *, sleep_status=0):
    if sys.platform != 'linux':
        pytest.skip('Exact Ubuntu CI shell execution requires Linux; static contract remains portable')
    bash = shutil.which('bash')
    if bash is None:
        pytest.skip('This Linux CI shell regression requires Bash; no apt is executed')
    calls = tmp_path / 'calls'
    sleeps = tmp_path / 'sleeps'
    # Bash functions replace every privileged/network/delay command. The exact
    # committed run block, including update and install call sites, runs below.
    stub = f'''
ci_codes=({' '.join(str(code) for code in statuses)})
ci_call_index=0
sudo() {{
  printf '%s\\0' "$@" >> {shlex.quote(str(calls))}
  printf '\\n' >> {shlex.quote(str(calls))}
  local status=${{ci_codes[ci_call_index]:-99}}
  ci_call_index=$((ci_call_index + 1))
  return "$status"
}}
sleep() {{
  printf '%s\\n' "$*" >> {shlex.quote(str(sleeps))}
  return {sleep_status}
}}
'''
    process = subprocess.run([bash, '--noprofile', '--norc', '-e', '-o', 'pipefail', '-c', stub + _script()],
                             capture_output=True, text=True, timeout=5)
    attempts = [] if not calls.exists() else [
        record.rstrip(b'\0').decode().split('\0') for record in calls.read_bytes().splitlines()
    ]
    delays = [] if not sleeps.exists() else sleeps.read_text().splitlines()
    # Every stubbed sudo call must still be the expected bounded authenticated
    # apt invocation; no arbitrary command can silently replace dependency setup.
    for args in attempts:
        assert args[:7] == ['apt-get', *OPTIONS]
        assert args[7:] in (['update'], ['install', '--no-install-recommends', '-y', *PACKAGES])
    return process, attempts, delays


def test_retry_step_has_an_outer_deadline_and_preserves_required_dependencies():
    assert '        timeout-minutes: 6\n' in _step()
    assert '        shell: bash\n' in _step()
    assert 'for attempt in 1 2 3; do' in _script()
    assert 'continue-on-error' not in _step()
    assert not re.search(r'--(?:allow-unauthenticated|fix-missing|allow-insecure-repositories)', _script())
    assert 'trusted=yes' not in _script()
    command = next(line for line in _script().splitlines() if line.startswith('apt_retry install '))
    assert shlex.split(command) == ['apt_retry', 'install', '--no-install-recommends', '-y', *PACKAGES]


def test_success_installs_once_without_retry_or_sleep(tmp_path):
    result, attempts, delays = _run(tmp_path, [0, 0])
    assert result.returncode == 0
    assert len(attempts) == 2
    assert attempts[0][7:] == ['update']
    assert attempts[1][7] == 'install'
    assert delays == [] and result.stdout == result.stderr == ''


def test_transient_update_and_install_errors_recover_with_fixed_backoff(tmp_path):
    result, attempts, delays = _run(tmp_path, [100, 0, 100, 100, 0])
    assert result.returncode == 0
    assert [args[7] for args in attempts] == ['update', 'update', 'install', 'install', 'install']
    assert delays == ['5', '5', '10']
    assert result.stdout.count('::warning::') == 3 and result.stderr == ''


@pytest.mark.parametrize('statuses,commands,delays', [
    ([100, 100, 100], ['update'] * 3, ['5', '10']),
    ([0, 100, 100, 100], ['update'] + ['install'] * 3, ['5', '10']),
], ids=['failed-update-never-installs', 'failed-install-does-not-succeed'])
def test_exhaustion_preserves_apt_exit_100(tmp_path, statuses, commands, delays):
    result, attempts, observed_delays = _run(tmp_path, statuses)
    assert result.returncode == 100
    assert [args[7] for args in attempts] == commands
    assert observed_delays == delays
    assert result.stdout.count('::warning::') == 2


@pytest.mark.parametrize('status', [1, 2, 124, 126, 127, 130, 137, 143],
                         ids=['ordinary', 'usage', 'timeout', 'not-executable',
                              'missing', 'interrupt', 'killed', 'terminated'])
@pytest.mark.parametrize('phase', ['update', 'install'])
def test_non_apt_errors_and_cancellation_are_not_retried(tmp_path, status, phase):
    statuses = [status] if phase == 'update' else [0, status]
    result, attempts, delays = _run(tmp_path, statuses)
    assert result.returncode == status
    assert len(attempts) == len(statuses)
    assert delays == [] and '::warning::' not in result.stdout


def test_last_non_apt_failure_is_preserved_after_an_earlier_retry(tmp_path):
    result, attempts, delays = _run(tmp_path, [0, 100, 143])
    assert result.returncode == 143
    assert [args[7] for args in attempts] == ['update', 'install', 'install']
    assert delays == ['5']


@pytest.mark.parametrize('status', [1, 130, 143], ids=['sleep-error', 'interrupt', 'terminated'])
def test_failed_or_interrupted_backoff_stops_before_another_attempt(tmp_path, status):
    result, attempts, delays = _run(tmp_path, [100, 0, 0], sleep_status=status)
    assert result.returncode == status
    assert len(attempts) == 1 and attempts[0][7:] == ['update']
    assert delays == ['5']

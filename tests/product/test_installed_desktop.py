"""Real installed-wheel GUI regression, explicitly offscreen and source-built.

Reuse the existing trusted-workload tests outside the checkout. This does not
establish interactive acceptance, an original CI-artifact identity or isolation.
"""
import importlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import xml.etree.ElementTree as ET

import pytest

from tests.product.test_packaging import REPOSITORY, distributions
from tests.backends.test_backends import required


pytestmark = pytest.mark.skipif(sys.platform != 'linux', reason='Actual Linux installed GUI required')


def _gui_dependencies():
    for name in ('PySide6', 'pytestqt'):
        try:
            importlib.import_module(name)
        except ImportError:
            if any(os.environ.get(flag) == '1' for flag in ('FIRMAVEX_REQUIRE_RUNTIME', 'FIRMAVEX_REQUIRE_BACKENDS')):
                pytest.fail('Required installed-GUI dependency unavailable: ' + name, pytrace=False)
            pytest.skip('Optional installed-GUI dependency unavailable: ' + name)


def _wait_owned_gui(child):
    """Bound this test process; maintained GUI cases verify their own cleanup."""
    failure = None

    def cleanup(action, *, timeout_ok=False):
        nonlocal failure
        try:
            return action()
        except ProcessLookupError:
            pass
        except BaseException as error:
            if timeout_ok and isinstance(error, subprocess.TimeoutExpired):
                return
            if failure is None or (isinstance(failure, Exception) and not isinstance(error, Exception)):
                failure = error

    try:
        code = child.wait(timeout=360)
    except BaseException as error:
        failure = error
        # A successful wait reaps the leader. Never use its former process-group
        # ID afterward: it may be reused by unrelated processes.
        if cleanup(lambda: child.poll() is None):
            cleanup(lambda: child.send_signal(signal.SIGINT))
            cleanup(lambda: child.wait(timeout=35), timeout_ok=True)
    finally:
        if cleanup(lambda: child.poll() is None):
            cleanup(lambda: os.killpg(child.pid, signal.SIGKILL))
        cleanup(lambda: child.wait(timeout=10))
    if failure is not None:
        raise failure
    return code


def test_actual_installed_desktop_reuses_real_workflows_outside_checkout(distributions, tmp_path):
    """All seven nested cases must execute; missing tools cannot silently pass."""
    required('qemu-system-arm', 'gdb-multiarch', 'qemu-system-riscv32', 'iverilog', 'vvp')
    _gui_dependencies()
    _, wheel, _ = distributions
    working = tmp_path / 'installed desktop acceptance with spaces'
    working.mkdir()
    assert not working.is_relative_to(REPOSITORY)
    installed = working / 'application'
    environment = os.environ.copy()
    for name in ('PYTHONHOME', 'PYTEST_ADDOPTS', 'PYTEST_PLUGINS'):
        environment.pop(name, None)
    environment.update(PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=str(installed) + os.pathsep + str(working),
                       QT_QPA_PLATFORM='offscreen', PYTEST_QT_API='pyside6',
                       FIRMAVEX_REQUIRE_RUNTIME='1', FIRMAVEX_REQUIRE_BACKENDS='1')
    subprocess.run([sys.executable, '-B', '-m', 'pip', 'install', '--no-index', '--no-deps',
                    '--no-compile', '--target', str(installed), str(wheel)],
                   cwd=working, env=environment, capture_output=True, text=True, check=True, timeout=120)
    selected = working / 'tests' / 'desktop'
    selected.mkdir(parents=True)
    # These exact test bytes supply the maintained assertions, not a forked
    # implementation. No checkout-wide traversal or source package is copied.
    names = ('conftest.py', 'process_identity.py', 'path_identity.py',
             'test_batch47_real_observation.py', 'test_batch48_real_export.py', 'test_real_universal.py')
    for name in names:
        shutil.copyfile(REPOSITORY / 'tests' / 'desktop' / name, selected / name)
        assert (selected / name).read_bytes() == (REPOSITORY / 'tests' / 'desktop' / name).read_bytes()
    (working / 'tests' / '__init__.py').write_text('', encoding='ascii')
    (selected / '__init__.py').write_text('', encoding='ascii')
    assert not (working / 'nested-data').exists()
    assert not (working / 'nested-data').is_symlink()
    script = r'''
import json, pathlib, sys
installed, working, source = map(pathlib.Path, sys.argv[1:])
sys.path[:0] = [str(installed), str(working)]
assert source not in map(pathlib.Path, sys.path)
import pytest, PySide6, pytestqt
import firmavex, firmavex.desktop.window, firmavex.desktop.universal
import src.firmavex.evaluation.api
def origins():
    observed = {}
    for name, module in tuple(sys.modules.items()):
        if name == 'firmavex' or name.startswith(('firmavex.', 'src.firmavex.')):
            filename = getattr(module, '__file__', None)
            if filename is not None:
                assert pathlib.Path(filename).is_relative_to(installed), (name, filename)
                observed[name] = str(pathlib.Path(filename).relative_to(installed))
    return observed
origins()
status = pytest.main(['-q', '-ra', '-p', 'no:cacheprovider', '--import-mode=importlib',
    '--junitxml=installed-gui.xml', '--basetemp=nested-data',
    'tests/desktop/test_batch47_real_observation.py',
    'tests/desktop/test_batch48_real_export.py',
    'tests/desktop/test_real_universal.py::test_real_unified_example_execution_reproduction_history_export',
    'tests/desktop/test_real_universal.py::test_real_unified_cancel_icarus_after_simulator_dispatch'])
record = {'measurement': 'offscreen_gui_with_real_trusted_tools',
          'interactive_acceptance': 'not_run', 'wheel_source': 'local_test_build',
          'application_import_origins': origins(),
          'worker_binding': 'inherited installed-only application PYTHONPATH; not library attestation'}
(working / 'installed-gui-origins.json').write_text(json.dumps(record, sort_keys=True), encoding='utf-8')
raise SystemExit(status)
'''
    transcript = working / 'installed-gui.log'
    with transcript.open('xb', buffering=0) as stream:
        child = subprocess.Popen([sys.executable, '-I', '-B', '-c', script,
                                  str(installed), str(working), str(REPOSITORY)],
                                 cwd=working, env=environment, stdin=subprocess.DEVNULL,
                                 stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        code = _wait_owned_gui(child)
    assert code == 0, transcript.read_text(encoding='utf-8', errors='replace')[-12000:]
    cases = ET.parse(working / 'installed-gui.xml').findall('.//testcase')
    assert len(cases) == 7
    assert all(case.find('failure') is case.find('error') is case.find('skipped') is None for case in cases)
    record = json.loads((working / 'installed-gui-origins.json').read_text(encoding='utf-8'))
    assert record['interactive_acceptance'] == 'not_run'
    assert record['application_import_origins']['firmavex.desktop.window'] == 'firmavex/desktop/window.py'


class _Child:
    pid = 120001  # Synthetic identifier; tests intercept every signal operation.

    def __init__(self, waits, signal_error=None):
        self.waits, self.signal_error = list(waits), signal_error
        self.returncode, self.signals, self.timeouts = None, [], []

    def wait(self, timeout):
        self.timeouts.append(timeout)
        value = self.waits.pop(0)
        if isinstance(value, BaseException):
            raise value
        self.returncode = value
        return value

    def poll(self):
        return self.returncode

    def send_signal(self, value):
        self.signals.append(value)
        if self.signal_error is not None:
            raise self.signal_error


def test_successful_reaped_gui_child_never_signals_a_reusable_group_id(monkeypatch):
    child = _Child([0, 0])
    monkeypatch.setattr(os, 'killpg', lambda *args: pytest.fail('Reaped child group was signalled'))
    assert _wait_owned_gui(child) == 0
    assert child.signals == [] and child.timeouts == [360, 10]


@pytest.mark.parametrize('still_running', [False, True], ids=['interrupt-reaped', 'requires-kill'])
def test_timed_out_gui_child_is_interrupted_then_only_owned_live_group_is_killed(monkeypatch, still_running):
    original = subprocess.TimeoutExpired('synthetic pytest', 360)
    child = _Child([original, subprocess.TimeoutExpired('synthetic pytest', 35) if still_running else 2, 2])
    killed = []
    monkeypatch.setattr(os, 'killpg', lambda *args: killed.append(args))
    with pytest.raises(subprocess.TimeoutExpired) as caught:
        _wait_owned_gui(child)
    assert caught.value is original
    assert child.signals == [signal.SIGINT]
    assert killed == ([(child.pid, signal.SIGKILL)] if still_running else [])
    assert child.timeouts == [360, 35, 10]


@pytest.mark.parametrize('original,cleanup,expected', [
    (KeyboardInterrupt('cancel'), OSError('signal failed'), KeyboardInterrupt),
    (subprocess.TimeoutExpired('synthetic pytest', 360), SystemExit(19), SystemExit),
], ids=['preserve-original-control-flow', 'preserve-cleanup-control-flow'])
def test_gui_child_cleanup_preserves_control_flow(monkeypatch, original, cleanup, expected):
    child = _Child([original, 2, 2], signal_error=cleanup)
    monkeypatch.setattr(os, 'killpg', lambda *args: pytest.fail('Already reaped child group was signalled'))
    with pytest.raises(expected) as caught:
        _wait_owned_gui(child)
    assert caught.value is (original if isinstance(original, KeyboardInterrupt) else cleanup)
    assert child.timeouts == [360, 35, 10]


@pytest.mark.parametrize('original,poll_error,expected', [
    (KeyboardInterrupt('cancel'), OSError('poll failed'), KeyboardInterrupt),
    (subprocess.TimeoutExpired('synthetic pytest', 360), KeyboardInterrupt('poll cancellation'), KeyboardInterrupt),
], ids=['original-control-poll-error', 'poll-control-original-error'])
def test_failed_gui_child_identity_query_preserves_control_flow_without_signalling(
        monkeypatch, original, poll_error, expected):
    child = _Child([original, 0])
    def unavailable():
        raise poll_error
    child.poll = unavailable
    monkeypatch.setattr(os, 'killpg', lambda *args: pytest.fail('Unknown process ownership was signalled'))
    with pytest.raises(expected) as caught:
        _wait_owned_gui(child)
    assert caught.value is (original if isinstance(original, KeyboardInterrupt) else poll_error)
    assert child.signals == [] and child.timeouts == [360, 10]


@pytest.mark.parametrize('flag', ['FIRMAVEX_REQUIRE_RUNTIME', 'FIRMAVEX_REQUIRE_BACKENDS'])
def test_required_installed_gui_dependencies_fail_instead_of_skipping(monkeypatch, flag):
    monkeypatch.setenv(flag, '1')
    def missing(name):
        raise ImportError('synthetic missing dependency')
    monkeypatch.setattr(importlib, 'import_module', missing)
    with pytest.raises(pytest.fail.Exception, match='Required installed-GUI'):
        _gui_dependencies()


def test_optional_installed_gui_dependencies_remain_explicit_skips(monkeypatch):
    for flag in ('FIRMAVEX_REQUIRE_RUNTIME', 'FIRMAVEX_REQUIRE_BACKENDS'):
        monkeypatch.delenv(flag, raising=False)
    def missing(name):
        raise ImportError('synthetic missing dependency')
    monkeypatch.setattr(importlib, 'import_module', missing)
    with pytest.raises(pytest.skip.Exception, match='Optional installed-GUI'):
        _gui_dependencies()

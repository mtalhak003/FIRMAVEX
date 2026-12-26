"""Modal lifecycle with an actual supervised worker and synthetic saved evidence."""
import json
import sys

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from firmavex.desktop import qt_diagnostics
from firmavex.desktop.controller import DesktopController
from firmavex.desktop.window import MainWindow
from firmavex.product.supervisor import Supervisor
from tests.product.test_verification import archive, saved


# Synchronize on a real verification progress event instead of racing a large
# file or sleeping. Only delay the second digest in this test-owned child.
_PAUSE_SECOND = """
from firmavex.product import verification, worker
original = verification.digest
def delayed(data, cancel_event):
    if data == b'second':
        if not cancel_event.wait(15):
            raise RuntimeError('Expected a cancellation request')
    return original(data, cancel_event)
verification.digest = delayed
raise SystemExit(worker.main())
"""


@pytest.mark.parametrize('action', ['cancel', 'backend_close', 'minimized_close', 'main_close'])
def test_cancel_active_verification_waits_for_worker_cleanup(qtbot, tmp_path, monkeypatch, action):
    root = tmp_path / 'private-synthetic-archive'
    saved(root)
    before = archive(root)
    workers = []

    class ObservedSupervisor(Supervisor):
        def __init__(self):
            super().__init__([sys.executable, '-c', _PAUSE_SECOND] if not workers else None)

        def _create_windows_job(self, process):
            workers.append(process)
            return super()._create_windows_job(process)

    monkeypatch.setattr('firmavex.desktop.universal.DesktopController',
                        lambda parent: DesktopController(parent, _supervisor_factory=ObservedSupervisor))
    monkeypatch.setattr('firmavex.desktop.universal.QFileDialog.getExistingDirectory', lambda *a: str(root))
    main = MainWindow(data_root=tmp_path / 'app')
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend('verilog-icarus')
    child = main._universal_window
    log = tmp_path / 'diagnostics.jsonl'
    recorder = qt_diagnostics.install_qt_diagnostics(QApplication.instance(), log)
    try:
        child.verify_folder_button.click()
        table = child.verification_table
        qtbot.waitUntil(lambda: table.rowCount() == 3 and table.item(1, 1).text() == 'checking',
                        timeout=20000)
        assert table.item(0, 1).text() == 'hash_match'
        assert len(workers) == 1 and workers[0].returncode is None
        if action == 'minimized_close':
            # The owner stays blocked until the deferred close releases the modal.
            child.showMinimized()
            qtbot.waitUntil(child.isMinimized)
            assert child.busy and QApplication.activeModalWidget() is child
        if action == 'cancel':
            child.cancel_button.click()
        else:
            assert not (main if action == 'main_close' else child).close()
        assert child.busy and not child.cancel_button.isEnabled()
        assert not child.close_button.isEnabled()
        assert main.isVisible() and QApplication.activeModalWidget() is child
        assert not child.verify_folder_button.isEnabled()
        assert not main.open_backend('riscv32-virt')
        qtbot.waitUntil(lambda: not child.busy, timeout=20000)
        assert workers[0].returncode == 0
        assert all(pipe.closed for pipe in (workers[0].stdin, workers[0].stdout, workers[0].stderr))
        session = child._verification_session
        assert session['status'] == 'cancelled' and session['success'] is False
        assert session['provenance']['partial'] and session['completed'] == 1
        assert [row['state'] for row in session['items']] == ['hash_match', 'cancelled', 'not_checked']
        assert child.isVisible() == (action == 'cancel')
        assert main.isVisible() == (action != 'main_close')
        if action == 'cancel':
            assert child.close_button.isEnabled()
            child.close_button.click()
        assert QApplication.activeModalWidget() is None
        assert archive(root) == before and len(workers) == 1

        if action != 'main_close':
            nav = main.navigation
            qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=nav.visualItemRect(nav.item(1)).center())
            assert nav.currentRow() == 1
            assert main.open_backend('verilog-icarus')
            assert main._universal_window is child and child.verify_folder_button.isEnabled()
            if action == 'minimized_close':
                qtbot.waitUntil(lambda: child.windowHandle().isExposed() and not child.isMinimized())
                assert QApplication.activeModalWidget() is child
            assert child._verification_session == session and len(workers) == 1
            child.verify_folder_button.click()
            qtbot.waitUntil(lambda: not child.busy, timeout=20000)
            assert len(workers) == 2 and workers[1].returncode == 0
            assert child._verification_session['status'] == 'verified'
            assert archive(root) == before
    finally:
        if child.busy:
            child.controller.cancel()
            qtbot.waitUntil(lambda: not child.busy, timeout=20000)
        recorder.close()
        main.close()

    raw = log.read_text(encoding='utf-8')
    assert root.name not in raw
    records = [json.loads(line) for line in raw.splitlines()]
    assert len({r['session_id'] for r in records}) == 1
    phases = [(r['phase'], r['outcome']) for r in records if r['record_type'] == 'backend_verification']
    expected = [('started', None), ('cancel_requested', None), ('result', 'cancelled')]
    if action != 'main_close':
        expected += [('started', None), ('result', 'verified')]
    assert phases == expected
    closes = [(r['accepted'], r['busy']) for r in records if r['record_type'] == 'backend_close']
    if action != 'cancel':
        assert closes[:2] == [(False, True), (True, False)]

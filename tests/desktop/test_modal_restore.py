"""Restore a retained modal backend without dropping its previous window state."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from firmavex.desktop.window import MainWindow


@pytest.mark.parametrize("close_first", [False, True], ids=["visible", "closed"])
@pytest.mark.parametrize("maximized", [False, True], ids=["normal", "maximized"])
def test_reopening_minimized_workspace_restores_modal(qtbot, tmp_path, close_first, maximized):
    main = MainWindow(data_root=tmp_path)
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    child = main._universal_window
    qtbot.waitUntil(lambda: child.windowHandle().isExposed())

    # A minimized window can remain Qt-visible and continue blocking the owner.
    state = Qt.WindowState.WindowMaximized if maximized else Qt.WindowState.WindowNoState
    child.setWindowState(state | Qt.WindowState.WindowMinimized)
    assert child.isMinimized() and QApplication.activeModalWidget() is child
    if close_first:
        assert child.close()
        assert QApplication.activeModalWidget() is None
        assert not child.isMinimized()

    assert main.open_backend("verilog-icarus")
    assert main._universal_window is child and not child.busy
    assert not child.isMinimized() and child.isMaximized() == maximized
    qtbot.waitUntil(lambda: child.windowHandle().isExposed())
    QApplication.processEvents()
    assert child.isVisible() and not child.isMinimized()
    assert QApplication.activeModalWidget() is child
    assert child.close() and QApplication.activeModalWidget() is None
    nav = main.navigation
    qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=nav.visualItemRect(nav.item(1)).center())
    assert main.pages.currentIndex() == 1


@pytest.mark.parametrize("reopen_in_picker", [False, True], ids=["closed", "reused"])
@pytest.mark.parametrize("action", ["verify", "summary"])
def test_close_invalidates_outstanding_folder_choice(qtbot, tmp_path, monkeypatch,
                                                     reopen_in_picker, action):
    main = MainWindow(data_root=tmp_path / "app")
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    child = main._universal_window
    run = tmp_path / "saved"
    run.mkdir()
    child.active_run = run
    child.record = {"schema_version": 1, "status": "passed", "evidence": {
        "admission": {"profile": {"id": "verilog-icarus"}},
        "measurement_mode": "synthetic_test"}}
    child._refresh()
    starts = []

    def observe_start(command, payload):
        starts.append((command, payload))
        return False

    def close_during_picker(owner, title):
        # A native picker can dispatch close and reopen before returning.
        assert owner is child and child.close()
        assert QApplication.activeModalWidget() is None
        if reopen_in_picker:
            assert main.open_backend("verilog-icarus")
        return str(tmp_path)

    monkeypatch.setattr(child.controller, "start", observe_start)
    picker = "firmavex.desktop.universal.QFileDialog.getExistingDirectory"
    monkeypatch.setattr(picker, close_during_picker)
    choose = child.verify_folder if action == "verify" else lambda: child.save_summary("pdf")
    choose()
    assert not starts and not list(tmp_path.glob("firmavex-summary-*"))
    if not reopen_in_picker:
        assert main.open_backend("verilog-icarus")
    assert main._universal_window is child and QApplication.activeModalWidget() is child
    monkeypatch.setattr(picker, lambda *args: str(tmp_path))
    choose()
    if action == "verify":
        assert starts == [("backend_verify", {"run_dir": str(tmp_path)})]
    else:
        saved, = tmp_path.glob("firmavex-summary-*.pdf")
        assert saved.read_bytes().startswith(b"%PDF-") and not starts
    assert child.close() and QApplication.activeModalWidget() is None
    nav = main.navigation
    qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=nav.visualItemRect(nav.item(1)).center())
    assert main.pages.currentIndex() == 1

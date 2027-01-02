"""Restore a retained modal backend without dropping its previous window state."""

import pytest
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QFileDialog

from firmavex.desktop.window import MainWindow


@pytest.mark.parametrize("mode", [QFileDialog.FileMode.ExistingFile, QFileDialog.FileMode.Directory])
def test_workspace_close_releases_nested_picker(qtbot, tmp_path, mode):
    main = MainWindow(data_root=tmp_path / "app")
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    child = main._universal_window
    picker = QFileDialog(child, "Choose input", str(tmp_path))
    picker.setOption(QFileDialog.Option.DontUseNativeDialog)
    picker.setFileMode(mode)
    observed = {}

    def close_workspace():
        try:
            observed["active"] = QApplication.activeModalWidget() is picker
            observed["closed"] = child.close()
            observed["still_visible"] = picker.isVisible()
        finally:
            # Always exit the nested event loop, even when the regression returns.
            if picker.isVisible():
                picker.reject()

    QTimer.singleShot(0, close_workspace)
    assert picker.exec() == QFileDialog.DialogCode.Rejected
    assert observed == {"active": True, "closed": True, "still_visible": False}
    assert not child.isVisible() and QApplication.activeModalWidget() is None
    nav = main.navigation
    qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=nav.visualItemRect(nav.item(1)).center())
    assert main.pages.currentIndex() == 1
    assert main.open_backend("verilog-icarus")
    assert main._universal_window is child and QApplication.activeModalWidget() is child
    assert child.close() and QApplication.activeModalWidget() is None


def test_workspace_close_leaves_main_window_picker_alone(qtbot, tmp_path):
    main = MainWindow(data_root=tmp_path / "app")
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    picker = QFileDialog(main, "Choose project", str(tmp_path))
    picker.setOption(QFileDialog.Option.DontUseNativeDialog)
    picker.open()
    try:
        assert QApplication.activeModalWidget() is picker
        assert main._universal_window.close()
        assert picker.isVisible() and QApplication.activeModalWidget() is picker
    finally:
        picker.reject()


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


@pytest.mark.parametrize("mode", ["active", "inactive", "shutdown", "both-minimized"])
def test_workspace_close_preserves_owner_state(qtbot, tmp_path, monkeypatch, mode):
    main = MainWindow(data_root=tmp_path / "owner")
    qtbot.addWidget(main)
    main.showMaximized()
    assert main.open_backend("verilog-icarus")
    child = main._universal_window
    main.setWindowState(Qt.WindowState.WindowMaximized | Qt.WindowState.WindowMinimized)
    if mode == "both-minimized":
        child.showMinimized()
    # Model the foreground state independently of the CI window manager.
    monkeypatch.setattr(child, "isActiveWindow", lambda: mode != "inactive")
    monkeypatch.setattr(main, "_closing", mode == "shutdown")
    assert main.isMinimized() and QApplication.activeModalWidget() is child
    assert child.close()
    assert main.isMaximized()
    assert main.isMinimized() == (mode != "active")
    assert QApplication.activeModalWidget() is None

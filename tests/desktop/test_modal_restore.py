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

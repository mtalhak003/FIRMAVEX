"""A finished job must not block modal release on unrelated directory I/O."""

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from firmavex.desktop.window import MainWindow
from tests.desktop.test_universal import Controller


@pytest.fixture
def workspace(qtbot, tmp_path, monkeypatch):
    controller = Controller()
    monkeypatch.setattr("firmavex.desktop.universal.DesktopController", lambda parent: controller)
    main = MainWindow(Controller(), data_root=tmp_path / "app")
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    window = main._universal_window
    root = window.data_root / "runs"
    (root / "first").mkdir(parents=True)
    window.refresh_history()
    window.history.setCurrentRow(0)
    scans = []
    iterdir = Path.iterdir

    def observe(path):
        if path == root:
            scans.append(path)
        return iterdir(path)

    monkeypatch.setattr(Path, "iterdir", observe)
    yield main, window, root, scans
    if controller.busy:
        controller.finish(error={"category": "cancelled", "message": "Test cleanup"})
    main.close()


@pytest.mark.parametrize("command", [
    "backend_verify", "backend_verification_review", "backend_export", "backend_inspect",
])
def test_cancelled_review_keeps_selection_without_rescanning(workspace, command):
    _, window, root, scans = workspace
    selected = window.history.currentItem()
    assert window._start(command, {"run_dir": str(root / "first")})
    window.cancel()
    assert window.controller.cancelled
    window.controller.finish(error={"category": "cancelled", "message": "Test cancellation"})
    assert not scans
    assert window.history.currentItem() is selected
    assert window.open_selected_button.isEnabled() and window.verify_button.isEnabled()


def test_verification_and_both_exports_leave_history_untouched(workspace, tmp_path, monkeypatch):
    _, window, root, scans = workspace
    selected = window.history.currentItem()
    window.active_run = root / "first"
    window.record = {"status": "passed", "evidence": {"measurement_mode": "synthetic_test"}}
    window._refresh()
    monkeypatch.setattr("firmavex.desktop.universal.QFileDialog.getExistingDirectory",
                        lambda *args: str(tmp_path))
    stats = []
    stat = Path.stat

    def observe_stat(path, *args, **kwargs):
        if path == root:
            stats.append(path)
        return stat(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", observe_stat)
    window.verify_selected()
    window.controller.finish({"status": "verified", "items": [], "read_only": True})
    window.export_verification_report()
    window.controller.finish({"freshness": {"state": "unchanged"}, "report": "verification.txt"})
    window.export()
    destination = window.controller.calls[-1][1]["output_dir"]
    window.controller.finish({"status": "exported", "destination": destination,
                              "files": {"REPORT.md": "0" * 64, "result.json": "1" * 64}})
    assert [name for name, _ in window.controller.calls] == [
        "backend_verify", "backend_verification_review", "backend_export"]
    assert not scans and not stats
    assert window.history.currentItem() is selected
    assert destination in window.export_feedback_label.text()


def test_summary_reapplies_outcome_filter_without_rebuilding_rows(workspace):
    _, window, root, scans = workspace
    selected = window.history.currentItem()
    window.outcome_filter.setCurrentIndex(window.outcome_filter.findData("no_failure"))
    assert selected.isHidden()
    window.inspect_history_summaries()
    assert window.controller.calls[-1][0] == "backend_history"
    window.controller.finish({"entries": [
        {"run_dir": str(root / "first"), "inspection": "validated", "fields": {"status": "passed"}}
    ]})
    assert not scans
    assert window.history.currentItem() is selected and not selected.isHidden()
    assert "validated" in selected.text() and window.open_selected_button.isEnabled()
    (root / "external").mkdir()
    window.history_refresh_button.click()
    assert scans == [root] and window.history.count() == 2
    assert "validated" not in window.history.currentItem().text()


@pytest.mark.parametrize("command", ["backend_verify", "backend_execute"])
def test_close_releases_owner_before_history_io(workspace, qtbot, command):
    main, window, root, scans = workspace
    assert window._start(command, {"run_dir": str(root / "first")}, output=root / "partial")
    if command == "backend_execute":
        (root / "partial").mkdir()
    assert not window.close() and window.controller.cancelled
    assert QApplication.activeModalWidget() is window
    window.controller.finish(error={"category": "cancelled", "message": "Test cancellation"})
    assert not window.isVisible() and QApplication.activeModalWidget() is None
    assert not scans
    nav = main.navigation
    qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=nav.visualItemRect(nav.item(1)).center())
    assert main.pages.currentIndex() == 1
    assert main.open_backend("verilog-icarus") and main._universal_window is window
    assert scans == ([root] if command == "backend_execute" else [])
    assert window.history.count() == (2 if command == "backend_execute" else 1)
    assert window.history.currentItem().text() == "first"
    assert window.close() and main.open_backend("verilog-icarus")
    assert len(scans) == (1 if command == "backend_execute" else 0)


@pytest.mark.parametrize("command", ["backend_execute", "backend_configuration_execute", "backend_reproduce"])
def test_run_attempt_refreshes_history_even_after_an_error(workspace, command):
    _, window, root, scans = workspace
    assert window._start(command, {}, output=root / "partial")
    (root / "partial").mkdir()
    window.controller.finish(error={"category": "worker_error", "message": "Test interruption"})
    assert scans == [root]
    assert window.history.count() == 2 and window.history.currentItem().text() == "first"

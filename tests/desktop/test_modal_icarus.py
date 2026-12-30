"""Exercise the Issue #19 sequence in one session with a real Icarus worker."""

import json
import os
from pathlib import Path
import subprocess

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog

from firmavex.desktop import qt_diagnostics
from firmavex.desktop.window import MainWindow
from tests.desktop.test_batch48_real_export import checked_export, checked_result
from tests.desktop.test_real_universal import _require


def _choose_folder(owner, title, folder, cancel):
    """Drive an actual Qt dialog, restricted to the test's own selections."""
    dialog = QFileDialog(owner, title, str(folder))
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
    dialog.setFileMode(QFileDialog.FileMode.Directory)
    dialog.setDirectory(str(folder))
    watchdog = QTimer(dialog)
    watchdog.setSingleShot(True)
    watchdog.timeout.connect(dialog.reject)
    watchdog.start(5000)
    QTimer.singleShot(0, dialog.reject if cancel else dialog.accept)
    try:
        result = dialog.exec()
        assert watchdog.isActive(), "Folder dialog did not return"
        if cancel:
            assert result == QFileDialog.DialogCode.Rejected
            return ""
        assert result == QFileDialog.DialogCode.Accepted
        selected, = dialog.selectedFiles()
        assert Path(selected).samefile(folder)
        return selected
    finally:
        watchdog.stop()
        dialog.deleteLater()


def _xdotool(*args):
    """Never inject input into the developer's desktop."""
    if (QApplication.platformName() != "xcb"
            or os.environ["DISPLAY"] != os.environ["FIRMAVEX_TEST_XVFB_DISPLAY"]
            or not Path(os.environ["XAUTHORITY"]).parent.name.startswith("xvfb-run.")):
        raise RuntimeError("X11 input requires the isolated tools/check_modal_x11.sh display")
    return subprocess.check_output(["xdotool", *args], timeout=3)


def _wait_active(qtbot, window):
    qtbot.waitUntil(lambda: window.isActiveWindow() and window.windowHandle().isExposed())
    assert int(_xdotool("getactivewindow")) == int(window.winId())


def _x11_click(qtbot, widget, position):
    _wait_active(qtbot, widget.window())
    point = widget.mapToGlobal(position)
    assert QApplication.widgetAt(point) is widget
    _xdotool("mousemove", str(point.x()), str(point.y()), "click", "1")


def test_real_desktop_icarus_verify_export_close_and_reopen(qtbot, tmp_path, monkeypatch):
    _require("verilog-icarus")
    main = MainWindow(data_root=tmp_path / "application data")
    qtbot.addWidget(main)
    main.show()
    assert main.open_backend("verilog-icarus")
    workspace = main._universal_window

    def idle():
        qtbot.waitUntil(lambda: not workspace.busy, timeout=30000)
        assert QApplication.activeModalWidget() is workspace

    x11 = "FIRMAVEX_TEST_XVFB_DISPLAY" in os.environ
    cycles = 0

    def close_and_reopen():
        nonlocal cycles
        if x11:
            _wait_active(qtbot, workspace)
            _xdotool("key", "alt+F4")
            qtbot.waitUntil(lambda: not workspace.isVisible())
        else:
            assert workspace.close()
        assert not workspace.isVisible() and QApplication.activeModalWidget() is None
        nav = main.navigation
        for row in (1, 0):
            position = nav.visualItemRect(nav.item(row)).center()
            if x11:
                assert main.pages.currentIndex() != row
                if row == 0:
                    # The first click must work without forcing focus. Exercise
                    # the desktop switcher path before the return click.
                    wid = str(int(main.winId()))
                    _xdotool("windowminimize", wid)
                    qtbot.waitUntil(main.isMinimized)
                    _xdotool("windowactivate", wid)
                    qtbot.waitUntil(lambda: not main.isMinimized())
                _x11_click(qtbot, nav.viewport(), position)
                qtbot.waitUntil(lambda: main.pages.currentIndex() == row)
            else:
                qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=position)
            assert main.pages.currentIndex() == row
        if x11:
            _x11_click(qtbot, main.hdl_button, main.hdl_button.rect().center())
            qtbot.waitUntil(workspace.isVisible)
        else:
            assert main.open_backend("verilog-icarus")
        assert main._universal_window is workspace
        qtbot.waitUntil(lambda: workspace.windowHandle().isExposed() and not workspace.isMinimized())
        idle()
        cycles += 1

    def pick(button, folder, *, cancel=False):
        choices = []

        def choose(owner, title):
            assert owner is workspace
            choices.append(_choose_folder(owner, title, folder, cancel))
            return choices[-1]

        monkeypatch.setattr(QFileDialog, "getExistingDirectory", choose)
        assert button.isEnabled()
        button.click()
        assert len(choices) == 1 and bool(choices[0]) == (not cancel)
        assert workspace.busy == (not cancel)
        idle()

    soak = os.environ.get("FIRMAVEX_MODAL_SOAK") == "1"
    log = tmp_path / "modal.jsonl"
    recorder = qt_diagnostics.install_qt_diagnostics(QApplication.instance(), log) if soak else None
    try:
        workspace.check_runtime()
        idle()
        assert workspace._ready
        workspace.prepare_example()
        idle()
        assert workspace._example_source == workspace.source_edit.text()
        workspace.trust_box.setChecked(True)
        workspace.execute()
        idle()
        record = checked_result(workspace, "passed", "real_simulation")
        run = workspace.active_run

        def archive():
            return {p.relative_to(run): p.read_bytes() for p in run.rglob("*") if p.is_file()}

        before = archive()
        assert before[Path("waveform.vcd")]
        # The optional long run keeps processing events between focus changes.
        for _ in range(3):
            close_and_reopen()
        if soak:
            for _ in range(10):
                qtbot.wait(60000)
                close_and_reopen()

        pick(workspace.open_button, run)
        assert workspace.active_run == run and workspace.record == record
        assert not workspace.trust_box.isChecked()
        pick(workspace.verify_folder_button, run)
        session = workspace._verification_session
        assert session["status"] == "verified"
        assert any(row["name"] == "waveform.vcd" and row["state"] == "hash_match"
                   for row in session["items"])

        reports = tmp_path / "new reports"
        reports.mkdir()
        pick(workspace.verification_export_button, reports, cancel=True)
        pick(workspace.export_button, reports, cancel=True)
        assert not list(reports.iterdir())
        pick(workspace.verification_export_button, reports)
        verification, = reports.glob("firmavex-verification-*/verification.txt")
        assert "waveform.vcd | hash_match" in verification.read_text(encoding="utf-8")
        pick(workspace.export_button, reports)
        exported, = reports.glob("firmavex-backend-export-*")
        checked_export(exported, record)
        hashes = json.loads((exported / "checksums.json").read_text(encoding="utf-8"))
        assert set(hashes) == {file.name for file in exported.iterdir()} - {"checksums.json"}
        assert "REPORT.md" in hashes
        waveform, = exported.glob("*.vcd")
        assert waveform.read_bytes() == before[Path("waveform.vcd")]
        close_and_reopen()
        assert workspace.active_run == run and workspace.record == record
        assert archive() == before
        if x11:
            print(f"X11 input via Xvfb: {cycles} close/navigate/minimize/restore/reopen cycles, "
                  f"{len(hashes)} export hashes matched")
    finally:
        if recorder:
            recorder.close()
        if workspace.busy:
            workspace.controller.cancel()
            qtbot.waitUntil(lambda: not workspace.busy, timeout=30000)
        main.close()

    if soak:
        records = [json.loads(line) for path in (log.with_suffix(".jsonl.1"), log) if path.exists()
                   for line in path.read_text(encoding="utf-8").splitlines()]
        beats = [r for r in records if r["record_type"] == "event_loop_heartbeat"]
        assert beats and len({r["session_id"] for r in records}) == 1
        assert any(r["record_type"] == "backend_verification" and r["outcome"] == "verified"
                   for r in records)
        assert any(r["record_type"] == "backend_close" and r["accepted"] and not r["busy"]
                   for r in records)
        print(f"Qt {beats[-1]['qt_platform']}, {len(beats)} retained heartbeats, "
              f"max delay {max(r['delay_ms'] for r in beats)} ms, {len(hashes)} export hashes")

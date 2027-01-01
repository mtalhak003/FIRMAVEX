"""Exercise the Issue #19 sequence in one session with a real Icarus worker."""

import json
import os
from pathlib import Path
import subprocess

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QFileDialog

from firmavex.backends.engine import inspect_run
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


def _x11_verify_click(qtbot, button):
    # After a folder dialog, Qt and Xfwm can still be processing pointer
    # crossings. Let Qt observe the real hover and press before releasing.
    _wait_active(qtbot, button.window())
    point = button.mapToGlobal(button.rect().center())
    assert QApplication.widgetAt(point) is button
    _xdotool("mousemove", str(point.x()), str(point.y()))
    qtbot.waitUntil(lambda: button.underMouse() and QCursor.pos() == point)
    assert QApplication.widgetAt(point) is button and button.isEnabled()
    assert not button.isDown()
    _xdotool("mousedown", "1")
    try:
        qtbot.waitUntil(button.isDown)
    finally:
        _xdotool("mouseup", "1")


def _archive(run):
    return {p.relative_to(run): p.read_bytes() for p in run.rglob("*") if p.is_file()}


def _check_waveform_export(folder, record, original):
    checked_export(folder, record)
    hashes = json.loads((folder / "checksums.json").read_text(encoding="utf-8"))
    assert set(hashes) == {file.name for file in folder.iterdir()} - {"checksums.json"}
    assert "REPORT.md" in hashes
    waveform, = folder.glob("*.vcd")
    assert waveform.read_bytes() == original[Path("waveform.vcd")]
    return len(hashes)


def _start_simulator(qtbot, workspace, source, marker):
    """Wait for VVP itself, so cancelling a probe or compile cannot pass."""
    output = []

    def observe(envelope):
        event = envelope.get("payload", {})
        if (event.get("type") == "backend_stage" and event.get("stage") == "simulation_output"
                and marker in event.get("stdout_preview", "")):
            output.append(True)

    workspace.source_edit.setText(str(source))
    workspace.trust_box.setChecked(True)
    assert workspace.run_button.isEnabled()
    workspace.controller.event.connect(observe)
    try:
        workspace.run_button.click()
        qtbot.waitUntil(lambda: bool(output) or not workspace.busy, timeout=20000)
        assert output and workspace.busy, workspace.status_label.text()
        assert workspace.cancel_button.isEnabled() and not workspace.run_button.isEnabled()
    finally:
        workspace.controller.event.disconnect(observe)


def _interrupt_runs(qtbot, workspace, tmp_path, x11, idle, close_and_reopen):
    retained = {}
    source = tmp_path / "interrupt.v"
    marker = "FIRMAVEX_SIMULATION_STARTED"
    source.write_text(f'module testbench; initial begin $display("{marker}"); '
                      'forever #1; end endmodule\n', encoding="ascii")
    default_timeout = workspace.timeout_spin.value()
    for action in ("cancel", "close", "timeout"):
        workspace.timeout_spin.setValue(3 if action == "timeout" else default_timeout)
        _start_simulator(qtbot, workspace, source, marker)
        run = workspace.active_run
        assert run not in retained
        if action == "close":
            close_and_reopen(running=True)
        else:
            if action == "cancel":
                button = workspace.cancel_button
                if x11:
                    _x11_click(qtbot, button, button.rect().center())
                else:
                    qtbot.mouseClick(button, Qt.LeftButton)
            idle()
            close_and_reopen()
        assert workspace.active_run == run and not workspace._closing
        expected = "infrastructure_failure" if action == "timeout" else "cancelled"
        result = checked_result(workspace, expected, "unverified")
        assert inspect_run(run) == result
        evidence = result["evidence"]
        assert any(marker in log["stdout"] for log in evidence["process_logs"])
        if action == "timeout":
            assert "TimeoutError: Backend deadline exceeded" in evidence["error"]
        assert not workspace.reproduce_button.isEnabled()
        retained[run] = _archive(run)
    workspace.timeout_spin.setValue(default_timeout)
    return retained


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

    def close_and_reopen(*, running=False):
        nonlocal cycles
        assert workspace.busy == running
        if x11:
            _wait_active(qtbot, workspace)
            _xdotool("key", "alt+F4")
        else:
            assert workspace.close() == (not running)
        if x11 or running:
            qtbot.waitUntil(lambda: not workspace.isVisible(), timeout=30000 if running else 5000)
        assert not workspace.busy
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
        if x11 and button is workspace.verify_folder_button:
            with qtbot.waitSignal(button.clicked, timeout=8000):
                _x11_verify_click(qtbot, button)
        else:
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
        interrupted = _interrupt_runs(qtbot, workspace, tmp_path, x11, idle, close_and_reopen)
        if recorder:
            # Check the deferred close before the long run can rotate the log.
            events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            closes = [(e["accepted"], e["busy"]) for e in events if e["record_type"] == "backend_close"]
            assert closes == [(True, False), (False, True), (True, False), (True, False)]

        workspace.prepare_example()
        idle()
        assert workspace._example_source == workspace.source_edit.text()
        workspace.trust_box.setChecked(True)
        workspace.execute()
        idle()
        record = checked_result(workspace, "passed", "real_simulation")
        run = workspace.active_run

        assert run not in interrupted
        before = _archive(run)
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
        valid_hashes = _check_waveform_export(exported, record, before)
        valid_reports = _archive(reports)
        close_and_reopen()
        assert workspace.active_run == run and workspace.record == record
        assert _archive(run) == before

        # A VCD is not proof of a passing test. Keep the two sets of evidence
        # distinct even when the same parent folder is chosen both times.
        missing = tmp_path / "missing verdict.v"
        missing.write_text('module testbench; reg value=0; initial begin\n'
                           '$dumpfile("waveform.vcd"); $dumpvars(0,testbench);\n'
                           '#1 value=1; #1; $finish; end endmodule\n', encoding="ascii")
        workspace.source_edit.setText(str(missing))
        workspace.trust_box.setChecked(True)
        workspace.execute()
        idle()
        invalid = checked_result(workspace, "invalid_output", "real_simulation")
        invalid_run = workspace.active_run
        assert invalid_run != run and invalid_run not in interrupted
        invalid_before = _archive(invalid_run)
        assert invalid_before[Path("waveform.vcd")] != before[Path("waveform.vcd")]
        assert not workspace.reproduce_button.isEnabled()
        assert str(exported) not in workspace.export_feedback_label.text()
        pick(workspace.export_button, reports)
        second, = (p for p in reports.glob("firmavex-backend-export-*") if p != exported)
        invalid_hashes = _check_waveform_export(second, invalid, invalid_before)
        assert str(second) in workspace.export_feedback_label.text()
        close_and_reopen()
        assert workspace.active_run == invalid_run and workspace.record == invalid
        pick(workspace.open_button, run)
        assert workspace.active_run == run and workspace.record == record
        assert not workspace.trust_box.isChecked()
        assert str(second) not in workspace.export_feedback_label.text()
        assert _archive(run) == before and _archive(invalid_run) == invalid_before
        assert all((reports / name).read_bytes() == data for name, data in valid_reports.items())
        for folder, original in interrupted.items():
            assert _archive(folder) == original
        print(f"Qt {QApplication.platformName()}, {'XTEST' if x11 else 'Qt input'}, "
              f"{cycles} close/navigation/reopen cycles, "
              f"{valid_hashes} passed-run and {invalid_hashes} missing-verdict export hashes matched")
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
              f"max delay {max(r['delay_ms'] for r in beats)} ms, "
              f"{valid_hashes + invalid_hashes} export hashes")


def test_active_workspace_close_restores_minimized_owner(qtbot, tmp_path):
    """Xfwm can minimize the owner while leaving its modal workspace focused."""
    main = MainWindow(data_root=tmp_path / "owner")
    qtbot.addWidget(main)
    main.show()
    qtbot.waitUntil(lambda: main.windowHandle().isExposed())
    assert main.open_backend("verilog-icarus")
    workspace = main._universal_window
    qtbot.waitUntil(workspace.isActiveWindow)
    assert QApplication.activeModalWidget() is workspace
    x11 = "FIRMAVEX_TEST_XVFB_DISPLAY" in os.environ
    if x11:
        _wait_active(qtbot, workspace)
        _xdotool("windowminimize", str(int(main.winId())))
        qtbot.waitUntil(lambda: main.isMinimized() and not main.windowHandle().isExposed())
        _wait_active(qtbot, workspace)
        _xdotool("key", "ctrl+w")
    else:
        main.showMinimized()
        assert main.isMinimized() and workspace.isActiveWindow()
        assert workspace.close()
    qtbot.waitUntil(lambda: not workspace.isVisible())
    assert QApplication.activeModalWidget() is None
    qtbot.waitUntil(lambda: not main.isMinimized() and main.windowHandle().isExposed())
    nav = main.navigation
    assert main.pages.currentIndex() == 0
    point = nav.visualItemRect(nav.item(1)).center()
    if x11:
        _x11_click(qtbot, nav.viewport(), point)
    else:
        qtbot.mouseClick(nav.viewport(), Qt.LeftButton, pos=point)
    qtbot.waitUntil(lambda: main.pages.currentIndex() == 1)
    assert main.open_backend("verilog-icarus")
    assert main._universal_window is workspace and QApplication.activeModalWidget() is workspace
    assert workspace.close()

"""Opt-in Qt diagnostics tests use synthetic events and workers only."""

import json
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QEvent, Qt, QTimer
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QWidget

from firmavex.desktop import qt_diagnostics
from firmavex.desktop.controller import DesktopController
from firmavex.desktop.window import MainWindow


@pytest.fixture
def recorder(qtbot, tmp_path, monkeypatch):
    log_path = tmp_path / "qt-diagnostics.jsonl"
    monkeypatch.setenv(qt_diagnostics.ENVIRONMENT_VARIABLE, str(log_path))
    instance = qt_diagnostics.install_qt_diagnostics_from_environment(
        QApplication.instance()
    )
    assert instance is not None
    yield instance, log_path
    instance.close()


def _records(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_diagnostics_are_disabled_without_an_explicit_log_path(qtbot, monkeypatch):
    monkeypatch.delenv(qt_diagnostics.ENVIRONMENT_VARIABLE, raising=False)
    assert qt_diagnostics.install_qt_diagnostics_from_environment(
        QApplication.instance()
    ) is None
    assert qt_diagnostics.active_qt_diagnostics() is None


@pytest.mark.parametrize("platform", ["wayland", "xcb", "offscreen", "/private/plugin"])
def test_diagnostics_use_only_known_active_platforms(qapp, tmp_path, monkeypatch, platform):
    monkeypatch.setenv("QT_QPA_PLATFORM", "private-request:display=secret")
    monkeypatch.setattr(qapp, "platformName", lambda: platform)
    path = tmp_path / "platform.jsonl"
    diagnostics = qt_diagnostics.install_qt_diagnostics(qapp, path)
    try:
        diagnostics._heartbeat()
    finally:
        diagnostics.close()
    records = _records(path)
    expected = "other" if platform == "/private/plugin" else platform
    for kind in ("diagnostics_started", "event_loop_heartbeat"):
        assert any(row["record_type"] == kind and row["qt_platform"] == expected for row in records)
    assert "private" not in path.read_text(encoding="utf-8")


def test_modal_heartbeat_survives_rotation_and_tracks_restore(recorder, qtbot, tmp_path):
    diagnostics, path = recorder
    window = MainWindow(data_root=tmp_path / "app")
    qtbot.addWidget(window)
    window.show()
    window.show_setup()
    wizard = window._setup_wizard
    try:
        wizard.showMinimized()
        qtbot.waitUntil(wizard.isMinimized)
        diagnostics._handler.doRollover()
        diagnostics._heartbeat()
        minimized = _records(path)[-1]
        window.show_setup()
        qtbot.waitUntil(lambda: not wizard.isMinimized())
        diagnostics._heartbeat()
        restored = _records(path)[-1]
        assert minimized["modal_widget"]["minimized"] is True
        assert restored["modal_widget"]["minimized"] is False
        assert minimized["session_id"] == restored["session_id"]
        platform = QApplication.platformName()
        expected = platform if platform in qt_diagnostics._KNOWN_PLATFORMS else "other"
        assert minimized["qt_platform"] == restored["qt_platform"] == expected
    finally:
        wizard.reject()


def test_qt_events_capture_lifecycle_and_mouse_without_user_content(
    qtbot, recorder
):
    diagnostics, log_path = recorder
    root = QWidget()
    root.setWindowTitle("/private/person/firmware.elf")
    root.setObjectName("PRIVATE_WINDOW_NAME")
    button = QPushButton("SECRET_WIDGET_TEXT", root)
    button.setGeometry(0, 0, 140, 50)
    input_widget = QLineEdit(root)
    input_widget.setGeometry(0, 60, 140, 30)
    qtbot.addWidget(root)
    root.show()
    qtbot.waitUntil(root.isVisible)
    qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
    QCoreApplication.sendEvent(input_widget, QEvent(QEvent.Type.FocusIn))
    QCoreApplication.sendEvent(input_widget, QEvent(QEvent.Type.FocusOut))
    QApplication.processEvents()

    diagnostics.close()
    text = log_path.read_text(encoding="utf-8")
    records = _records(log_path)
    events = {entry.get("event") for entry in records if entry["record_type"] == "qt_event"}
    assert {"show", "focus_in", "focus_out", "mouse_press", "mouse_release"} <= events
    assert all("timestamp" in entry and "elapsed_ms" in entry for entry in records)
    assert "/private/person/firmware.elf" not in text
    assert "PRIVATE_WINDOW_NAME" not in text
    assert "SECRET_WIDGET_TEXT" not in text


def test_backend_window_transition_records_modal_visibility_and_activation(
    qtbot, recorder, tmp_path
):
    diagnostics, log_path = recorder
    window = MainWindow(data_root=tmp_path / "application data")
    qtbot.addWidget(window)
    window.show()
    window.show_backends()
    backend = window._universal_window
    assert backend is not None
    qtbot.waitUntil(backend.isVisible)
    assert backend.windowModality() == Qt.WindowModality.WindowModal
    diagnostics._heartbeat()
    backend.close()
    qtbot.waitUntil(lambda: not backend.isVisible())
    QApplication.processEvents()
    assert window.isVisible() and window.isEnabled()

    diagnostics.close()
    records = _records(log_path)
    assert any(r.get("modal_surface") and r["modal_widget"]["class"] == "UniversalWindow"
               for r in records)
    assert any(r["record_type"] == "backend_close" and r["accepted"] and not r["busy"]
               for r in records)
    backend_events = [
        entry for entry in records
        if entry["record_type"] == "qt_event"
        and entry.get("receiver_class") == "UniversalWindow"
    ]
    assert any(
        entry.get("event") == "show"
        and entry.get("receiver", {}).get("modality") == "WindowModal"
        for entry in backend_events
    )
    assert any(entry["event"] == "close" and entry["surface"] is not None for entry in backend_events)
    assert any(entry.get("event") == "hide" for entry in backend_events)
    assert all("modal_widget" in entry and "active_window_class" in entry
               for entry in backend_events)
    window.close()


def test_progress_burst_keeps_event_loop_live_and_records_queue_metrics(
    qtbot, recorder, tmp_path
):
    diagnostics, log_path = recorder
    private_marker = "/private/person/firmware-image.elf"
    event_count = 128

    class BurstSupervisor:
        def execute(self, command, payload, *, cancel_event, event_callback):
            for _ in range(event_count):
                event_callback({
                    "kind": "progress",
                    "payload": {"type": "synthetic_progress", "detail": private_marker},
                })
            return {
                "success": True,
                "native_execution": "experimental",
                "tools": {"identities": {}},
            }

    controller = DesktopController(_supervisor_factory=BurstSupervisor)
    window = MainWindow(controller, data_root=tmp_path / "application data")
    qtbot.addWidget(window)
    window.show()
    heartbeat_ticks = []
    timer = QTimer()
    timer.setInterval(10)
    timer.timeout.connect(lambda: heartbeat_ticks.append(True))
    timer.start()

    assert controller.start("doctor", {})
    qtbot.waitUntil(lambda: not controller.busy, timeout=5_000)
    qtbot.waitUntil(
        lambda: any(
            item["record_type"] == "event_loop_heartbeat"
            for item in _records(log_path)
        ),
        timeout=3_000,
    )
    timer.stop()
    diagnostics.close()

    heartbeat = next(
        item for item in _records(log_path)
        if item["record_type"] == "event_loop_heartbeat"
    )
    assert heartbeat_ticks
    assert heartbeat["progress_emitted"] == event_count
    assert heartbeat["progress_delivered"] == event_count
    assert heartbeat["progress_pending"] == 0
    assert heartbeat["progress_queue_delay_max_ms"] >= 0
    assert heartbeat["progress_handler_max_ms"] >= 0
    assert private_marker not in log_path.read_text(encoding="utf-8")
    window.close()


def test_diagnostic_log_rotates_with_one_bounded_backup(
    qtbot, tmp_path, monkeypatch
):
    monkeypatch.setattr(qt_diagnostics, "MAX_LOG_BYTES", 2_048)
    log_path = tmp_path / "rotating.jsonl"
    diagnostics = qt_diagnostics.install_qt_diagnostics(
        QApplication.instance(), log_path
    )
    widget = QWidget()
    qtbot.addWidget(widget)
    for _ in range(20):
        QCoreApplication.sendEvent(widget, QEvent(QEvent.Type.FocusIn))
    diagnostics.close()

    backup_path = Path(str(log_path) + ".1")
    assert log_path.stat().st_size <= 2_048
    assert backup_path.exists()
    assert backup_path.stat().st_size <= 2_048


def test_verification_diagnostics_do_not_echo_worker_text(recorder):
    diagnostics, log_path = recorder
    diagnostics.verification_event("result", "/private/unexpected-status")
    assert _records(log_path)[-1]["outcome"] is None
    assert "/private" not in log_path.read_text(encoding="utf-8")


def test_modal_blocking_events_preserve_window_decisions_without_child_fanout(qtbot, recorder):
    diagnostics, log_path = recorder
    root = QWidget()
    qtbot.addWidget(root)
    child = QPushButton(root)
    for kind in (QEvent.Type.WindowBlocked, QEvent.Type.WindowUnblocked):
        QCoreApplication.sendEvent(root, QEvent(kind))
        QCoreApplication.sendEvent(child, QEvent(kind))
    diagnostics.close()
    events = [(r["event"], r["receiver_class"]) for r in _records(log_path)
              if r.get("event") in {"window_blocked", "window_unblocked"}]
    assert events == [("window_blocked", "QWidget"), ("window_unblocked", "QWidget")]

"""Opt-in, privacy-bounded Qt event diagnostics for local desktop debugging."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import threading
import time
from uuid import uuid4

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QWindow
from PySide6.QtWidgets import QApplication, QWidget


ENVIRONMENT_VARIABLE = "FIRMAVEX_QT_DIAGNOSTICS_FILE"
MAX_LOG_BYTES = 1_048_576
BACKUP_COUNT = 1
HEARTBEAT_INTERVAL_MS = 1_000
_KNOWN_PLATFORMS = {"wayland", "wayland-egl", "xcb", "offscreen", "minimal", "windows", "cocoa"}

_EVENT_NAMES = {
    QEvent.Type.Close: "close",
    QEvent.Type.Expose: "expose",
    QEvent.Type.WindowBlocked: "window_blocked",
    QEvent.Type.WindowUnblocked: "window_unblocked",
    QEvent.Type.ApplicationStateChange: "application_state_change",
    QEvent.Type.WindowActivate: "window_activate",
    QEvent.Type.WindowDeactivate: "window_deactivate",
    QEvent.Type.FocusIn: "focus_in",
    QEvent.Type.FocusOut: "focus_out",
    QEvent.Type.Show: "show",
    QEvent.Type.Hide: "hide",
    QEvent.Type.EnabledChange: "enabled_change",
    QEvent.Type.WindowStateChange: "window_state_change",
    QEvent.Type.MouseButtonPress: "mouse_press",
    QEvent.Type.MouseButtonRelease: "mouse_release",
    QEvent.Type.MouseButtonDblClick: "mouse_double_click",
}

_active_diagnostics: QtDiagnostics | None = None


def _widget_state(widget: QWidget | None) -> dict | None:
    if widget is None:
        return None
    return {
        "class": type(widget).__name__,
        "visible": widget.isVisible(),
        "enabled": widget.isEnabled(),
        "modality": widget.windowModality().name,
    }


def _surface_state(handle: QWindow | None) -> dict | None:
    if handle is None:
        return None
    return {
        "visibility": handle.visibility().name,
        "exposed": handle.isExposed(),
        "active": handle.isActive(),
    }


class QtDiagnostics(QObject):
    """Record selected Qt lifecycle events and aggregate worker progress timing."""

    def __init__(self, application: QApplication, log_path: Path):
        super().__init__(application)
        self.application = application
        # Use the loaded plugin, never the requested platform or display address.
        platform = application.platformName()
        self._qt_platform = platform if platform in _KNOWN_PLATFORMS else "other"
        self._session_id = uuid4().hex
        self._started_ns = time.monotonic_ns()
        self._last_heartbeat_ns = self._started_ns
        self._closed = False
        self._metrics_lock = threading.Lock()
        self._progress_emitted = 0
        self._progress_delivered = 0
        self._progress_queue_delay_ns_max = 0
        self._progress_handling_ns_max = 0
        self._progress_handling_ns_total = 0
        self._progress_handling_ns_count = 0

        self._logger = logging.Logger(f"firmavex.qt_diagnostics.{id(self)}")
        self._logger.propagate = False
        self._handler = RotatingFileHandler(
            log_path, maxBytes=MAX_LOG_BYTES, backupCount=BACKUP_COUNT, encoding="utf-8"
        )
        self._handler.setFormatter(logging.Formatter("%(message)s"))
        self._logger.addHandler(self._handler)
        self._logger.setLevel(logging.INFO)

        self._timer = QTimer(self)
        self._timer.setInterval(HEARTBEAT_INTERVAL_MS)
        self._timer.timeout.connect(self._heartbeat)
        self.application.installEventFilter(self)
        self.application.aboutToQuit.connect(self.close)
        self._timer.start()
        self._write("diagnostics_started", {"schema_version": 1, "qt_platform": self._qt_platform})

    def _write(self, record_type: str, values: dict) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "elapsed_ms": round((time.monotonic_ns() - self._started_ns) / 1_000_000, 3),
            "record_type": record_type,
            "session_id": self._session_id,
            **values,
        }
        self._logger.info(json.dumps(record, separators=(",", ":"), sort_keys=True))

    def backend_close(self, *, accepted: bool, busy: bool) -> None:
        self._write("backend_close", {"accepted": accepted, "busy": busy})

    def verification_event(self, phase: str, status: object = None) -> None:
        # Never log a worker-supplied string without checking the fixed vocabulary.
        outcome = status if type(status) is str and status in {
            "cancelled", "verified", "failed", "unavailable"
        } else None
        self._write("backend_verification", {"phase": phase, "outcome": outcome})

    def eventFilter(self, receiver: QObject, event: QEvent) -> bool:
        name = _EVENT_NAMES.get(event.type())
        if name is None:
            return False

        widget = receiver if isinstance(receiver, QWidget) else None
        # State changes propagate to every child and can rotate away the incident.
        if (widget is not None and not widget.isWindow()
                and name in {"window_activate", "window_deactivate", "window_blocked",
                             "window_unblocked", "enabled_change", "show", "hide"}):
            return False
        window = widget.window() if widget is not None else self.application.activeWindow()
        focus = self.application.focusWidget()
        modal = self.application.activeModalWidget()
        self._write(
            "qt_event",
            {
                "event": name,
                "spontaneous": event.spontaneous(),
                "surface": _surface_state(receiver if isinstance(receiver, QWindow)
                                          else widget.windowHandle() if widget is not None else None),
                "receiver_class": type(receiver).__name__,
                "window": _widget_state(window),
                "receiver": _widget_state(widget),
                "active_window_class": type(self.application.activeWindow()).__name__
                if self.application.activeWindow() is not None else None,
                "focus_widget_class": type(focus).__name__ if focus is not None else None,
                "modal_widget": _widget_state(modal),
            },
        )
        return False

    def progress_emitted(self) -> int:
        """Return a monotonic timestamp for one worker event and count its emission."""
        emitted_ns = time.monotonic_ns()
        with self._metrics_lock:
            self._progress_emitted += 1
        return emitted_ns

    def progress_delivered(
        self, emitted_ns: int, started_ns: int, handling_ns: int
    ) -> None:
        queue_delay_ns = max(0, started_ns - emitted_ns)
        with self._metrics_lock:
            self._progress_delivered += 1
            self._progress_queue_delay_ns_max = max(
                self._progress_queue_delay_ns_max, queue_delay_ns
            )
            self._progress_handling_ns_max = max(
                self._progress_handling_ns_max, handling_ns
            )
            self._progress_handling_ns_total += handling_ns
            self._progress_handling_ns_count += 1

    def _heartbeat(self) -> None:
        now_ns = time.monotonic_ns()
        interval_ns = HEARTBEAT_INTERVAL_MS * 1_000_000
        with self._metrics_lock:
            progress = {
                "progress_emitted": self._progress_emitted,
                "progress_delivered": self._progress_delivered,
                "progress_pending": max(0, self._progress_emitted - self._progress_delivered),
                "progress_queue_delay_max_ms": round(
                    self._progress_queue_delay_ns_max / 1_000_000, 3
                ),
                "progress_handler_max_ms": round(
                    self._progress_handling_ns_max / 1_000_000, 3
                ),
                "progress_handler_mean_ms": round(
                    self._progress_handling_ns_total
                    / max(1, self._progress_handling_ns_count)
                    / 1_000_000,
                    3,
                ),
            }
        modal = self.application.activeModalWidget()
        modal_state = _widget_state(modal)
        if modal_state is not None:
            modal_state["minimized"] = modal.isMinimized()
        self._write(
            "event_loop_heartbeat",
            {
                "qt_platform": self._qt_platform,
                "interval_ms": HEARTBEAT_INTERVAL_MS,
                "delay_ms": round(max(0, now_ns - self._last_heartbeat_ns - interval_ns) / 1_000_000, 3),
                "modal_widget": modal_state,
                "modal_surface": _surface_state(self.application.modalWindow()),
                **progress,
            },
        )
        self._last_heartbeat_ns = now_ns

    def close(self) -> None:
        global _active_diagnostics
        if self._closed:
            return
        self._closed = True
        self._timer.stop()
        self.application.removeEventFilter(self)
        self._logger.removeHandler(self._handler)
        self._handler.flush()
        self._handler.close()
        if _active_diagnostics is self:
            _active_diagnostics = None


def install_qt_diagnostics_from_environment(
    application: QApplication,
) -> QtDiagnostics | None:
    """Install diagnostics only when the user explicitly supplies a log path."""
    value = os.environ.get(ENVIRONMENT_VARIABLE)
    if not value:
        return None
    return install_qt_diagnostics(application, Path(value).expanduser())


def install_qt_diagnostics(
    application: QApplication, log_path: Path
) -> QtDiagnostics:
    """Install one diagnostic recorder for the current Qt application."""
    global _active_diagnostics
    if _active_diagnostics is not None:
        if _active_diagnostics.application is application:
            return _active_diagnostics
        raise RuntimeError("Qt diagnostics are already installed for another application.")
    diagnostics = QtDiagnostics(application, log_path)
    _active_diagnostics = diagnostics
    return diagnostics


def active_qt_diagnostics() -> QtDiagnostics | None:
    """Return the installed recorder without enabling diagnostics implicitly."""
    return _active_diagnostics

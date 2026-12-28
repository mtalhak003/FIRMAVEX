"""Offline, redacted snapshots of the selected backend result.

Only the fields below may reach the renderer. Never interpolate a log, path,
diagnostic, input vector, configuration or arbitrary metadata into the report.
"""

from datetime import datetime, timedelta
from html import escape
import os
from pathlib import Path
import re

from firmavex import __version__
from firmavex.backends.api import profiles
from firmavex.backends.engine import _validate_result
from firmavex.backends.security import artifact_name, checked_path
from firmavex.product.presentation import guidance
from firmavex.product.provenance import recorded


_MEANINGS = {
    "passed": "The check passed for this observation only.",
    "triggered": "The configured failure condition was observed.",
    "not_discovered": "No configured failure was found within the search budget.",
}
_MODES = ("real_firmware", "real_simulation", "synthetic_test", "unverified")
_UNKNOWN = "Unavailable"


def _utc(value):
    # datetime.fromisoformat also accepts arbitrary single-character separators.
    # Print a canonical UTC timestamp, never the supplied spelling.
    if type(value) is str and 20 <= len(value) <= 32 and value.endswith(("+00:00", "Z")):
        try:
            stamp = datetime.fromisoformat(value)
            if stamp.utcoffset() == timedelta(0):
                return stamp.strftime("%Y/%m/%d %H:%M:%S.%f")
        except ValueError:
            pass
    return _UNKNOWN


def _fields(record):
    if type(record) is not dict or len(record) != 3 or type(record.get("evidence")) is not dict:
        raise ValueError("Select a completed backend result.")
    evidence = record["evidence"]
    mode = evidence.get("measurement_mode", _UNKNOWN)
    if type(mode) is not str or ("measurement_mode" in evidence and mode not in _MODES):
        raise ValueError("Unsupported measurement type.")
    _validate_result(record)
    admission = evidence.get("admission")
    profile = admission.get("profile") if type(admission) is dict else None
    target = profile.get("id") if type(profile) is dict else None
    if type(target) is not str or target not in profiles or evidence.get("backend", target) != target:
        raise ValueError("Missing or conflicting saved target.")
    if (mode == "real_simulation" and target != "verilog-icarus"
            or mode == "real_firmware" and target == "verilog-icarus"):
        raise ValueError("Measurement does not match the saved target.")

    elapsed = evidence.get("elapsed_seconds")
    if elapsed is not None and not 0 <= elapsed < 10**10:
        raise ValueError("Invalid elapsed time.")
    provenance = admission.get("execution_provenance")
    host = recorded(admission) if type(provenance) is dict and len(provenance) <= 17 else None
    host = host or {}
    system = host.get("host_os")
    python = host.get("python_version", "")
    key = {"cortex-m3-mps2": "legacy_result", "riscv32-virt": "firmware",
           "verilog-icarus": "source"}[target]
    source = evidence.get(key)
    digest_key = "firmware_sha256" if key == "legacy_result" else "sha256"
    digest = source.get(digest_key) if type(source) is dict else None
    fields = [
        ("Target profile", target),
        ("Measurement", mode),
        ("Cleanup verified", {True: "Yes", False: "No"}.get(evidence.get("cleanup_verified"), _UNKNOWN)),
        ("Started (UTC)", _utc(admission.get("started_at_utc"))),
        ("Elapsed time", f"{elapsed:.3f} s" if elapsed is not None else _UNKNOWN),
        ("Recorded OS", system if system in ("Linux", "Windows", "Darwin") else _UNKNOWN),
        ("Recorded Python", python if re.fullmatch(r"[0-9]{1,2}\.[0-9]{1,2}\.[0-9]{1,3}", python) else _UNKNOWN),
    ]
    return fields, digest if type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest) else _UNKNOWN


def _document(record):
    fields, digest = _fields(record)
    status = record["status"]
    meaning = _MEANINGS.get(status, guidance(status))
    rows = "".join(f"<tr><th>{escape(label)}</th><td>{escape(value)}</td></tr>" for label, value in fields)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>FIRMAVEX run summary</title>
<style>
body {{ font: 11pt sans-serif; max-width: 50em; margin: 2em auto; color: #182839; }}
h1 {{ font-size: 19pt; }} h2 {{ font-size: 14pt; color: #18505a; }}
table {{ border-collapse: collapse; }} td, th {{ padding: 5px; text-align: left; }}
th {{ background: #eaf1f4; }} code {{ font-size: 9pt; overflow-wrap: anywhere; }}
</style></head>
<body><h1>FIRMAVEX run summary</h1>
<h2>Recorded outcome &middot; {escape(status)}</h2><p>{escape(meaning)}</p>
<table>{rows}</table>
<p><b>Recorded input SHA-256</b><br><code>{escape(digest)}</code></p>
<h2>Scope and follow-up</h2>
<p>This snapshot reflects the selected backend result. No execution or re-verification
was performed for this export. A recorded hash does not prove authenticity.
The result does not establish physical hardware safety or design correctness.</p>
<p>Open the original run in FIRMAVEX.<br>
Select Verify folder and review the evidence before explicitly repeating a trusted test in a fresh folder.</p>
<p>Generated by FIRMAVEX {escape(__version__)}. Paths, input values, logs and sources are omitted.</p>
</body></html>"""


def _pdf(html):
    # Render in memory so a failed conversion cannot claim a destination.
    from PySide6.QtCore import QBuffer, QIODevice, QThread
    from PySide6.QtGui import QFontInfo, QGuiApplication, QPdfWriter, QTextDocument

    if not isinstance(QGuiApplication.instance(), QGuiApplication) or not QThread.isMainThread():
        raise RuntimeError("PDF export requires the desktop application.")
    document = QTextDocument()
    # Without a usable font Qt can emit a complete PDF with no readable text.
    if not QFontInfo(document.defaultFont()).family():
        raise RuntimeError("PDF export requires an installed font.")
    buffer = QBuffer()
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly):
        raise RuntimeError("Unable to prepare PDF output.")
    writer = QPdfWriter(buffer)
    writer.setTitle("FIRMAVEX run summary")
    writer.setCreator("FIRMAVEX")
    writer.setAuthor("FIRMAVEX")
    writer.setResolution(96)
    document.setHtml(html)
    document.print_(writer)
    buffer.close()
    data = bytes(buffer.data())
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise RuntimeError("PDF rendering did not finish.")
    return data


def _location(value):
    """Reject protected locations before probing either supplied directory."""
    if not isinstance(value, (str, Path)) or not 1 <= len(str(value)) <= 4096:
        raise ValueError("Choose a local path.")
    path = Path(value)
    parts = [part.rstrip(" .").casefold() for part in re.split(r"[\\/]+", str(value))
             if part and part != "."]
    if any(a == "evidence" and b == "windows-sandbox" for a, b in zip(parts, parts[1:])):
        raise ValueError("Protected evidence cannot be used for reports.")
    if not path.is_absolute() or ".." in path.parts or any(not c.isprintable() for c in str(path)):
        raise ValueError("Choose an ordinary absolute path.")
    if os.name == "nt":
        from firmavex.product.offline_demo import _windows_archive_spelling
        _windows_archive_spelling(str(path))
    return path


def export_summary(record: dict, active_run: Path, destination: Path) -> Path:
    """Write a new private file outside the selected run in a stable local folder.

    Use on the GUI thread only. The selected in-memory snapshot is the sole
    source of report content. This does not lock out concurrent directory changes.
    """
    active_run = _location(active_run)
    destination = _location(destination)
    if destination.suffix not in (".html", ".pdf"):
        raise ValueError("Choose an absolute HTML or PDF destination.")
    artifact_name(destination.name)
    html = _document(record)
    data = _pdf(html) if destination.suffix == ".pdf" else html.encode("utf-8")
    run = checked_path(active_run, directory=True)
    checked_path(destination.parent, directory=True)
    # Account for case aliases and native short names as well as lexical overlap.
    if any(run.samefile(parent) for parent in destination.parents):
        raise ValueError("Save the summary outside the original run.")
    checked_path(destination, exists=False)
    with open(destination, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)) as stream:
        stream.write(data)
    return destination

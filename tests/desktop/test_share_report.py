"""Read the exported files, including the rendered PDF, with no runtime tools."""

import json
import os
from pathlib import Path
import subprocess

import pytest
from PySide6.QtPdf import QPdfDocument

from firmavex.backends.engine import inspect_run
from firmavex.desktop import share_report
from firmavex.product.provenance import declaration


_PRIVATE = 'private-marker<script>window.open("https://example.invalid")</script>'
_HASH = "0123456789abcdef" * 4


@pytest.fixture
def snapshot(tmp_path):
    run = tmp_path / "private-run"
    run.mkdir()
    profile = "verilog-icarus"
    record = {
        "schema_version": 1, "status": "invalid_output",
        "evidence": {
            "admission": {
                "attempt_id": _PRIVATE, "profile": {"id": profile}, "values": [],
                "started_at_utc": "2026-01-24T14:15:16+00:00",
                "source": str(run / "secret.v"),
                "execution_provenance": {**declaration(profile), "host_os": "Linux",
                                         "python_version": "3.12.4", "test_set_id": _PRIVATE},
            },
            "backend": profile, "measurement_mode": "real_simulation",
            "source": {"sha256": _HASH, "path": _PRIVATE},
            "elapsed_seconds": 0.125, "cleanup_verified": True,
            "stdout": _PRIVATE, "stderr": _PRIVATE, "error": _PRIVATE,
            "process_logs": [{"stdout": _PRIVATE}], "triggering_input": [987654321],
        },
    }
    (run / "result.json").write_text(json.dumps(record), encoding="utf-8")
    return run, inspect_run(run)


@pytest.mark.parametrize("suffix", [".html", ".pdf"])
def test_read_standalone_redacted_snapshot(qapp, snapshot, suffix, monkeypatch):
    run, record = snapshot
    original = (run / "result.json").read_bytes()
    destination = run.parent / ("share" + suffix)
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **k: pytest.fail("Export executed a command"))
    assert share_report.export_summary(record, run, destination) == destination
    assert list(run.iterdir()) == [run / "result.json"]
    assert original == (run / "result.json").read_bytes()
    assert record == json.loads(original)
    if os.name == "posix":
        assert destination.stat().st_mode & 0o077 == 0
    if suffix == ".pdf":
        reader = QPdfDocument()
        assert reader.load(str(destination)) == QPdfDocument.Error.None_
        assert reader.pageCount() >= 1
        text = "".join(reader.getAllText(i).text() for i in range(reader.pageCount()))
        reader.close()
    else:
        text = destination.read_text(encoding="utf-8")
        assert text.startswith("<!doctype html>")
        assert "default-src 'none'" in text
        for marker in ("<script", "href=", "src=", "<img", "https://", "file://"):
            assert marker not in text
    for term in ("invalid_output", "verilog-icarus", "real_simulation", "2026/01/24",
                 "0.125 s", "Linux", "3.12.4", "snapshot", "Verify folder"):
        assert term in text
    assert _HASH in "".join(text.split())
    for term in ("private-marker", "private-run", "secret.v", "987654321", "example.invalid"):
        assert term not in text


@pytest.mark.parametrize("profile,status,mode,key,hash_key", [
    ("cortex-m3-mps2", "not_discovered", "synthetic_test", "legacy_result", "firmware_sha256"),
    ("riscv32-virt", "triggered", "real_firmware", "firmware", "sha256"),
    ("verilog-icarus", "passed", "real_simulation", "source", "sha256"),
    ("verilog-icarus", "cancelled", "unverified", "source", "sha256"),
])
def test_use_selected_record_without_rereading_files(snapshot, profile, status, mode, key, hash_key):
    run, record = snapshot
    record["status"] = status
    evidence = record["evidence"]
    evidence["admission"]["profile"]["id"] = profile
    evidence["admission"]["values"] = [123456789, 1] if profile == "riscv32-virt" else []
    evidence.update(backend=profile, measurement_mode=mode, completion_observed=True)
    evidence[key] = {hash_key: "a" * 64}
    html = share_report.export_summary(record, run, run.parent / "snapshot.html").read_text()
    for value in (profile, status, mode, "a" * 64):
        assert value in html
    for value in ("invalid_output", _HASH, "123456789"):
        assert value not in html


def test_unknown_optional_metadata_is_not_rendered(snapshot):
    run, record = snapshot
    evidence = record["evidence"]
    evidence["admission"]["started_at_utc"] = _PRIVATE
    evidence["admission"]["execution_provenance"].update(host_os=_PRIVATE, python_version=_PRIVATE)
    evidence["source"]["sha256"] = _PRIVATE
    html = share_report.export_summary(record, run, run.parent / "snapshot.html").read_text()
    assert "private-marker" not in html and html.count("Unavailable") == 4


@pytest.mark.parametrize("key,bad", [
    ("schema_version", True), ("status", "incomplete"), ("status", _PRIVATE),
    ("backend", "riscv32-virt"), ("elapsed_seconds", float("nan")),
    ("elapsed_seconds", float("inf")), ("elapsed_seconds", 10**500),
    ("cleanup_verified", False), ("admission", {}), ("measurement_mode", []),
    ("measurement_mode", _PRIVATE), ("measurement_mode", "real_firmware"),
])
def test_refuse_invalid_or_inconsistent_results(snapshot, key, bad):
    run, record = snapshot
    record["status"] = "passed"
    (record if key in record else record["evidence"])[key] = bad
    output = run.parent / "refused.html"
    with pytest.raises(ValueError):
        share_report.export_summary(record, run, output)
    assert not output.exists()


def test_require_fresh_file_outside_run(snapshot):
    run, record = snapshot
    nested = run / "child"
    nested.mkdir()
    previous = run.parent / "existing.html"
    previous.write_bytes(b"keep")
    for destination in (previous, run / "same.html", nested / "child.html",
                        nested / ".." / ".." / "traversal.html", Path("relative.html"),
                        run.parent / "unsupported.txt", run.parent / "no-parent" / "report.html"):
        with pytest.raises((ValueError, OSError)):
            share_report.export_summary(record, run, destination)
    assert previous.read_bytes() == b"keep"
    assert list(nested.iterdir()) == []
    assert not (run / "same.html").exists()


def test_refuse_alias_into_run(snapshot):
    run, record = snapshot
    alias = run.parent / "alias"
    try:
        alias.symlink_to(run, target_is_directory=True)
    except OSError as exc:
        if os.name != "nt":
            raise
        pytest.skip(f"Creating a Windows symlink needs additional privileges: {exc}")
    with pytest.raises(ValueError):
        share_report.export_summary(record, run, alias / "leak.html")
    assert not (run / "leak.html").exists()


def test_no_resolved_font_refuses_blank_pdf(qapp, snapshot, monkeypatch):
    from PySide6.QtGui import QFontInfo

    run, record = snapshot
    destination = run.parent / "no-font.pdf"
    monkeypatch.setattr(QFontInfo, "family", lambda self: "")
    with pytest.raises(RuntimeError, match="installed font"):
        share_report.export_summary(record, run, destination)
    assert not destination.exists()


def test_render_failure_preserves_destination(snapshot, monkeypatch):
    run, record = snapshot
    destination = run.parent / "rejected.pdf"

    def failure(_html):
        raise RuntimeError("failed to render")

    monkeypatch.setattr(share_report, "_pdf", failure)
    with pytest.raises(RuntimeError, match="failed to render"):
        share_report.export_summary(record, run, destination)
    assert not destination.exists()


@pytest.mark.parametrize("protected", ["run", "destination"])
@pytest.mark.parametrize("spelling", ["evidence/./windows-sandbox", "EVIDENCE//Windows-Sandbox",
                                       r"Evidence\Windows-Sandbox", "evidence. /windows-sandbox."])
def test_reject_protected_path_before_any_access(monkeypatch, protected, spelling):
    # Construct lexical arguments only. No files, directories or archives exist
    # for this case. Even checking the unrelated argument first is forbidden.
    root = Path("C:/synthetic" if os.name == "nt" else "/synthetic")
    run = root / spelling / "run" if protected == "run" else root / "run"
    output = root / spelling / "report.html" if protected == "destination" else root / "report.html"

    def forbidden(*args, **kwargs):
        pytest.fail("Accessed a file or rendered a report before path rejection")

    monkeypatch.setattr(share_report, "checked_path", forbidden)
    monkeypatch.setattr(share_report, "_document", forbidden)
    with pytest.raises(ValueError, match="Protected evidence"):
        share_report.export_summary({}, run, output)


@pytest.mark.parametrize("bad", [None, [], {}, 1.0, True])
def test_malformed_freeform_metadata_is_omitted(snapshot, bad):
    run, record = snapshot
    evidence = record["evidence"]
    evidence["admission"]["started_at_utc"] = bad
    evidence["admission"]["execution_provenance"]["python_version"] = bad
    evidence["source"]["sha256"] = bad
    html = share_report.export_summary(record, run, run.parent / "malformed.html").read_text()
    assert html.count("Unavailable") == 4


def test_file_creation_failure_surfaces_to_ui_without_replacing_evidence(snapshot, monkeypatch):
    run, record = snapshot
    destination = run.parent / "failed.html"

    def denied(*args, **kwargs):
        raise PermissionError("write denied")

    monkeypatch.setattr(share_report, "open", denied, raising=False)
    with pytest.raises(PermissionError, match="write denied"):
        share_report.export_summary(record, run, destination)
    assert not destination.exists()
    assert inspect_run(run) == record

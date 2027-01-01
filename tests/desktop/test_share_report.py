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


@pytest.fixture
def arm_record():
    # Deliberately synthetic data for the renderer, never a run receipt.
    return dict(kind='firmavex_product_result', schema_version=1, state='completed', success=True,
                measurement_mode='real_firmware', execution_evidence='complete',
                firmware_sha256=_HASH, ended_at_utc='2026-01-24T12:00:00Z',
                operation='observation', termination='observation_complete',
                outcome='configured_failure_observed', observation_input=[987654321],
                triggering_input=[987654321], run_id=_PRIVATE, error={'detail': _PRIVATE},
                accounting=dict(strategy_id='observation', attempted_executions=1,
                                successful_executions=1, infrastructure_failures=0,
                                failure_triggering_executions=1, execution_budget=1,
                                aborted=False, budget_exhausted=True, failure_found=True))


@pytest.mark.parametrize('extension', ['html', 'pdf'])
def test_arm_summary_reads_only_safe_fields(qapp, arm_record, tmp_path, monkeypatch, extension):
    run = tmp_path / 'private-run'
    run.mkdir()
    target = tmp_path / ('result.' + extension)
    monkeypatch.setattr(subprocess, 'Popen', lambda *a, **k: pytest.fail('Unexpected command'))
    share_report.export_arm_summary(arm_record, run, target)
    if extension == 'html':
        text = target.read_text(encoding='utf-8')
        assert "default-src 'none'" in text and '<script' not in text
    else:
        reader = QPdfDocument()
        assert reader.load(str(target)) == QPdfDocument.Error.None_
        text = ''.join(reader.getAllText(i).text() for i in range(reader.pageCount()))
        reader.close()
    assert _HASH in ''.join(text.split())
    for marker in ('configured_failure_observed', 'Cortex-M3', 'Single observation',
                   'real_firmware', '2026/01/24', 'Inspect saved run'):
        assert marker in text
    for marker in ('987654321', 'private-marker', 'private-run', 'example.invalid', 'Verify folder'):
        assert marker not in text
    original = target.read_bytes()
    with pytest.raises((ValueError, FileExistsError)):
        share_report.export_arm_summary(arm_record, run, target)
    assert target.read_bytes() == original and list(run.iterdir()) == []


@pytest.mark.parametrize('key,bad', [
    ('measurement_mode', 'synthetic_test'), ('execution_evidence', 'incomplete'),
    ('schema_version', True), ('outcome', _PRIVATE), ('observation_input', [False]),
    ('triggering_input', None), ('state', 'cancelled'), ('firmware_sha256', _PRIVATE),
    ('accounting', None), ('success', 1), ('reproduction', {}),
    ('accounting.attempted_executions', 0), ('accounting.successful_executions', True),
    ('accounting.failure_triggering_executions', 2), ('accounting.infrastructure_failures', 1),
    ('accounting.budget_exhausted', False), ('accounting.aborted', True),
])
def test_arm_summary_rejects_invalid_or_partial_result_before_creation(arm_record, tmp_path, key, bad):
    parent, _, field = key.rpartition('.')
    (arm_record[parent] if parent else arm_record)[field] = bad
    run = tmp_path / 'run'
    run.mkdir()
    target = tmp_path / 'summary.html'
    assert not share_report.can_share_arm(arm_record, None)
    with pytest.raises(ValueError):
        share_report.export_arm_summary(arm_record, run, target)
    assert not target.exists()


def test_arm_summary_distinguishes_search_replay_and_inconsistent_repetitions(arm_record):
    record = arm_record
    record.pop('operation')
    record.pop('observation_input')
    record.update(termination='failure_found')
    record['accounting'].update(strategy_id='enumerative', execution_budget=16, budget_exhausted=False)
    assert 'Bounded search' in share_report._arm_document(record)
    record.update(termination='reproduction_complete', outcome='reproduction_inconsistent',
                  reproduction=dict(status='reproduction_inconsistent', requested_attempts=3,
                                    completed_observations=3, matching_observations=1, input=[987654321]))
    record['accounting'].update(strategy_id='reproduction', execution_budget=3,
                                budget_exhausted=True, successful_executions=3, attempted_executions=3)
    assert 'did not recur in every' in share_report._arm_document(record)
    record['outcome'] = record['reproduction']['status'] = 'reproduced_in_emulator'
    assert not share_report.can_share_arm(record, None)
    record['accounting']['failure_triggering_executions'] = 3
    record['reproduction']['matching_observations'] = 3
    assert share_report.can_share_arm(record, None)
    record['reproduction']['requested_attempts'] = 4
    assert not share_report.can_share_arm(record, None)


@pytest.mark.parametrize('change', ['cancel', 'selection', 'closing', 'busy', 'inside', 'ok'])
def test_arm_summary_rechecks_picker_context_and_keeps_full_export(
        qtbot, arm_record, tmp_path, monkeypatch, change):
    from firmavex.desktop.window import MainWindow
    from tests.desktop.test_window import SyntheticController
    controller = SyntheticController()
    window = MainWindow(controller, data_root=tmp_path / 'data')
    qtbot.addWidget(window)
    run = tmp_path / 'run'
    run.mkdir()
    window.active_run = run
    window._last_export = tmp_path / 'earlier'
    window.inspection = dict(state='completed', result=arm_record,
                             accounting_verification={'status': 'incomplete_receipts'})
    window._show_result(arm_record, inspection=window.inspection)
    button = window.summary_buttons['html']
    assert not button.isEnabled()
    window.inspection['accounting_verification']['status'] = 'receipt_accounting_consistent'
    window._refresh_enabled()
    assert button.isEnabled()
    def choose(*args):
        if change == 'selection':
            window.result_record = dict(arm_record)
        if change == 'closing':
            window._closing = True
        if change == 'busy':
            controller.busy = True
        return '' if change == 'cancel' else str(run if change == 'inside' else tmp_path)
    monkeypatch.setattr(window, '_choose_path', choose)
    button.click()
    controller.busy = False
    assert window._last_export == tmp_path / 'earlier'
    assert not controller.calls and not list(run.iterdir())
    assert len(list(tmp_path.glob('*.html'))) == int(change == 'ok')
    if change == 'inside':
        assert 'Summary export failed' in window.status_label.text()

"""Retain completed HDL diagnostics without converting invalid verdicts to passes.

Real-tool cases are local trusted testbenches; injected-process cases exercise
post-execution rejection only and are not firmware or simulator evidence.
"""

import hashlib
import json
import os
import threading

import pytest

from firmavex.backends import Limits, Request, execute, inspect_run
from firmavex.backends import implementations, tools
from firmavex.backends.report import export
from tests.backends.test_backends import required


@pytest.mark.parametrize("verdicts", [
    (),
    ("PASS", "PASS"),
    ("PASS", "FAIL"),
], ids=["missing-verdict", "duplicate-verdict", "contradictory-verdicts"])
def test_real_invalid_hdl_verdict_keeps_waveform_and_export(tmp_path, verdicts):
    required("iverilog", "vvp")
    source = tmp_path / "input.v"
    markers = "\n".join(f'$display("FIRMAVEX_TEST_RESULT={value}");' for value in verdicts)
    source.write_text(
        'module testbench; reg value=0; initial begin\n'
        '$dumpfile("waveform.vcd"); $dumpvars(0,testbench);\n'
        '#1 value=1; #1;\n' + markers + '\n$finish; end endmodule\n',
        encoding="ascii",
    )
    original = source.read_bytes()
    output = tmp_path / "run"
    result = execute(Request("verilog-icarus", source), output)
    assert result["status"] == "invalid_output", result
    evidence = result["evidence"]
    assert evidence["measurement_mode"] == "real_simulation"
    assert evidence["returncode"] == 0
    assert evidence["cleanup_verified"] is True
    assert len(evidence["cleanup"]) == 4
    assert all(item["reaped"] for item in evidence["cleanup"])
    assert len(evidence["artifacts"]) == 1
    artifact = evidence["artifacts"][0]
    waveform = (output / "waveform.vcd").read_bytes()
    assert b"$enddefinitions" in waveform
    assert artifact["name"] == "waveform.vcd"
    assert artifact["sha256"] == hashlib.sha256(waveform).hexdigest()
    assert artifact["size_bytes"] == len(waveform)
    assert inspect_run(output) == result

    destination = tmp_path / "report"
    exported = export(output, destination)
    assert exported["status"] == "exported"
    assert (destination / "waveform.vcd").read_bytes() == waveform
    assert "invalid_output" in (destination / "REPORT.md").read_text()
    checksums = json.loads((destination / "checksums.json").read_text())
    for name, expected in checksums.items():
        assert hashlib.sha256((destination / name).read_bytes()).hexdigest() == expected
    assert source.read_bytes() == original
    assert inspect_run(output) == result


def _injected_completed_simulation(tmp_path, monkeypatch, callback):
    """No child is launched: inject a completed invalid verdict for safety tests."""
    source = tmp_path / "input.v"
    source.write_text("module testbench; initial $finish; endmodule")
    output = tmp_path / "run"
    output.mkdir()
    paths = {}
    for name in ("iverilog", "vvp"):
        path = tmp_path / name
        path.write_text("synthetic identity only; never executed")
        paths[name] = str(path)
    monkeypatch.setattr(tools, "find_many", lambda names: paths)
    monkeypatch.setattr(implementations, "require_native_candidate", lambda profile: None)

    class InjectedProcesses:
        def __init__(self, cancel, limits):
            self.children, self.cleanup = [], []

        def run(self, args, cwd, **kwargs):
            if args[1] == "-V":
                return 0, "synthetic unit-test version", ""
            if args[1] == "-g2012":
                (cwd / "simulation.vvp").write_bytes(b"synthetic")
                return 0, "", ""
            assert args[1] == "-i"
            callback(cwd)
            return 0, "no result marker\n", ""

        def close(self):
            pass

    monkeypatch.setattr(implementations, "Processes", InjectedProcesses)
    return Request("verilog-icarus", source, limits=Limits(artifact_bytes=1024)), output, paths


@pytest.mark.parametrize("kind", ["oversized", "symlink", "hardlink"])
def test_invalid_verdict_still_rejects_unsafe_waveform(tmp_path, monkeypatch, kind):
    outside = tmp_path / "outside"
    outside.write_bytes(b"retained outside bytes")

    def artifact(output):
        path = output / "waveform.vcd"
        if kind == "oversized":
            path.write_bytes(b"x" * 1025)
        else:
            try:
                if kind == "symlink":
                    path.symlink_to(outside)
                else:
                    os.link(outside, path)
            except OSError as exc:
                pytest.skip(f"Native link creation unavailable: {exc}")

    request, output, _ = _injected_completed_simulation(tmp_path, monkeypatch, artifact)
    expected = {"oversized": "Aggregate artifact", "symlink": "Symlink", "hardlink": "hardlinked"}[kind]
    with pytest.raises(RuntimeError, match=expected) as caught:
        implementations.IcarusBackend().execute(request, output, threading.Event())
    assert caught.value.backend_evidence["artifacts"] == []
    assert caught.value.backend_evidence["cleanup_verified"] is True
    assert outside.read_bytes() == b"retained outside bytes"


@pytest.mark.parametrize("changed", ["iverilog", "vvp"])
def test_invalid_verdict_still_rejects_changed_tool(tmp_path, monkeypatch, changed):
    def mutation(output):
        (tmp_path / changed).write_text("changed during synthetic completion")

    request, output, _ = _injected_completed_simulation(tmp_path, monkeypatch, mutation)
    with pytest.raises(RuntimeError, match="Runtime executable changed") as caught:
        implementations.IcarusBackend().execute(request, output, threading.Event())
    assert caught.value.backend_evidence["artifacts"] == []
    assert caught.value.backend_evidence["cleanup_verified"] is True

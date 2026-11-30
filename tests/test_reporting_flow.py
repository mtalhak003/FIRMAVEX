"""Synthetic reporting-flow regressions; these cases never dispatch firmware."""
from src.firmavex.reporting.report import generate_failure_report

import pytest


def _search_discovery():
    """Synthetic search evidence; these unit cases never execute firmware."""
    return {"success": True, "failure_found": True,
            "triggering_input": 6, "execution_count": 7}


@pytest.mark.parametrize("values", [(0, 0, 0), (1, 0, 1)],
                         ids=["all-replays-negative", "inconsistent-replays"])
def test_nonreproducible_report_does_not_minimize(monkeypatch, values):
    from src.firmavex.reporting import report as reporting
    from src.firmavex.reproducer import reproducer
    monkeypatch.setattr(reporting, "search_failure", lambda **kwargs: _search_discovery())
    observed = []
    readings = iter(values)
    def observe(*args, **kwargs):
        observed.append(kwargs["set_value"])
        return {"success": True, "value": next(readings)}
    monkeypatch.setattr(reproducer, "observe_symbol", observe)
    monkeypatch.setattr(reporting, "minimize_integer_failure",
                        lambda **kwargs: pytest.fail("Nonreproducible evidence reached minimization"))

    result = generate_failure_report("synthetic.elf", "input", "failure", "complete", range(11))

    assert observed == [6, 6, 6]
    assert result["success"] is False
    assert result["failure_found"] is True and result["triggering_input"] == 6
    assert result["search_execution_count"] == 7
    assert result["reproducible"] is False and result["reproduction_attempts"] == 3
    assert result["minimal_triggering_input"] is None
    assert result["minimization_execution_count"] == 0


def test_reproducible_report_preserves_minimization_and_report_fields(monkeypatch):
    from src.firmavex.reporting import report as reporting
    from src.firmavex.reproducer import reproducer
    monkeypatch.setattr(reporting, "search_failure", lambda **kwargs: _search_discovery())
    monkeypatch.setattr(reproducer, "observe_symbol", lambda *args, **kwargs: {"success": True, "value": 1})
    minimized = []
    def minimize(**kwargs):
        minimized.append(kwargs)
        return {"success": True, "minimal_input": 6, "execution_count": 7}
    monkeypatch.setattr(reporting, "minimize_integer_failure", minimize)

    result = generate_failure_report("synthetic.elf", "input", "failure", "complete", range(11))

    assert minimized == [{"firmware_file": "synthetic.elf", "input_symbol": "input",
                          "triggering_input": 6, "failure_symbol": "failure",
                          "breakpoint": "complete", "minimum_input": 0, "failure_value": 1}]
    assert result == {"firmware_file": "synthetic.elf", "input_symbol": "input",
                      "failure_symbol": "failure", "failure_value": 1,
                      "failure_found": True, "search_execution_count": 7,
                      "triggering_input": 6, "reproducible": True,
                      "reproduction_attempts": 3, "minimal_triggering_input": 6,
                      "minimization_execution_count": 7, "success": True}


def test_infrastructure_failed_reproduction_still_prevents_minimization(monkeypatch):
    from src.firmavex.reporting import report as reporting
    from src.firmavex.reproducer import reproducer
    monkeypatch.setattr(reporting, "search_failure", lambda **kwargs: _search_discovery())
    observations = iter(({"success": False, "value": None},
                         {"success": True, "value": 1}, {"success": True, "value": 1}))
    monkeypatch.setattr(reproducer, "observe_symbol", lambda *args, **kwargs: next(observations))
    monkeypatch.setattr(reporting, "minimize_integer_failure",
                        lambda **kwargs: pytest.fail("Failed reproduction reached minimization"))
    result = generate_failure_report("synthetic.elf", "input", "failure", "complete", range(11))
    assert result["success"] is False and result["reproducible"] is False
    assert result["failure_found"] is True and result["triggering_input"] == 6
    assert result["reproduction_attempts"] == 3 and result["minimization_execution_count"] == 0
    assert result["minimal_triggering_input"] is None


@pytest.mark.parametrize("exception_type", [KeyboardInterrupt, SystemExit],
                         ids=["keyboard-interrupt", "system-exit"])
def test_reproduction_control_flow_exception_is_not_swallowed(monkeypatch, exception_type):
    from src.firmavex.reporting import report as reporting
    from src.firmavex.reproducer import reproducer
    monkeypatch.setattr(reporting, "search_failure", lambda **kwargs: _search_discovery())
    exception = exception_type("synthetic administrator cancellation")
    def interrupted(*args, **kwargs):
        raise exception
    monkeypatch.setattr(reproducer, "observe_symbol", interrupted)
    monkeypatch.setattr(reporting, "minimize_integer_failure",
                        lambda **kwargs: pytest.fail("Interrupted reproduction reached minimization"))
    with pytest.raises(exception_type) as caught:
        generate_failure_report("synthetic.elf", "input", "failure", "complete", range(11))
    assert caught.value is exception

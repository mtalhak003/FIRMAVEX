"""Synthetic replay-count contracts; these tests never dispatch firmware."""
import pytest

from src.firmavex.reporting import report as reporting
from src.firmavex.reproducer import reproducer


class _Count(int):
    """Integer subclasses are outside the exact public integer contract."""


INVALID_COUNTS = [
    pytest.param(0, id="zero"),
    pytest.param(-1, id="negative"),
    pytest.param(True, id="true"),
    pytest.param(False, id="false"),
    pytest.param(1.0, id="float"),
    pytest.param("3", id="string"),
    pytest.param(None, id="none"),
    pytest.param(_Count(3), id="int-subclass"),
]


@pytest.mark.parametrize("attempts", INVALID_COUNTS)
def test_invalid_replay_count_is_rejected_before_observation(monkeypatch, attempts):
    monkeypatch.setattr(reproducer, "observe_symbol",
                        lambda *a, **kw: pytest.fail("Invalid count dispatched an observation"))

    with pytest.raises(ValueError, match="positive integer"):
        reproducer.reproduce_failure("synthetic.elf", "input", 4, "failure", "complete",
                                     attempts=attempts)


@pytest.mark.parametrize("attempts", INVALID_COUNTS)
def test_report_rejects_invalid_count_before_candidates_or_dispatch(monkeypatch, attempts):
    class Candidates:
        def __iter__(self):
            pytest.fail("Invalid report count consumed candidates")

    for name in ("search_failure", "reproduce_failure", "minimize_integer_failure"):
        monkeypatch.setattr(reporting, name,
                            lambda *a, **kw: pytest.fail("Invalid report count dispatched work"))

    with pytest.raises(ValueError, match="positive integer"):
        reporting.generate_failure_report("synthetic.elf", "input", "failure", "complete",
                                          Candidates(), reproduction_attempts=attempts)


@pytest.mark.parametrize("options,count", [
    pytest.param({}, 3, id="default-three"),
    pytest.param({"attempts": 1}, 1, id="one"),
    pytest.param({"attempts": 3}, 3, id="explicit-three"),
])
def test_positive_replay_counts_preserve_observations_and_records(monkeypatch, options, count):
    observed = []

    def observe(*args, **kwargs):
        observed.append((args, kwargs))
        return {"success": True, "value": 7}

    monkeypatch.setattr(reproducer, "observe_symbol", observe)
    result = reproducer.reproduce_failure("synthetic.elf", "input", 4, "failure", "complete",
                                          failure_value=7, **options)

    assert observed == [(("synthetic.elf",), {"symbol": "failure", "breakpoint": "complete",
                                           "set_symbol": "input", "set_value": 4})] * count
    assert result == {
        "success": True, "input": 4, "attempts": count, "reproducible": True,
        "executions": [{"attempt": number, "success": True, "failure_value": 7,
                        "failure_detected": True} for number in range(1, count + 1)],
    }


@pytest.mark.parametrize("count", [1, 3], ids=["one", "three"])
def test_valid_report_count_preserves_replay_and_minimization(monkeypatch, count):
    monkeypatch.setattr(reporting, "search_failure", lambda **kw: {
        "success": True, "failure_found": True, "triggering_input": 4, "execution_count": 5,
    })
    observed = []

    def observe(*args, **kwargs):
        observed.append(kwargs["set_value"])
        return {"success": True, "value": 7}

    monkeypatch.setattr(reproducer, "observe_symbol", observe)
    minimized = []

    def minimize(**kwargs):
        minimized.append(kwargs)
        return {"success": True, "minimal_input": 4, "execution_count": 5}

    monkeypatch.setattr(reporting, "minimize_integer_failure", minimize)
    result = reporting.generate_failure_report("synthetic.elf", "input", "failure", "complete",
                                              range(5), failure_value=7,
                                              reproduction_attempts=count)

    assert observed == [4] * count
    assert minimized == [{"firmware_file": "synthetic.elf", "input_symbol": "input",
                          "triggering_input": 4, "failure_symbol": "failure",
                          "breakpoint": "complete", "minimum_input": 0, "failure_value": 7}]
    assert result == {
        "firmware_file": "synthetic.elf", "input_symbol": "input", "failure_symbol": "failure",
        "failure_value": 7, "failure_found": True, "search_execution_count": 5,
        "triggering_input": 4, "reproducible": True, "reproduction_attempts": count,
        "minimal_triggering_input": 4, "minimization_execution_count": 5, "success": True,
    }

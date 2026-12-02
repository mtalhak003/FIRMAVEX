"""Synthetic timing-observer contracts; no targets or completed real archives."""
import threading

import pytest

from firmavex.product import offline_demo as demo


def call(*, observer, case=None, phase='prepare', command='prepare_example', payload=None):
    return demo._measured_invoke(command, payload or {}, cancel=threading.Event(),
                                 deadline=1234.0, timing_callback=observer,
                                 case=case, phase=phase)


def test_disabled_observer_keeps_original_call_and_never_reads_clock(monkeypatch):
    result = {'unit_test_only': True}
    calls = []

    def invoke(command, payload, **kwargs):
        calls.append((command, payload, kwargs))
        return result

    monkeypatch.setattr(demo, '_invoke', invoke)
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: pytest.fail('Disabled observer read clock'))
    returned = call(observer=None, payload={'private_path': '/not-published/input'})
    assert returned is result and len(calls) == 1
    command, payload, kwargs = calls[0]
    assert command == 'prepare_example' and payload == {'private_path': '/not-published/input'}
    assert set(kwargs) == {'cancel', 'deadline'}
    assert isinstance(kwargs['cancel'], threading.Event) and kwargs['deadline'] == 1234.0


@pytest.mark.parametrize('command,case,phase', [
    ('prepare_example', None, 'prepare'),
    ('backend_prepare', None, 'prepare'),
    ('observe', 'arm-positive', 'execute'),
    ('backend_execute', 'rv32-negative', 'execute'),
    ('inspect', 'arm-negative', 'inspect'),
    ('backend_export', 'hdl-invalid', 'export'),
])
def test_success_records_only_interval_and_declared_context(monkeypatch, command, case, phase):
    result = {'unit_test_only': True, 'status': 'synthetic_test'}
    times = iter([100, 140])
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: next(times))
    monkeypatch.setattr(demo, '_invoke', lambda *a, **kw: result)
    events = []
    assert call(observer=events.append, case=case, phase=phase, command=command,
                payload={'source': '/private/home/token=do-not-echo'}) is result
    assert events == [{'command': command, 'case': case, 'phase': phase,
                       'elapsed_ns': 40, 'outcome': 'returned'}]
    assert 'private' not in str(events) and 'token=' not in str(events)


def test_observer_runs_after_interval_and_is_not_part_of_measured_wall_time(monkeypatch):
    clock = {'now': 0}
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: clock['now'])

    def invoke(*a, **kw):
        clock['now'] = 15
        return {'unit_test_only': True}

    seen = []

    def observed(event):
        seen.append(event)
        clock['now'] += 99

    monkeypatch.setattr(demo, '_invoke', invoke)
    call(observer=observed)
    assert seen[0]['elapsed_ns'] == 15 and clock['now'] == 114


@pytest.mark.parametrize('exception_type', [ValueError, KeyboardInterrupt, SystemExit, GeneratorExit],
                         ids=['ordinary', 'keyboard', 'exit', 'generator'])
def test_underlying_failure_is_recorded_and_original_exception_propagates(monkeypatch, exception_type):
    original = exception_type('private underlying detail')
    times = iter([80, 95])
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: next(times))

    def fail(*a, **kw):
        raise original

    monkeypatch.setattr(demo, '_invoke', fail)
    seen = []
    with pytest.raises(exception_type) as caught:
        call(observer=seen.append, command='observe', case='arm-positive', phase='execute')
    assert caught.value is original
    assert seen == [{'command': 'observe', 'case': 'arm-positive', 'phase': 'execute',
                     'elapsed_ns': 15, 'outcome': 'raised'}]
    assert 'private underlying' not in str(seen)


@pytest.mark.parametrize('original,observer,expected', [
    (ValueError('original'), RuntimeError('observer secret'), ValueError),
    (ValueError('original'), KeyboardInterrupt('observer secret'), KeyboardInterrupt),
    (ValueError('original'), SystemExit(17), SystemExit),
    (KeyboardInterrupt('original'), RuntimeError('observer secret'), KeyboardInterrupt),
    (SystemExit(19), KeyboardInterrupt('observer secret'), SystemExit),
    (GeneratorExit('original'), SystemExit(23), GeneratorExit),
], ids=['ordinary-persistence', 'new-keyboard', 'new-exit', 'original-keyboard',
         'original-exit', 'original-generator'])
def test_observer_failure_preserves_control_flow_priority(monkeypatch, original, observer, expected):
    times = iter([1, 3])
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: next(times))

    def fail(*a, **kw):
        raise original

    def failed_observer(event):
        raise observer

    monkeypatch.setattr(demo, '_invoke', fail)
    with pytest.raises(expected) as caught:
        call(observer=failed_observer)
    assert caught.value is (original if expected is type(original) else observer)
    if caught.value is original:
        assert any(type(observer).__name__ in note for note in original.__notes__)
        assert 'observer secret' not in '\n'.join(original.__notes__)
    else:
        assert caught.value.__cause__ is original


@pytest.mark.parametrize('exception_type', [RuntimeError, KeyboardInterrupt, SystemExit],
                         ids=['ordinary', 'keyboard', 'exit'])
def test_observer_failure_after_return_is_not_reported_as_success(monkeypatch, exception_type):
    error = exception_type('synthetic observer stopped')
    times = iter([1, 3])
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: next(times))
    monkeypatch.setattr(demo, '_invoke', lambda *a, **kw: {'unit_test_only': True})

    def failed_observer(event):
        assert event['outcome'] == 'returned'
        raise error

    with pytest.raises(exception_type) as caught:
        call(observer=failed_observer)
    assert caught.value is error


@pytest.mark.parametrize('observer', [0, False, 'not a callback', {}],
                         ids=['zero', 'bool', 'string', 'mapping'])
def test_invalid_observer_is_rejected_before_clock_probe_or_output(monkeypatch, tmp_path, observer):
    monkeypatch.setattr(demo, '_invoke', lambda *a, **kw: pytest.fail('Invalid observer dispatched'))
    monkeypatch.setattr(demo, 'preflight', lambda **kw: pytest.fail('Invalid observer probed tools'))
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: pytest.fail('Invalid observer read clock'))
    with pytest.raises(ValueError, match='Timing callback must be callable'):
        call(observer=observer)
    output = tmp_path / 'not-created'
    with pytest.raises(ValueError, match='Timing callback must be callable'):
        demo.run(output, timing_callback=observer)
    assert not output.exists()


@pytest.mark.parametrize('first,expected_calls', [(True, 0), (False, 1)],
                         ids=['before-command', 'after-command'])
def test_failed_clock_never_fabricates_success_or_a_zero_interval(monkeypatch, first, expected_calls):
    error = RuntimeError('synthetic clock unavailable')
    clocks = []
    calls = []

    def clock():
        clocks.append(True)
        if first or len(clocks) == 2:
            raise error
        return 1

    def invoke(*a, **kw):
        calls.append(True)
        return {'unit_test_only': True}

    monkeypatch.setattr(demo.time, 'monotonic_ns', clock)
    monkeypatch.setattr(demo, '_invoke', invoke)
    seen = []
    with pytest.raises(RuntimeError) as caught:
        call(observer=seen.append)
    assert caught.value is error and len(calls) == expected_calls
    assert seen == []


@pytest.mark.parametrize('original_type,note_type,expected_type', [
    (ValueError, RuntimeError, ValueError),
    (ValueError, KeyboardInterrupt, KeyboardInterrupt),
    (KeyboardInterrupt, RuntimeError, KeyboardInterrupt),
    (SystemExit, KeyboardInterrupt, SystemExit),
], ids=['ordinary-note', 'new-note-cancellation', 'original-cancellation', 'original-exit'])
def test_diagnostic_note_failure_obeys_the_same_control_flow_priority(
        monkeypatch, original_type, note_type, expected_type):
    note_error = note_type('synthetic note failure')

    class Original(original_type):
        def add_note(self, message):
            raise note_error

    original = Original('synthetic underlying failure')
    times = iter([1, 2])
    monkeypatch.setattr(demo.time, 'monotonic_ns', lambda: next(times))

    def fail(*a, **kw):
        raise original

    def failed_observer(event):
        raise RuntimeError('synthetic observation persistence failure')

    monkeypatch.setattr(demo, '_invoke', fail)
    with pytest.raises(expected_type) as caught:
        call(observer=failed_observer)
    assert caught.value is (original if expected_type is original_type else note_error)

"""Chosen-vector orchestration with synthetic receipts, never real firmware."""
from copy import deepcopy
from dataclasses import replace
import io
import json
import threading
from types import SimpleNamespace

import pytest

from firmavex.product import cli, services
from firmavex.product.errors import ProductError
from firmavex.product.protocol import decode_command, decode_event, encode_command
from firmavex.product.worker import Worker
from firmavex.product.store import RunStore
from src.firmavex.evaluation.evaluator import Observation

# Reuse the existing evaluator/storage fixture and synthetic runtime boundary.
from test_services import project, SyntheticExecutor, factory, snapshot, mutate_metadata


def observe(config, vector, directory, executor=None, **kwargs):
    return services.observe_project(config, vector, directory,
        _executor_factory=factory(executor or SyntheticExecutor()), **kwargs)


@pytest.mark.parametrize('values,triggered', [((2, 1), True), ([2, 0], False)],
                         ids=['trigger', 'non-trigger'])
def test_one_explicit_vector_is_observed_saved_inspected_and_exported(project, tmp_path, values, triggered):
    config, _ = project
    executor = SyntheticExecutor()
    root = tmp_path / 'observation'
    events = []
    result = observe(config, values, root, executor, event_callback=events.append)
    assert executor.calls == [tuple(values)]
    assert result['operation'] == 'observation' and result['observation_input'] == list(values)
    assert result['state'] == 'completed' and result['success'] is True
    assert result['outcome'] == ('configured_failure_observed' if triggered else 'configured_failure_not_observed')
    assert result['termination'] == 'observation_complete' and 'reproduction' not in result
    assert result['triggering_input'] == (list(values) if triggered else None)
    assert result['measurement_mode'] == 'synthetic_test'
    accounting = result['accounting']
    assert accounting['strategy_id'] == 'observation'
    assert accounting['execution_budget'] == accounting['attempted_executions'] == accounting['successful_executions'] == 1
    assert accounting['infrastructure_failures'] == 0 and accounting['aborted'] is False
    assert config.execution_budget == 16
    inspected = services.inspect_run(root)
    assert inspected['result'] == result and inspected['attempts_recorded'] == 1
    assert inspected['metadata']['operation'] == 'observation'
    assert inspected['metadata']['observation_input'] == list(values)
    assert inspected['metadata']['configuration']['execution_budget'] == 16
    assert inspected['accounting_verification']['status'] == 'receipt_accounting_consistent'
    assert [event['type'] for event in events] == ['trial_complete']
    report = (root / 'report.md').read_text()
    assert 'Requested observation input: ' + json.dumps(list(values)) in report
    assert 'other input vectors were not searched' in report
    assert 'not independently verified physical executions' in report
    exported = services.export_run(root, tmp_path / 'export')
    assert exported['success'] is True
    assert (tmp_path / 'export/report.md').read_bytes() == (root / 'report.md').read_bytes()


@pytest.mark.parametrize('values', [None, '', '2,1', 2, True, [], [2], [2, 1, 0],
    [True, 1], [2, False], [2.0, 1], [-1, 1], [4, 1], [2, 2**32]],
    ids=['none', 'empty-string', 'string', 'integer', 'bool', 'empty', 'short', 'long',
         'bool-first', 'bool-second', 'float', 'negative', 'above-domain', 'above-uint32'])
def test_invalid_observation_never_probes_tools_creates_output_or_dispatches(project, tmp_path, monkeypatch, values):
    config, _ = project
    root = tmp_path / 'not-created'
    monkeypatch.setattr(services, '_validated_project', lambda *a: pytest.fail('Invalid vector reached validation'))
    with pytest.raises(ProductError) as caught:
        services.observe_project(config, values, root)
    assert caught.value.category == 'invalid_input' and not root.exists()


def test_one_observation_does_not_construct_or_run_search_strategy(project, tmp_path, monkeypatch):
    config, _ = project
    config = replace(config, strategy='guided', seed=71)
    monkeypatch.setattr(services, 'create_strategy', lambda *a: pytest.fail('Observation created search strategy'))
    monkeypatch.setattr(services, 'run_strategy', lambda *a: pytest.fail('Observation ran search'))
    result = observe(config, (2, 0), tmp_path / 'single')
    assert result['accounting']['execution_budget'] == 1
    assert result['accounting']['random_seed'] is None


def test_observation_uses_existing_native_admission_before_output(project, tmp_path, monkeypatch):
    from firmavex.product import platform_support
    config, _ = project
    def rejected(tools): raise ProductError('unsupported_platform', 'Synthetic admission rejection')
    monkeypatch.setattr(platform_support, 'require_native_support', rejected)
    monkeypatch.setattr(services, 'FirmwareExecutor', lambda *a, **k: pytest.fail('Bypassed native admission'))
    with pytest.raises(ProductError) as caught:
        services.observe_project(config, (2, 1), tmp_path / 'not-created')
    assert caught.value.category == 'unsupported_platform'
    assert not (tmp_path / 'not-created').exists()


def test_requested_list_is_captured_before_executor_can_mutate_it(project, tmp_path):
    config, _ = project
    values = [2, 0]
    def action(actual, index):
        values[:] = [2, 1]
        return Observation(True, actual == (2, 1))
    result = observe(config, values, tmp_path / 'captured', SyntheticExecutor(action))
    assert values == [2, 1]
    assert result['observation_input'] == [2, 0]
    assert result['outcome'] == 'configured_failure_not_observed'


def test_failed_observation_is_charged_once_and_never_claims_a_trigger(project, tmp_path):
    config, _ = project
    executor = SyntheticExecutor(lambda *a: Observation(False, True, stderr='synthetic transport failure'))
    result = observe(config, (2, 1), tmp_path / 'failure', executor)
    assert executor.calls == [(2, 1)]
    assert result['state'] == 'failed' and result['success'] is False
    assert result['outcome'] == 'infrastructure_failure' and result['triggering_input'] is None
    assert result['observation_input'] == [2, 1] and result['execution_evidence'] == 'incomplete'
    assert result['accounting']['attempted_executions'] == 1
    assert result['accounting']['successful_executions'] == 0
    assert result['accounting']['infrastructure_failures'] == 1
    assert 'synthetic transport failure' in result['error']['stderr']
    assert services.inspect_run(tmp_path / 'failure')['result'] == result


@pytest.mark.parametrize('stage', ['before-admission', 'after-admission'])
def test_cancelled_observation_preserves_requested_input_and_charged_accounting(project, tmp_path, stage):
    config, _ = project
    cancelled = threading.Event()
    executor = SyntheticExecutor()
    if stage == 'before-admission':
        cancelled.set()
    else:
        def interrupt(*args): raise KeyboardInterrupt('synthetic interruption')
        executor.action = interrupt
    root = tmp_path / 'cancelled'
    with pytest.raises(KeyboardInterrupt):
        observe(config, (2, 0), root, executor, cancel_event=cancelled)
    saved = services.inspect_run(root)
    result = saved['result']
    assert result['state'] == 'cancelled' and result['observation_input'] == [2, 0]
    assert result['accounting']['attempted_executions'] == (stage == 'after-admission')
    assert result['accounting']['successful_executions'] == 0
    assert result['accounting']['infrastructure_failures'] == (stage == 'after-admission')
    assert len(executor.calls) == (stage == 'after-admission')


def test_an_observed_trigger_can_be_reproduced_by_existing_replay(project, tmp_path):
    config, _ = project
    root = tmp_path / 'single'
    observe(config, (2, 1), root)
    executor = SyntheticExecutor()
    result = services.reproduce_run(root, tmp_path / 'replay', 2, _executor_factory=factory(executor))
    assert executor.calls == [(2, 1)] * 2
    assert result['outcome'] == 'reproduced_in_emulator' and result['accounting']['execution_budget'] == 2
    assert 'observation_input' not in result and result['reproduction']['input'] == [2, 1]
    assert services.inspect_run(tmp_path / 'replay')['result'] == result


def test_no_trigger_observation_cannot_be_misrepresented_as_reproduction(project, tmp_path):
    config, _ = project
    observe(config, (2, 0), tmp_path / 'single')
    with pytest.raises(ProductError) as caught:
        services.reproduce_run(tmp_path / 'single', tmp_path / 'not-created', _executor_factory=factory(SyntheticExecutor()))
    assert caught.value.category == 'no_saved_trigger' and not (tmp_path / 'not-created').exists()


@pytest.mark.parametrize('mutation', ['vector', 'boolean-alias', 'budget', 'strategy', 'outcome', 'termination', 'reproduction'])
def test_observation_receipt_inspection_rejects_contradictions(project, tmp_path, mutation):
    config, _ = project
    root = tmp_path / 'single'
    observe(config, (1, 1), root)
    saved, artifacts = services._read_run(root)
    saved = deepcopy(saved)
    if mutation == 'vector': saved['result']['observation_input'] = [2, 0]
    elif mutation == 'boolean-alias': saved['result']['observation_input'] = [True, 1]
    elif mutation == 'budget': saved['result']['accounting']['execution_budget'] = 16
    elif mutation == 'strategy': saved['result']['accounting']['strategy_id'] = 'enumerative'
    elif mutation == 'outcome': saved['result']['outcome'] = 'configured_failure_observed'
    elif mutation == 'termination': saved['result']['termination'] = 'reproduction_complete'
    else: saved['result']['reproduction'] = {}
    with pytest.raises(ProductError) as caught:
        services._verify_product_result(saved, artifacts)
    assert caught.value.category == 'evidence_incomplete'


def test_saved_observation_metadata_cannot_rebind_the_input(project, tmp_path):
    config, _ = project
    root = tmp_path / 'single'
    observe(config, (2, 0), root)
    mutate_metadata(root, lambda record: record.update(observation_input=[1, 1]))
    with pytest.raises(ProductError) as caught:
        services.inspect_run(root)
    assert caught.value.category == 'evidence_incomplete'


@pytest.mark.parametrize('state', ['failed', 'cancelled'])
def test_unsuccessful_observation_cannot_claim_a_completed_outcome(project, tmp_path, state):
    config, _ = project
    root = tmp_path / 'unsuccessful'
    if state == 'failed':
        observe(config, (2, 0), root, SyntheticExecutor(lambda *a: Observation(False)))
    else:
        cancel = threading.Event()
        cancel.set()
        with pytest.raises(KeyboardInterrupt):
            observe(config, (2, 0), root, cancel_event=cancel)
    saved, artifacts = services._read_run(root)
    saved = deepcopy(saved)
    saved['result']['outcome'] = 'configured_failure_not_observed'
    with pytest.raises(ProductError) as caught:
        services._verify_product_result(saved, artifacts)
    assert caught.value.category == 'evidence_incomplete'


def test_restart_of_failed_observation_keeps_its_single_vector(project, tmp_path, monkeypatch):
    config, _ = project
    root = tmp_path / 'failed'
    observe(config, (2, 0), root, SyntheticExecutor(lambda *a: Observation(False)))
    calls = []
    monkeypatch.setattr(services, '_execute_project', lambda *a, **kw: calls.append((a, kw)) or {'synthetic': True})
    result = services.restart_run(root, tmp_path / 'restart')
    assert result == {'synthetic': True}
    assert calls[0][1]['observation_values'] == [2, 0]
    assert calls[0][1]['parent']['operation'] == 'restart'
    assert 'single-input observation' in calls[0][1]['parent']['warning']


def unfinished_observation(project, root, mutation=None):
    config, tools = project
    metadata = {'run_id': 'synthetic-interrupted-observation', 'operation': 'observation',
                'observation_input': [2, 0], 'measurement_mode': 'synthetic_test',
                'configuration': config.to_dict(), 'tools': tools.to_dict(),
                'firmware': services.inspect_elf(config)}
    if mutation is not None:
        mutation(metadata)
    with RunStore(root, create=True) as store:
        store.initialize(metadata)
        store.add_artifact('firmware.elf', config.firmware)
        saved = config.to_dict()
        saved['firmware'] = 'firmware.elf'
        store.write_json('project.json', saved)
    return root


@pytest.mark.parametrize('recovered', [False, True], ids=['unfinished', 'recovered-unknown-accounting'])
@pytest.mark.parametrize('mutation', [
    lambda metadata: metadata.update(operation='search'),
    lambda metadata: metadata.pop('operation'),
    lambda metadata: metadata.pop('observation_input'),
    lambda metadata: metadata.update(observation_input=[True, 0]),
    lambda metadata: metadata.update(observation_input=[2]),
    lambda metadata: metadata.update(observation_input=[4, 0]),
    lambda metadata: metadata.pop('configuration'),
], ids=['search-alias', 'missing-operation', 'missing-vector', 'boolean', 'width', 'range', 'missing-config'])
def test_unfinished_observation_metadata_cannot_become_search(project, tmp_path, monkeypatch, recovered, mutation):
    root = unfinished_observation(project, tmp_path / 'unfinished', mutation)
    if recovered:
        RunStore.recover_interrupted(root)
    monkeypatch.setattr(services, '_execute_project', lambda *a, **kw: pytest.fail('Inconsistent archive executed'))
    state = snapshot(root)['state']
    for action in (lambda: services.inspect_run(root), lambda: services.recover_run(root),
                   lambda: services.restart_run(root, tmp_path / 'not-created')):
        with pytest.raises(ProductError) as caught:
            action()
        assert caught.value.category == 'evidence_incomplete'
        assert not (tmp_path / 'not-created').exists()
        assert snapshot(root)['state'] == state


def test_legitimate_interrupted_observation_keeps_unknown_accounting_and_single_restart(project, tmp_path, monkeypatch):
    root = unfinished_observation(project, tmp_path / 'unfinished')
    assert services.inspect_run(root)['state'] == 'running'
    recovered = services.recover_run(root)
    assert recovered['state'] == 'interrupted'
    assert recovered['result']['accounting_status'] == 'unknown'
    assert 'accounting' not in recovered['result'] and 'attempted_executions' not in recovered['result']
    calls = []
    monkeypatch.setattr(services, '_execute_project', lambda *a, **kw: calls.append((a, kw)) or {'synthetic': True})
    assert services.restart_run(root, tmp_path / 'new') == {'synthetic': True}
    assert calls[0][1]['observation_values'] == [2, 0]
    assert calls[0][1]['parent']['operation'] == 'restart'
    assert 'single-input observation' in calls[0][1]['parent']['warning']
    assert snapshot(root)['result'] == recovered['result']


def test_worker_dispatches_observation_with_cancel_progress_and_values():
    calls = []
    def service(config, values, output, *, cancel_event, event_callback):
        calls.append((config, values, output, cancel_event))
        event_callback({'type': 'trial_complete', 'measurement_mode': 'synthetic_test'})
        return {'success': True, 'outcome': 'configured_failure_not_observed', 'measurement_mode': 'synthetic_test'}
    stream = io.BytesIO()
    worker = Worker(stream, SimpleNamespace(observe_project=service))
    worker.handle(decode_command(encode_command('chosen', 'observe', {'config': 'config', 'values': [2, 0], 'output_dir': 'out'})))
    worker._thread.join(2)
    assert not worker._thread.is_alive()
    assert calls[0][:3] == ('config', [2, 0], 'out') and isinstance(calls[0][3], threading.Event)
    events = [decode_event(line) for line in stream.getvalue().splitlines()]
    assert [event['kind'] for event in events] == ['accepted', 'progress', 'result']
    assert events[-1]['payload']['measurement_mode'] == 'synthetic_test'


def test_worker_cancellation_retains_single_observation_partial_accounting(project, tmp_path):
    config, _ = project
    admitted = threading.Event()
    def chosen(config_path, values, directory, *, cancel_event, event_callback):
        def interrupted(actual, index):
            admitted.set()
            assert cancel_event.wait(2)
            raise KeyboardInterrupt('synthetic supervised cancellation')
        return observe(config, values, directory, SyntheticExecutor(interrupted),
                       cancel_event=cancel_event, event_callback=event_callback)
    stream = io.BytesIO()
    worker = Worker(stream, SimpleNamespace(observe_project=chosen, inspect_run=services.inspect_run))
    output = str(tmp_path / 'cancelled-worker')
    worker.handle(decode_command(encode_command('chosen', 'observe',
                  {'config': 'synthetic', 'values': [2, 0], 'output_dir': output})))
    assert admitted.wait(2)
    worker.handle(decode_command(encode_command('cancel', 'cancel', {'job_request_id': 'chosen'})))
    worker._thread.join(2)
    assert not worker._thread.is_alive()
    events = [decode_event(line) for line in stream.getvalue().splitlines()]
    terminal = [event for event in events if event['request_id'] == 'chosen'][-1]
    assert terminal['kind'] == 'error' and terminal['payload']['category'] == 'cancelled'
    partial = terminal['payload']['details']['partial_result']
    assert partial['result']['observation_input'] == [2, 0]
    assert partial['result']['accounting']['attempted_executions'] == 1
    assert partial['result']['accounting']['infrastructure_failures'] == 1
    assert partial['result']['accounting']['successful_executions'] == 0


@pytest.mark.parametrize('payload', [
    {'config': 'c', 'output_dir': 'o'}, {'config': 'c', 'values': [2, 0]},
    {'config': 'c', 'output_dir': 'o', 'values': [2, 0], 'extra': True},
    {'config': 'c', 'output_dir': 'o', 'values': []},
    {'config': 'c', 'output_dir': 'o', 'values': [True, 0]},
    {'config': 'c', 'output_dir': 'o', 'values': [-1, 0]},
    {'config': 'c', 'output_dir': 'o', 'values': '2,0'},
], ids=['missing-values', 'missing-output', 'unknown-field', 'empty', 'bool', 'negative', 'string'])
def test_worker_refuses_malformed_observation_before_dispatch(payload):
    stream = io.BytesIO(); worker = Worker(stream, SimpleNamespace())
    worker.handle(decode_command(encode_command('bad', 'observe', payload)))
    assert worker._thread is None
    assert decode_event(stream.getvalue().splitlines()[-1])['kind'] == 'error'


def test_cli_observation_uses_supervised_dispatch(monkeypatch, capsys):
    from firmavex.product.supervisor import Supervisor
    calls = []
    def execute(self, command, payload, **kwargs):
        calls.append((command, payload))
        return {'success': True, 'outcome': 'configured_failure_not_observed', 'measurement_mode': 'synthetic_test'}
    monkeypatch.setattr(Supervisor, 'execute', execute)
    assert cli.main(['observe', 'config.json', '--values', '2', '0', '--output-dir', 'new']) == 0
    assert calls == [('observe', {'config': 'config.json', 'values': [2, 0], 'output_dir': 'new'})]
    assert json.loads(capsys.readouterr().out)['measurement_mode'] == 'synthetic_test'


@pytest.mark.parametrize('value', ['-1', '4294967296'])
def test_cli_refuses_non_uint32_before_dispatch(monkeypatch, capsys, value):
    from firmavex.product.supervisor import Supervisor
    monkeypatch.setattr(Supervisor, 'execute', lambda *a, **kw: pytest.fail('Invalid vector dispatched'))
    assert cli.main(['observe', 'config.json', '--values', value, '0', '--output-dir', 'new']) == 1
    assert json.loads(capsys.readouterr().out)['error']['category'] == 'invalid_input'

"""One completed negative observation is neither unknown nor a search verdict."""
from firmavex.product.diagnosis import classification, diagnosis
from firmavex.product.run_review import outcome_category


def test_single_negative_observation_has_precise_classification():
    status = 'configured_failure_not_observed'
    assert classification(status) == 'no configured failure for the single observed input'
    record = {'kind': 'firmavex_product_result', 'outcome': status,
              'measurement_mode': 'synthetic_test', 'observation_input': [2, 0]}
    rendered = diagnosis(record)
    assert 'single observed input' in rendered
    assert 'within recorded search' not in rendered
    assert record['outcome'] == status
    assert outcome_category({'inspection': 'validated', 'fields': {'status': status}}) == 'no_failure'
    assert outcome_category({'inspection': 'unavailable', 'fields': {'status': status}}) == 'unknown'

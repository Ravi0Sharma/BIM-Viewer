from workspace.cli.evaluate_chat import evaluate


def test_offline_smoke_report_has_reviewed_expected_values_without_quality_claims():
    report = evaluate()
    assert report['passed'] == report['total'] == 6
    assert report['cases'][0]['actual'] == 12
    assert report['cases'][2]['actual'] is None
    assert report['usage'] is None and report['cost'] is None
    assert report['limitations']

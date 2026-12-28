from testbed.phase_d1_blind_validation import run_validation


def test_blind_validation_is_reproducible():
    first = run_validation(trials=5, seed=1234)
    second = run_validation(trials=5, seed=1234)
    assert first == second


def test_edge_prediction_compares_all_structural_baselines():
    result = run_validation(trials=3, seed=7)
    methods = {row["method"] for row in result["edge_failure_prediction"]}
    assert methods == {"sri", "effective_resistance", "degree", "betweenness"}
    assert len(result["edge_failure_prediction"]) == 16


def test_rca_reports_ground_truth_and_metric_only_comparator():
    result = run_validation(trials=5, seed=20261228)
    rca = result["metric_root_cause_attribution"]
    assert rca["trials"] == 5
    assert 0 <= rca["phase_d_top1_accuracy"] <= 1
    assert 0 <= rca["metric_only_top1_accuracy"] <= 1

from testbed.phase_d1_blind_validation import run_validation


def test_impact_grounded_validation_is_reproducible_and_has_raw_trials():
    a = run_validation(trials=3, seed=123, bootstrap_iterations=200)
    b = run_validation(trials=3, seed=123, bootstrap_iterations=200)
    assert a == b
    raw = a["edge_impact_validation"]["raw_trials"]
    assert len(raw) == 12
    assert a["edge_impact_validation"]["ranking_scores_frozen_before_counterfactual_impact_evaluation"]


def test_tie_aware_impact_metrics_and_paired_intervals_exist():
    result = run_validation(trials=3, seed=7, bootstrap_iterations=200)
    summary = result["edge_impact_validation"]["summaries"]
    assert summary
    row = next(x for x in summary if x["family"] == "all_families" and x["metric"] == "spearman_score_vs_impact")
    assert "ci95" in row["methods"]["sri"]
    assert "ci95" in row["paired_sri_minus_baseline"]["effective_resistance"]
    assert row["paired_sri_minus_baseline"]["degree"]["n_paired_trials"] == 12


def test_rca_has_paired_confidence_interval_and_trial_records():
    result = run_validation(trials=5, seed=20261228, bootstrap_iterations=200)
    rca = result["metric_root_cause_attribution"]
    assert rca["trials"] == 5
    assert len(rca["raw_trials"]) == 5
    assert len(rca["paired_top1_accuracy_difference"]["ci95"]) == 2


def test_expected_reciprocal_rank_is_bounded():
    result = run_validation(trials=3, seed=99, bootstrap_iterations=200)
    for trial in result["edge_impact_validation"]["raw_trials"]:
        for metrics in trial["methods"].values():
            assert 0.0 <= metrics["expected_reciprocal_rank"] <= 1.0

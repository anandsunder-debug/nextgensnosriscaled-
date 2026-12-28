from testbed.phase_d1_2_incremental_value import measure, run_experiment

def test_reproducible_and_stratified():
    a=run_experiment(2,123,100); b=run_experiment(2,123,100)
    assert a==b and len(a["raw_trials"])==14
    assert {r["split"] for r in a["raw_trials"]}=={"train","held_out"}

def test_paired_comparisons_and_held_out_summary():
    r=run_experiment(2,321,100)
    row=next(x for x in r["summaries"] if x["group"]=="held_out_families" and x["metric"]=="spearman_score_vs_impact")
    assert "sri_minus_betweenness" in row["paired_differences"]
    assert "betweenness_plus_sri_minus_betweenness" in row["paired_differences"]
    assert row["methods"]["sri"]["n"]==6

def test_metrics_are_bounded():
    import math
    r=run_experiment(2,77,100)
    for trial in r["raw_trials"]:
        for m in trial["metrics"].values():
            assert math.isfinite(m["spearman_score_vs_impact"])
            assert -1<=m["spearman_score_vs_impact"]<=1
            assert 0<=m["top1_impact_recall"]<=1 and 0<=m["top3_impact_recall"]<=1

def test_symmetric_ties_receive_fractional_topk_credit():
    scores={("a","b"):0.5,("b","c"):0.5,("c","d"):0.5,("d","e"):0.1}
    impacts={("a","b"):1.0,("b","c"):0.0,("c","d"):0.0,("d","e"):0.0}
    result=measure({"test":scores},impacts)["test"]
    assert abs(result["top1_impact_recall"]-(1/3))<1e-12
    assert abs(result["top3_impact_recall"]-1.0)<1e-12

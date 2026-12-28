from testbed.phase_d1_2_incremental_value import run_experiment

def test_reproducible_and_stratified():
 a=run_experiment(2,123,100); b=run_experiment(2,123,100)
 assert a==b and len(a["raw_trials"])==14
 assert {r["split"] for r in a["raw_trials"]}=={"train","held_out"}
 assert all(set(r["metrics"])==set(a["methods"]) for r in a["raw_trials"])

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

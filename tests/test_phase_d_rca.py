import pytest
from testbed.phase_d_rca import analyze

def payload():
    samples=[]
    for t in range(20):
        samples += [{"timestamp":t,"service":"db","metrics":{"latency_ms":10 if t<12 else 90}},
                    {"timestamp":t,"service":"api","metrics":{"latency_ms":20 if t<12 else 55}},
                    {"timestamp":t,"service":"cache","metrics":{"latency_ms":5}}]
    return {"samples":samples,"dependencies":[{"service":"api","dependency":"db"},{"service":"api","dependency":"cache"}],"symptom_service":"api","baseline_points":12}

def test_anomalous_dependency_ranks_first():
    result=analyze(payload())
    assert result["ranked_candidates"][0]["service"]=="db"
    assert result["ranked_candidates"][0]["dependency_distance_to_symptom"]==1

def test_stable_metrics_abstain():
    p=payload()
    for row in p["samples"]: row["metrics"]["latency_ms"]=10
    assert analyze(p)["decision"]=="insufficient_metric_evidence"

def test_missing_symptom_rejected():
    p=payload(); p.pop("symptom_service")
    with pytest.raises(ValueError): analyze(p)

def test_baseline_minimum_enforced():
    p=payload(); p["baseline_points"]=2
    with pytest.raises(ValueError): analyze(p)

def test_unrelated_anomaly_below_upstream_dependency():
    p=payload()
    for t in range(20): p["samples"].append({"timestamp":t,"service":"unrelated","metrics":{"latency_ms":10 if t<12 else 90}})
    ranks={r["service"]:r["rank"] for r in analyze(p)["ranked_candidates"]}
    assert ranks["db"] < ranks["unrelated"]

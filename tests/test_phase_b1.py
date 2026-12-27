import pytest
from engine.phase_b1_analysis import run_phase_b1

def test_phase_b1_is_reproducible_and_reports_all_families():
    first=run_phase_b1(trials=4,seed=99)
    second=run_phase_b1(trials=4,seed=99)
    assert first==second
    assert set(first["families"])=={"path","cycle","grid","erdos_renyi"}

def test_phase_b1_reports_paired_effect_and_confidence_interval():
    report=run_phase_b1(trials=4,seed=11)
    result=report["families"]["path"]["metrics"]["efficiency_loss"]
    assert result["targeted"]["n"]==4
    assert result["random_control"]["n"]==4
    assert result["paired_difference_targeted_minus_random"]["n"]==4
    ci=result["paired_difference_targeted_minus_random"]["mean_ci_95_percentile_bootstrap"]
    assert len(ci)==2 and ci[0] <= ci[1]

def test_phase_b1_rejects_single_trial():
    with pytest.raises(ValueError):
        run_phase_b1(trials=1)

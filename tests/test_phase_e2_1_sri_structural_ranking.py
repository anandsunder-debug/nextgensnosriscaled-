import networkx as nx
import numpy as np
import pytest

from testbed.phase_e2_1_sri_structural_ranking import (
    run_phase_e2_1, simulate_with_uniforms, structural_rankings,
    tie_aware_topk, tie_aware_mrr,
)


def test_sri_node_ranking_is_frozen_and_finite():
    scores = structural_rankings(nx.cycle_graph(6))
    assert set(scores) == {"sri_incident_mean", "degree", "betweenness"}
    assert all(set(v) == set(range(6)) for v in scores.values())
    assert all(np.isfinite(x) for values in scores.values() for x in values.values())


def test_common_uniforms_make_repeated_condition_reproducible():
    g = nx.path_graph(5)
    uniforms = np.random.default_rng(123).random((20, 5))
    a = simulate_with_uniforms(g, 2, .7, .75, .1, uniforms, steps=20)
    b = simulate_with_uniforms(g, 2, .7, .75, .1, uniforms, steps=20)
    assert a == b


def test_tie_aware_metrics_handle_all_tied_scores():
    scores = {0: .5, 1: .5, 2: .5, 3: .5}
    impacts = {0: .4, 1: .4, 2: .1, 3: .1}
    assert tie_aware_topk(scores, impacts, 1) == pytest.approx(.25)
    assert tie_aware_topk(scores, impacts, 3) == pytest.approx(.75)
    assert 0 < tie_aware_mrr(scores, impacts) <= 1


def test_invalid_uniform_shape_rejected():
    with pytest.raises(ValueError):
        simulate_with_uniforms(nx.path_graph(4), 1, .7, .75, .1,
                               np.zeros((4, 3)), steps=4)


def test_e2_1_smoke_factorial_and_heldout():
    result = run_phase_e2_1(
        trials_per_family=2, seed=987, bootstrap_iterations=100, steps=10
    )
    assert result["condition_count"] == 36
    assert result["graph_instances_per_condition"] == 14
    assert result["held_out_graph_instances_per_condition"] == 6
    assert len(result["conditions"]) == 36
    assert len(result["paired_contrasts_vs_reference"]) == 36
    for condition in result["conditions"]:
        for method in ("sri_incident_mean", "degree", "betweenness"):
            assert condition["ranking"][method]["top3_recall"]["all_families"]["n"] == 14
            assert condition["ranking"][method]["top3_recall"]["held_out_families"]["n"] == 6

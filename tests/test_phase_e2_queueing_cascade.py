import networkx as nx
import pytest

from testbed.phase_e2_queueing_cascade import (
    run_phase_e2, simulate_queue_cascade,
)


def test_queue_cascade_is_reproducible_and_bounded():
    g = nx.path_graph(5)
    a = simulate_queue_cascade(g, 2, 0.7, 0.75, 0.1, seed=44, steps=20)
    b = simulate_queue_cascade(g, 2, 0.7, 0.75, 0.1, seed=44, steps=20)
    assert a == b
    assert 1 / len(g) <= a["cascade_fraction"] <= 1.0
    assert a["total_shed_work"] >= 0
    assert a["total_retry_work"] >= 0


@pytest.mark.parametrize("kwargs", [
    {"utilization": -0.1},
    {"redistribution_fraction": 1.1},
    {"retry_fraction": -0.1},
])
def test_invalid_model_parameters_rejected(kwargs):
    args = dict(utilization=0.7, redistribution_fraction=0.75,
                retry_fraction=0.1)
    args.update(kwargs)
    with pytest.raises(ValueError):
        simulate_queue_cascade(nx.path_graph(4), 1, **args, seed=1)


def test_zero_retry_does_not_create_retry_work():
    result = simulate_queue_cascade(
        nx.path_graph(5), 2, 0.8, 1.0, 0.0, seed=9, steps=30
    )
    assert result["total_retry_work"] == 0.0


def test_phase_e2_smoke_has_full_factorial_and_heldout_results():
    result = run_phase_e2(
        trials_per_family=2, seed=987, bootstrap_iterations=100, steps=12
    )
    assert result["condition_count"] == 36
    assert result["graph_instances_per_condition"] == 14
    assert len(result["conditions"]) == 36
    assert len(result["paired_contrasts_vs_reference"]) == 36
    assert all(c["all_families"]["mean_cascade_fraction"]["n"] == 14
               for c in result["conditions"])
    assert all(c["held_out_families"]["mean_cascade_fraction"]["n"] == 6
               for c in result["conditions"])

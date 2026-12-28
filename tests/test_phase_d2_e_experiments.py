import networkx as nx
from testbed.phase_d2_e_experiments import run_programme, make_graph, _workload_profile, cascade_outcome, _global_efficiency_fixed_n

def test_programme_is_reproducible_and_covers_all_tracks():
    a=run_programme(2,4321,100); b=run_programme(2,4321,100)
    assert a==b and a["graph_instances"]==14
    assert a["phase_d2_compound_edge_failures"]["compound_size"]==2
    assert "phase_e_dynamic_cascades" in a and "phase_g_equal_budget_intervention" in a

def test_intervention_budget_is_equal_and_finite():
    r=run_programme(2,99,100)
    for trial in r["raw_trials"]:
        budget=trial["dynamic"]["equal_added_capacity_budget"]
        for result in trial["dynamic"]["interventions"].values():
            assert abs(result["capacity_budget"]-budget)<1e-9
            assert 0<=result["cascade_fraction"]<=1
            assert result["failed_nodes"]>=1

def test_cascade_is_deterministic_and_rounds_bounded():
    g=make_graph("path",7,16); capacity,demand=_workload_profile(g,8)
    a=cascade_outcome(g,0,capacity,demand); b=cascade_outcome(g,0,capacity,demand)
    assert a==b and 1<=a["failed_nodes"]<=g.number_of_nodes()
    assert 1<=a["cascade_rounds"]<=g.number_of_nodes()


def test_node_removal_efficiency_uses_fixed_original_denominator():
    graph=nx.path_graph(5)
    damaged=graph.copy(); damaged.remove_node(0)
    before=_global_efficiency_fixed_n(graph,5)
    after=_global_efficiency_fixed_n(damaged,5)
    assert after < before

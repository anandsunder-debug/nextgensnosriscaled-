import networkx as nx
import pytest
from engine.failure_injection import inject_edge_failure, inject_node_failure, restore_failed_edge, run_failure_experiments
from engine.graph_builder import build_graph

def test_edge_failure_does_not_mutate_input():
    graph=build_graph("path",n=5); original=set(graph.edges)
    result=inject_edge_failure(graph,(0,1))
    assert set(graph.edges)==original
    assert result["after"]["edges"]==result["before"]["edges"]-1

def test_bridge_failure_increases_components():
    result=inject_edge_failure(build_graph("path",n=5),(1,2))
    assert result["components_delta"]==1
    assert result["after"]["algebraic_connectivity"]==0.0

def test_node_failure_does_not_mutate_input():
    graph=build_graph("cycle",n=5); original=set(graph.nodes)
    inject_node_failure(graph,0)
    assert set(graph.nodes)==original

def test_counterfactual_restore_reverses_path_bridge_failure():
    graph=build_graph("path",n=5); damaged=graph.copy(); damaged.remove_edge(1,2)
    result=restore_failed_edge(damaged,(1,2))
    assert result["components_delta"]==-1
    assert result["after"]["components"]==1

def test_invalid_failure_is_rejected():
    with pytest.raises(ValueError): inject_edge_failure(nx.path_graph(3),(0,9))

def test_experiment_suite_is_reproducible():
    a=run_failure_experiments(seed=13); b=run_failure_experiments(seed=13)
    assert a==b
    assert set(a["families"])=={"path","cycle","grid","erdos_renyi"}

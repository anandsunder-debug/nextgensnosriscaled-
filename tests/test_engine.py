import networkx as nx
import pytest
from engine.effective_resistance import edge_effective_resistances
from engine.graph_builder import build_graph
from engine.metrics import graph_metrics
from engine.sri_engine import rank_edges

def test_path_graph_edge_resistance_is_one():
    assert all(v == pytest.approx(1.0,abs=1e-8) for v in edge_effective_resistances(build_graph("path",n=5)).values())
def test_triangle_edge_resistance_is_two_thirds():
    assert all(v == pytest.approx(2/3,abs=1e-8) for v in edge_effective_resistances(build_graph("cycle",n=3)).values())
def test_disconnected_graph_is_rejected():
    with pytest.raises(ValueError): edge_effective_resistances(nx.Graph([(1,2),(3,4)]))
def test_directed_graph_is_rejected():
    with pytest.raises(ValueError): edge_effective_resistances(nx.DiGraph([(1,2),(2,3)]))
def test_metrics_report_components():
    m=graph_metrics(nx.Graph([(1,2),(3,4)])); assert m["components"]==2 and m["algebraic_connectivity"]==0.0
def test_ranker_reports_both_scores():
    rows=rank_edges(build_graph("grid")); assert rows and all("er_baseline_score" in x and "experimental_sri_score" in x for x in rows)
def test_symmetric_star_edges_remain_tied():
    rows=rank_edges(nx.star_graph(4))
    assert [x["er_baseline_score"] for x in rows]==pytest.approx([0.5]*4)
    assert [x["experimental_sri_score"] for x in rows]==pytest.approx([0.5]*4)
def test_near_equal_values_do_not_create_winner(monkeypatch):
    from engine import sri_engine
    monkeypatch.setattr(sri_engine,"edge_effective_resistances",lambda g:{(0,1):1.0,(0,2):1.0+1e-13})
    rows=sri_engine.rank_edges(nx.Graph([(0,1),(0,2)]))
    assert [x["er_baseline_score"] for x in rows]==pytest.approx([0.5,0.5])

import networkx as nx
import pytest

from engine.effective_resistance import edge_effective_resistances
from engine.graph_builder import build_graph
from engine.metrics import graph_metrics
from engine.sri_engine import rank_edges


def test_path_graph_edge_resistance_is_one():
    values = edge_effective_resistances(build_graph("path", n=5))
    assert all(value == pytest.approx(1.0, abs=1e-8) for value in values.values())


def test_triangle_edge_resistance_is_two_thirds():
    values = edge_effective_resistances(build_graph("cycle", n=3))
    assert all(value == pytest.approx(2.0 / 3.0, abs=1e-8) for value in values.values())


def test_disconnected_graph_is_rejected_for_edge_resistance():
    graph = nx.Graph([(1, 2), (3, 4)])
    with pytest.raises(ValueError):
        edge_effective_resistances(graph)


def test_directed_graph_is_rejected():
    graph = nx.DiGraph([(1, 2), (2, 3)])
    with pytest.raises(ValueError):
        edge_effective_resistances(graph)


def test_metrics_report_disconnected_components():
    graph = nx.Graph([(1, 2), (3, 4)])
    assert graph_metrics(graph)["components"] == 2
    assert graph_metrics(graph)["algebraic_connectivity"] == 0.0


def test_ranker_returns_both_baseline_and_experimental_scores():
    rows = rank_edges(build_graph("grid"))
    assert rows
    assert all("er_baseline_score" in row and "experimental_sri_score" in row for row in rows)

from testbed.dynamic_topology import (
    build_promql, discover_graph, compare_edge_rankings,
)


def test_promql_uses_defined_counter_increase_window():
    assert build_promql("2m") == (
        "sum by (service, dependency) "
        "(increase(demo_dependency_calls_total[2m]))"
    )


def test_promql_rejects_invalid_window():
    import pytest
    with pytest.raises(ValueError):
        build_promql("")


def test_discovers_directed_dependencies_and_weighted_projection():
    series = [
        {"metric": {"service": "gateway", "dependency": "catalog"}, "value": [1, "12"]},
        {"metric": {"service": "gateway", "dependency": "inventory"}, "value": [1, "8"]},
        {"metric": {"service": "catalog", "dependency": "gateway"}, "value": [1, "2"]},
    ]
    directed, projected = discover_graph(series)
    assert directed.has_edge("gateway", "catalog")
    assert directed["gateway"]["catalog"]["calls"] == 12
    assert projected["gateway"]["catalog"]["weight"] == 14
    assert projected.number_of_edges() == 2
    assert projected.number_of_nodes() == 3


def test_rankings_compare_baselines_on_connected_observed_graph():
    series = [
        {"metric": {"service": "gateway", "dependency": "catalog"}, "value": [1, "12"]},
        {"metric": {"service": "gateway", "dependency": "inventory"}, "value": [1, "8"]},
    ]
    _, projected = discover_graph(series)
    result = compare_edge_rankings(projected)
    assert result["status"] == "ranked"
    assert len(result["rankings"]) == 2
    assert all("experimental_sri_score" in row for row in result["rankings"])
    assert all("betweenness_baseline_score" in row for row in result["rankings"])


def test_disconnected_observed_projection_is_not_silently_ranked():
    series = [
        {"metric": {"service": "a", "dependency": "b"}, "value": [1, "1"]},
        {"metric": {"service": "x", "dependency": "y"}, "value": [1, "1"]},
    ]
    _, projected = discover_graph(series)
    assert compare_edge_rankings(projected)["status"] == "projection_not_connected"


def test_ignores_zero_count_and_self_dependency_counters():
    series = [
        {"metric": {"service": "gateway", "dependency": "catalog"}, "value": [1, "5"]},
        {"metric": {"service": "inventory", "dependency": "catalog"}, "value": [1, "0"]},
        {"metric": {"service": "inventory", "dependency": "inventory"}, "value": [1, "0"]},
    ]
    directed, projected = discover_graph(series)
    assert list(directed.edges()) == [("gateway", "catalog")]
    assert list(projected.edges()) == [("gateway", "catalog")]


def test_ignores_non_finite_counter_increases():
    series = [
        {"metric": {"service": "a", "dependency": "b"}, "value": [1, "NaN"]},
        {"metric": {"service": "b", "dependency": "c"}, "value": [1, "Infinity"]},
    ]
    directed, projected = discover_graph(series)
    assert directed.number_of_edges() == 0
    assert projected.number_of_edges() == 0

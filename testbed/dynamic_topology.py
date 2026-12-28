"""Discover directed dependencies from Prometheus counter increases.

Raw directed observations are retained. A weighted undirected projection is
used only by the current effective-resistance/SRI implementation.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import networkx as nx
import numpy as np

from engine.sri_engine import rank_edges

PROMETHEUS = "http://127.0.0.1:9090"
METRIC = "demo_dependency_calls_total"
WINDOW = "1m"


def build_promql(window: str = WINDOW) -> str:
    if not window or any(ch.isspace() for ch in window):
        raise ValueError("window must be a Prometheus duration such as 1m or 5m")
    return f"sum by (service, dependency) (increase({METRIC}[{window}]))"


def query_dependency_series(prometheus_url: str = PROMETHEUS, window: str = WINDOW) -> list[dict]:
    query = build_promql(window)
    url = prometheus_url.rstrip("/") + "/api/v1/query?" + urlencode({"query": query})
    with urlopen(url, timeout=5) as response:
        payload = json.loads(response.read().decode())
    if payload.get("status") != "success":
        raise RuntimeError(f"Prometheus query failed: {payload}")
    return payload.get("data", {}).get("result", [])


def discover_graph(series: list[dict]) -> tuple[nx.DiGraph, nx.Graph]:
    directed = nx.DiGraph()
    for sample in series:
        labels = sample.get("metric", {})
        source, target = labels.get("service"), labels.get("dependency")
        if not source or not target:
            continue
        try:
            calls = float(sample["value"][1])
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        if not np.isfinite(calls) or calls <= 0 or source == target:
            continue
        directed.add_edge(source, target, calls=calls)
    projected = nx.Graph()
    projected.add_nodes_from(directed.nodes)
    for u, v, data in directed.edges(data=True):
        count = float(data["calls"])
        if projected.has_edge(u, v):
            projected[u][v]["weight"] += count
        else:
            projected.add_edge(u, v, weight=count, observed_calls=count)
    return directed, projected


def _normalized(values: dict) -> dict:
    if not values:
        return {}
    array = np.asarray(list(values.values()), dtype=float)
    low, high = float(array.min()), float(array.max())
    if high - low <= max(1e-12, 1e-9 * max(abs(low), abs(high), 1.0)):
        return {key: 0.5 for key in values}
    return {key: float((value-low)/(high-low)) for key, value in values.items()}


def compare_edge_rankings(graph: nx.Graph) -> dict:
    if graph.number_of_edges() == 0:
        return {"status": "insufficient_observed_edges", "rankings": []}
    if graph.number_of_nodes() < 2 or not nx.is_connected(graph):
        return {"status": "projection_not_connected", "rankings": []}

    sri_rows = rank_edges(graph)
    edge_betweenness = nx.edge_betweenness_centrality(graph, normalized=True, weight=None)
    degree_sum = {tuple(sorted((u, v))): graph.degree(u) + graph.degree(v)
                  for u, v in graph.edges()}
    betweenness = {tuple(sorted(edge)): value for edge, value in edge_betweenness.items()}
    sri = {tuple(sorted((row["u"], row["v"]))): float(row["experimental_sri_score"])
           for row in sri_rows}
    er = {tuple(sorted((row["u"], row["v"]))): float(row["er_baseline_score"])
          for row in sri_rows}
    normalized_degree = _normalized(degree_sum)
    normalized_betweenness = _normalized(betweenness)
    rows = []
    for edge in sorted(sri, key=lambda pair: (str(pair[0]), str(pair[1]))):
        rows.append({
            "source": edge[0], "target": edge[1],
            "observed_calls_in_window": float(graph[edge[0]][edge[1]].get("weight", 0.0)),
            "degree_baseline_score": normalized_degree[edge],
            "betweenness_baseline_score": normalized_betweenness[edge],
            "effective_resistance_baseline_score": er[edge],
            "experimental_sri_score": sri[edge],
        })
    return {"status": "ranked",
            "ranking_semantics": "higher score means higher structural priority",
            "rankings": rows}


def collect(prometheus_url: str = PROMETHEUS, window: str = WINDOW) -> dict:
    query = build_promql(window)
    series = query_dependency_series(prometheus_url, window)
    directed, projected = discover_graph(series)
    comparison = compare_edge_rankings(projected)
    return {
        "timestamp_unix": time.time(),
        "experiment": "phase-c2-dynamic-structural-validation",
        "telemetry_source": f"Prometheus HTTP API instant query over counter increase: {query}",
        "observation_window": window,
        "raw_series_returned": len(series),
        "topology": {
            "origin": "observed dependency-call counter increases",
            "observation_semantics": f"counter increase over trailing {window}; not a per-second rate",
            "directed_nodes": sorted(directed.nodes()),
            "directed_edges": [
                {"source": u, "target": v, "observed_calls_in_window": float(d["calls"])}
                for u, v, d in sorted(directed.edges(data=True))
            ],
            "undirected_projection": "sum of opposite-direction observed counter increases; used only for current undirected structural metrics",
            "projection_nodes": projected.number_of_nodes(),
            "projection_edges": projected.number_of_edges(),
            "projection_connected": bool(projected.number_of_nodes() > 0 and nx.is_connected(projected)),
        },
        "comparison": comparison,
        "evidence_boundary": (
            "Observed local demo-service dependencies and descriptive edge rankings only. "
            "No blind failure prediction, predictive accuracy, causal superiority, or production validity is established."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prometheus-url", default=PROMETHEUS)
    parser.add_argument("--window", default=WINDOW)
    parser.add_argument("--output", default="artifacts/phase_c2_dynamic_topology.json")
    parser.add_argument("--require-edges", action="store_true",
                        help="exit non-zero unless at least one usable dependency edge is observed")
    args = parser.parse_args()
    result = collect(args.prometheus_url, args.window)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    if args.require_edges and result["comparison"]["status"] != "ranked":
        raise SystemExit("C.2 data-sufficiency gate failed: " + result["comparison"]["status"])

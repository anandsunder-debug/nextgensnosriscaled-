"""Deterministic synthetic dependency-graph generators."""
from __future__ import annotations

import networkx as nx


def build_graph(family: str = "grid", seed: int = 7, n: int = 16) -> nx.Graph:
    """Return a connected, undirected, positively weighted test graph."""
    if family == "path":
        graph = nx.path_graph(n)
    elif family == "cycle":
        graph = nx.cycle_graph(max(3, n))
    elif family == "grid":
        side = max(2, int(n ** 0.5))
        graph = nx.convert_node_labels_to_integers(nx.grid_2d_graph(side, side))
    elif family == "erdos_renyi":
        graph = nx.erdos_renyi_graph(n, min(0.35, max(0.15, 3 / max(n, 1))), seed=seed)
        if not nx.is_connected(graph):
            components = [list(c) for c in nx.connected_components(graph)]
            for left, right in zip(components, components[1:]):
                graph.add_edge(left[0], right[0])
    else:
        raise ValueError(f"Unsupported graph family: {family}")

    for u, v in graph.edges:
        graph[u][v]["weight"] = 1.0
    return graph

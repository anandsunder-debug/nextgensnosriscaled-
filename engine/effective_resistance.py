"""Effective resistance for connected undirected weighted graphs."""
from __future__ import annotations

import networkx as nx
import numpy as np


def edge_effective_resistances(graph: nx.Graph) -> dict[tuple[int, int], float]:
    """Compute R_uv=(e_u-e_v)^T L^+ (e_u-e_v) for each edge.

    This dense pseudoinverse implementation is intended for small synthetic
    graphs and tests, not large production graphs. Disconnected graphs are
    rejected rather than silently assigning cross-component values.
    """
    if graph.is_directed():
        raise ValueError("Effective resistance implementation requires an undirected graph")
    if graph.number_of_nodes() < 2 or not nx.is_connected(graph):
        raise ValueError("Effective resistance requires a connected graph with >=2 nodes")
    nodes = list(graph.nodes())
    lap = nx.laplacian_matrix(graph, nodelist=nodes, weight="weight").toarray().astype(float)
    lap_pinv = np.linalg.pinv(lap, hermitian=True)
    index = {node: i for i, node in enumerate(nodes)}
    result: dict[tuple[int, int], float] = {}
    for u, v in graph.edges():
        delta = np.zeros(len(nodes), dtype=float)
        delta[index[u]] = 1.0
        delta[index[v]] = -1.0
        resistance = float(delta @ lap_pinv @ delta)
        result[(u, v)] = max(0.0, resistance)
    return result

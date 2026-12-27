"""Graph metrics with explicit handling of disconnected graphs."""
from __future__ import annotations

import networkx as nx
import numpy as np


def graph_metrics(graph: nx.Graph) -> dict[str, float | int]:
    if graph.number_of_nodes() == 0:
        return {"nodes": 0, "edges": 0, "components": 0, "global_efficiency": 0.0, "algebraic_connectivity": 0.0}
    components = nx.number_connected_components(graph)
    efficiency = nx.global_efficiency(graph)
    if components > 1 or graph.number_of_nodes() < 2:
        lambda2 = 0.0
    else:
        lap = nx.laplacian_matrix(graph, weight="weight").toarray().astype(float)
        eigenvalues = np.linalg.eigvalsh(lap)
        lambda2 = float(max(0.0, eigenvalues[1]))
    return {
        "nodes": graph.number_of_nodes(),
        "edges": graph.number_of_edges(),
        "components": components,
        "global_efficiency": float(efficiency),
        "algebraic_connectivity": lambda2,
    }

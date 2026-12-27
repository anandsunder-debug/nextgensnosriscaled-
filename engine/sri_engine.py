"""Transparent experimental SRI feature and ranking layer.

This is a research prototype, not a validated resilience standard or a
production remediation policy. The baseline and experimental score are
reported separately so one cannot silently replace the other.
"""
from __future__ import annotations

import networkx as nx
import numpy as np

from .effective_resistance import edge_effective_resistances


def rank_edges(graph: nx.Graph) -> list[dict[str, float | int | str]]:
    resistance = edge_effective_resistances(graph)
    degrees = dict(graph.degree())
    rows = []
    for (u, v), value in resistance.items():
        # Explicitly experimental heuristic: combine normalized resistance
        # with endpoint degree. It is not a trained model or calibrated score.
        rows.append({"u": int(u), "v": int(v), "effective_resistance": value,
                     "endpoint_degree_sum": int(degrees[u] + degrees[v])})
    r_values = np.array([row["effective_resistance"] for row in rows], dtype=float)
    d_values = np.array([row["endpoint_degree_sum"] for row in rows], dtype=float)
    r_norm = (r_values - r_values.min()) / (np.ptp(r_values) or 1.0)
    d_norm = (d_values - d_values.min()) / (np.ptp(d_values) or 1.0)
    for row, r_score, d_score in zip(rows, r_norm, d_norm):
        row["er_baseline_score"] = float(r_score)
        row["experimental_sri_score"] = float(0.5 * r_score + 0.5 * d_score)
    return sorted(rows, key=lambda row: (-float(row["er_baseline_score"]), int(row["u"]), int(row["v"])))

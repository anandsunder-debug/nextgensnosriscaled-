from __future__ import annotations
import networkx as nx
import numpy as np
from .effective_resistance import edge_effective_resistances

TIE_RTOL, TIE_ATOL = 1e-9, 1e-12

def _normalize_with_ties(values):
    values = np.asarray(values, dtype=float)
    if not values.size:
        return values
    low, high = float(values.min()), float(values.max())
    tol = max(TIE_ATOL, TIE_RTOL * max(abs(low), abs(high), 1.0))
    if high - low <= tol:
        return np.full(values.shape, 0.5, dtype=float)
    out = (values - low) / (high - low)
    out[np.abs(values - low) <= tol] = 0.0
    out[np.abs(values - high) <= tol] = 1.0
    return out

def rank_edges(graph: nx.Graph) -> list[dict[str, object]]:
    resistance = edge_effective_resistances(graph)
    degrees = dict(graph.degree())
    rows = [{"u": u, "v": v, "effective_resistance": value,
             "endpoint_degree_sum": int(degrees[u] + degrees[v])}
            for (u, v), value in resistance.items()]
    r = _normalize_with_ties(np.array([x["effective_resistance"] for x in rows]))
    d = _normalize_with_ties(np.array([x["endpoint_degree_sum"] for x in rows]))
    for row, rs, ds in zip(rows, r, d):
        row["er_baseline_score"] = float(rs)
        row["experimental_sri_score"] = float(0.5 * rs + 0.5 * ds)
    return sorted(rows, key=lambda x: (-float(x["er_baseline_score"]), str(x["u"]), str(x["v"])))

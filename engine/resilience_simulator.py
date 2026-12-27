"""Small deterministic benchmark for transparent ranking diagnostics."""
from __future__ import annotations

import json
from pathlib import Path

from .graph_builder import build_graph
from .metrics import graph_metrics
from .sri_engine import rank_edges


def run_benchmark(seed: int = 7) -> dict:
    output = {"seed": seed, "evidence_class": "synthetic_simulation", "families": {}}
    for family in ("path", "cycle", "grid", "erdos_renyi"):
        graph = build_graph(family, seed=seed)
        metrics = graph_metrics(graph)
        ranked = rank_edges(graph)
        output["families"][family] = {
            "metrics": metrics,
            "edge_candidates": ranked,
            "top_effective_resistance_edge": ranked[0] if ranked else None,
            "top_experimental_sri_edge": max(ranked, key=lambda x: x["experimental_sri_score"]) if ranked else None,
        }
    return output


def write_report(path: str = "artifacts/sri_benchmark.json", seed: int = 7) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(run_benchmark(seed), indent=2), encoding="utf-8")
    return target


if __name__ == "__main__":
    print(json.dumps(run_benchmark(), indent=2))

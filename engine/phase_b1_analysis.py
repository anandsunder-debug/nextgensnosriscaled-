"""Phase B.1: repeated paired trials and transparent uncertainty summaries."""
from __future__ import annotations

import json
from pathlib import Path
import random
from statistics import mean, median, stdev

import networkx as nx
import numpy as np

from .failure_injection import inject_edge_failure, restore_failed_edge
from .graph_builder import build_graph
from .metrics import graph_metrics
from .sri_engine import rank_edges

FAMILIES = ("path", "cycle", "grid", "erdos_renyi")
METRICS = ("efficiency_loss", "algebraic_connectivity_loss", "components_increase")


def _damage(before: dict, after: dict) -> dict[str, float]:
    return {
        "efficiency_loss": float(before["global_efficiency"] - after["global_efficiency"]),
        "algebraic_connectivity_loss": float(before["algebraic_connectivity"] - after["algebraic_connectivity"]),
        "components_increase": float(after["components"] - before["components"]),
    }


def _bootstrap_mean_ci(values: list[float], seed: int, samples: int = 2000) -> list[float]:
    """Percentile bootstrap CI for the mean; deterministic for a fixed seed."""
    arr = np.asarray(values, dtype=float)
    if arr.size == 0:
        return [0.0, 0.0]
    if arr.size == 1:
        value = float(arr[0])
        return [value, value]
    rng = np.random.default_rng(seed)
    means = np.empty(samples, dtype=float)
    for i in range(samples):
        means[i] = rng.choice(arr, size=arr.size, replace=True).mean()
    low, high = np.percentile(means, [2.5, 97.5])
    return [float(low), float(high)]


def _summary(values: list[float], seed: int) -> dict:
    return {
        "n": len(values),
        "mean": float(mean(values)) if values else 0.0,
        "median": float(median(values)) if values else 0.0,
        "sample_sd": float(stdev(values)) if len(values) > 1 else 0.0,
        "mean_ci_95_percentile_bootstrap": _bootstrap_mean_ci(values, seed),
    }


def _best_cross_component_repair(damaged: nx.Graph) -> dict | None:
    """Oracle counterfactual: add the cross-component edge maximizing efficiency.

    This is an analytical upper-bound comparator, not an implementable policy.
    """
    components = [sorted(c, key=str) for c in nx.connected_components(damaged)]
    if len(components) < 2:
        return None
    before = graph_metrics(damaged)
    candidates = []
    for i, left in enumerate(components):
        for right in components[i + 1:]:
            for u in left:
                for v in right:
                    candidate = damaged.copy()
                    candidate.add_edge(u, v, weight=1.0)
                    metrics = graph_metrics(candidate)
                    candidates.append((metrics["global_efficiency"],
                                       metrics["algebraic_connectivity"], str(u), str(v), u, v, metrics))
    best = max(candidates, key=lambda x: (x[0], x[1], x[2], x[3]))
    return {
        "intervention": "oracle_best_cross_component_edge",
        "edge": [best[4], best[5]],
        "before": before,
        "after": best[6],
        "efficiency_gain": float(best[6]["global_efficiency"] - before["global_efficiency"]),
        "components_reduced": int(before["components"] - best[6]["components"]),
        "interpretation": "Oracle upper-bound counterfactual; not a deployable recommendation.",
    }


def run_phase_b1(trials: int = 100, seed: int = 20261227, n: int = 16) -> dict:
    if trials < 2:
        raise ValueError("At least two trials are required for uncertainty estimation")
    root_rng = random.Random(seed)
    report = {
        "phase": "B.1",
        "evidence_class": "synthetic_paired_simulation",
        "seed": seed,
        "trials_per_family": trials,
        "nodes_parameter": n,
        "primary_endpoint": "global_efficiency_loss",
        "comparison": "targeted top-effective-resistance edge failure versus one seeded random edge failure on the same graph",
        "families": {},
        "limitations": [
            "Synthetic graph results do not establish production resilience or service availability.",
            "Trials are repeated synthetic draws, not independent real-world incidents.",
            "Global efficiency and algebraic connectivity are structural proxies.",
            "The oracle repair is an upper-bound counterfactual, not a deployable policy.",
            "The experiment tests single-edge failures only; it does not model time, load or cascading failures.",
        ],
    }
    for family_index, family in enumerate(FAMILIES):
        targeted_rows, random_rows, paired = [], [], []
        exact_restore_gains, oracle_repairs = [], []
        for trial in range(trials):
            trial_seed = root_rng.randrange(0, 2**31)
            graph = build_graph(family, seed=trial_seed, n=n)
            ranked = rank_edges(graph)
            target = tuple(sorted((ranked[0]["u"], ranked[0]["v"])))
            edges = sorted((tuple(sorted(edge)) for edge in graph.edges),
                           key=lambda e: (str(e[0]), str(e[1])))
            random_edge = edges[random.Random(trial_seed ^ 0x5A17).randrange(len(edges))]
            baseline = graph_metrics(graph)

            target_result = inject_edge_failure(graph, target)
            random_result = inject_edge_failure(graph, random_edge)
            target_damage = _damage(baseline, target_result["after"])
            random_damage = _damage(baseline, random_result["after"])
            targeted_rows.append(target_damage)
            random_rows.append(random_damage)
            paired.append({metric: target_damage[metric] - random_damage[metric] for metric in METRICS})

            damaged = graph.copy()
            damaged.remove_edge(*target)
            restored = restore_failed_edge(damaged, target)
            exact_restore_gains.append(float(restored["after"]["global_efficiency"] -
                                             restored["before"]["global_efficiency"]))
            oracle = _best_cross_component_repair(damaged)
            if oracle is not None:
                oracle_repairs.append(oracle)

        metrics_out = {}
        for metric_index, metric in enumerate(METRICS):
            t_values = [row[metric] for row in targeted_rows]
            r_values = [row[metric] for row in random_rows]
            diffs = [row[metric] for row in paired]
            sd = stdev(diffs) if len(diffs) > 1 else 0.0
            metrics_out[metric] = {
                "targeted": _summary(t_values, seed + family_index * 100 + metric_index),
                "random_control": _summary(r_values, seed + family_index * 100 + metric_index + 20),
                "paired_difference_targeted_minus_random": _summary(
                    diffs, seed + family_index * 100 + metric_index + 40),
                "cohens_dz_paired": float(mean(diffs) / sd) if sd > 0 else None,
                "direction": "positive means targeted failures caused more damage",
            }
        report["families"][family] = {
            "metrics": metrics_out,
            "counterfactual_repairs": {
                "exact_restore_efficiency_gain": _summary(
                    exact_restore_gains, seed + family_index * 100 + 70),
                "oracle_cross_component_repairs_evaluated": len(oracle_repairs),
                "oracle_efficiency_gain": _summary(
                    [row["efficiency_gain"] for row in oracle_repairs],
                    seed + family_index * 100 + 80),
                "oracle_component_reduction": _summary(
                    [float(row["components_reduced"]) for row in oracle_repairs],
                    seed + family_index * 100 + 90),
                "example_oracle_repair": oracle_repairs[0] if oracle_repairs else None,
            },
        }
    return report


def write_phase_b1_report(path: str = "artifacts/phase_b1_statistical_report.json",
                          trials: int = 100, seed: int = 20261227, n: int = 16) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(run_phase_b1(trials=trials, seed=seed, n=n), indent=2),
                      encoding="utf-8")
    return target


if __name__ == "__main__":
    print(json.dumps(run_phase_b1(), indent=2))

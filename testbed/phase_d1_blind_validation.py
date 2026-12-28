"""Blinded synthetic validation for Phase D RCA and structural edge ranking.

All rankings are frozen from pre-intervention data. The harness uses synthetic
fault ground truth and reports metrics without assuming SRI superiority.
"""
from __future__ import annotations

import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

import networkx as nx

from engine.sri_engine import rank_edges
from testbed.phase_d_rca import analyze


def _edge_key(u, v):
    return tuple(sorted((str(u), str(v))))


def _rank_map(graph):
    rows = rank_edges(graph)
    sri = {_edge_key(r["u"], r["v"]): float(r["experimental_sri_score"]) for r in rows}
    er = {_edge_key(r["u"], r["v"]): float(r["er_baseline_score"]) for r in rows}
    degree = {_edge_key(u, v): float(graph.degree(u) + graph.degree(v)) for u, v in graph.edges()}
    between_raw = nx.edge_betweenness_centrality(graph, normalized=True)
    between = {_edge_key(u, v): float(value) for (u, v), value in between_raw.items()}
    return {"sri": sri, "effective_resistance": er, "degree": degree, "betweenness": between}


def _ranked_keys(scores):
    return [key for key, _ in sorted(scores.items(), key=lambda item: (-item[1], item[0]))]


def _topk_hit(ranking, truth, k):
    return int(truth in ranking[:k])


def _mrr(ranking, truth):
    try:
        return 1.0 / (ranking.index(truth) + 1)
    except ValueError:
        return 0.0


def _make_graph(family, seed, n=16):
    if family == "path":
        graph = nx.path_graph(n)
    elif family == "cycle":
        graph = nx.cycle_graph(n)
    elif family == "grid":
        graph = nx.convert_node_labels_to_integers(nx.grid_2d_graph(4, 4))
    elif family == "erdos_renyi":
        graph = nx.erdos_renyi_graph(n, 0.22, seed=seed)
        if not nx.is_connected(graph):
            components = [sorted(c) for c in nx.connected_components(graph)]
            for left, right in zip(components, components[1:]):
                graph.add_edge(left[0], right[0])
    else:
        raise ValueError(f"unsupported graph family: {family}")
    return nx.convert_node_labels_to_integers(graph)


def _edge_trials(trials, seed):
    rng = random.Random(seed)
    families = ("path", "cycle", "grid", "erdos_renyi")
    observations = defaultdict(list)
    for family in families:
        for trial in range(trials):
            graph = _make_graph(family, seed + trial, 16)
            # Freeze every baseline ranking before the fault is selected.
            rankings = {name: _ranked_keys(values) for name, values in _rank_map(graph).items()}
            truth = _edge_key(*rng.choice(sorted(graph.edges())))
            k = min(3, graph.number_of_edges())
            for method, ranking in rankings.items():
                observations[(family, method)].append({
                    "top1": _topk_hit(ranking, truth, 1),
                    "top3": _topk_hit(ranking, truth, k),
                    "mrr": _mrr(ranking, truth),
                })
    results = []
    for family in families:
        for method in ("sri", "effective_resistance", "degree", "betweenness"):
            rows = observations[(family, method)]
            results.append({
                "family": family, "method": method, "trials": len(rows),
                "top1_recall": statistics.mean(x["top1"] for x in rows),
                "top3_recall": statistics.mean(x["top3"] for x in rows),
                "mean_reciprocal_rank": statistics.mean(x["mrr"] for x in rows),
            })
    return results


def _rca_trials(trials, seed):
    rng = random.Random(seed + 900000)
    outcomes = []
    for trial in range(trials):
        root_shift = rng.uniform(4.5, 5.5)
        decoy_shift = root_shift * rng.uniform(1.05, 1.25)
        samples = []
        # Baseline and incident windows; root cause is deliberately subtler
        # than an unrelated decoy, so dependency evidence is needed to win.
        for t in range(20):
            for service, shift in (("root", root_shift), ("decoy", decoy_shift), ("symptom", 8.0)):
                baseline = 10.0 + rng.uniform(-0.03, 0.03)
                value = baseline if t < 12 else baseline + shift
                samples.append({"timestamp": t, "service": service,
                                "metrics": {"latency_ms": value}})
        payload = {
            "samples": samples,
            "dependencies": [{"service": "symptom", "dependency": "root"}],
            "symptom_service": "symptom",
            "baseline_points": 12,
        }
        result = analyze(payload)
        ranked = [row["service"] for row in result["ranked_candidates"]]
        # Baseline: largest anomaly only, ignoring dependency structure.
        metric_only = sorted(("root", "decoy"),
                             key=lambda service: -max(
                                 row["metrics"]["latency_ms"]
                                 for row in samples if row["service"] == service and row["timestamp"] >= 12))
        outcomes.append({
            "phase_d_top1": int(bool(ranked) and ranked[0] == "root"),
            "phase_d_top2": int("root" in ranked[:2]),
            "metric_only_top1": int(metric_only[0] == "root"),
            "phase_d_mrr": _mrr(ranked, "root"),
        })
    return {
        "trials": trials,
        "phase_d_top1_accuracy": statistics.mean(x["phase_d_top1"] for x in outcomes),
        "phase_d_top2_recall": statistics.mean(x["phase_d_top2"] for x in outcomes),
        "phase_d_mean_reciprocal_rank": statistics.mean(x["phase_d_mrr"] for x in outcomes),
        "metric_only_top1_accuracy": statistics.mean(x["metric_only_top1"] for x in outcomes),
        "note": "Synthetic single-root-cause benchmark; not production RCA evidence.",
    }


def run_validation(trials=100, seed=20261228):
    if trials < 1:
        raise ValueError("trials must be >= 1")
    return {
        "experiment": "phase-d1-blind-rca-and-sri-validation",
        "seed": seed,
        "trials_per_topology_family": trials,
        "edge_failure_prediction": _edge_trials(trials, seed),
        "metric_root_cause_attribution": _rca_trials(trials, seed),
        "protocol": {
            "ranking_frozen_before_fault_selection": True,
            "edge_fault_selection": "uniform random edge after ranking freeze",
            "edge_baselines": ["effective_resistance", "degree", "betweenness"],
            "rca_ground_truth": "synthetically injected root service",
            "rca_comparator": "largest metric anomaly without dependency evidence",
            "limitations": [
                "Synthetic graphs and metrics only",
                "Single edge faults and single root-cause service",
                "No production traces, logs, deployment events or workload replay",
                "Experimental SRI is the current 0.5 effective-resistance + 0.5 endpoint-degree score",
                "No claim of SRI superiority is made",
            ],
        },
    }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261228)
    parser.add_argument("--output", default="artifacts/phase_d1_blind_validation.json")
    args = parser.parse_args()
    result = run_validation(args.trials, args.seed)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

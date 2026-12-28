"""Phase D.1.1: impact-grounded, tie-aware blind validation with paired CIs.

Synthetic evidence only. Rankings are frozen before evaluating edge-removal
impact. Tied scores receive fractional top-k credit and expected reciprocal rank.
"""
from __future__ import annotations

import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

import networkx as nx
from scipy.stats import spearmanr

from engine.sri_engine import rank_edges
from testbed.phase_d_rca import analyze

METHODS = ("sri", "effective_resistance", "degree", "betweenness")
FAMILIES = ("path", "cycle", "grid", "erdos_renyi")


def _key(u, v):
    return tuple(sorted((str(u), str(v))))


def _rank_scores(graph):
    rows = rank_edges(graph)
    scores = {
        "sri": {_key(r["u"], r["v"]): float(r["experimental_sri_score"]) for r in rows},
        "effective_resistance": {_key(r["u"], r["v"]): float(r["er_baseline_score"]) for r in rows},
        "degree": {_key(u, v): float(graph.degree(u) + graph.degree(v)) for u, v in graph.edges()},
    }
    raw = nx.edge_betweenness_centrality(graph, normalized=True)
    scores["betweenness"] = {_key(u, v): float(value) for (u, v), value in raw.items()}
    return scores


def _tie_aware_metrics(scores, impacts, k=3):
    """Expected metrics over uniform random orderings within equal-score groups."""
    ordered = sorted(scores.items(), key=lambda x: -x[1])
    n = len(ordered)
    top_k_mass = 0.0
    expected_rr = 0.0
    remaining = k
    # Impact truth is the complete set tied at the maximum counterfactual loss.
    max_impact = max(impacts.values())
    truth = {edge for edge, value in impacts.items() if abs(value - max_impact) <= 1e-12}
    start = 1
    i = 0
    while i < n:
        j = i + 1
        while j < n and abs(ordered[j][1] - ordered[i][1]) <= 1e-12:
            j += 1
        group = [edge for edge, _ in ordered[i:j]]
        size = len(group)
        hits = sum(edge in truth for edge in group)
        slots = max(0, min(k - i, size))
        top_k_mass += slots * hits / size
        if hits:
            expected_rr += (hits / size) * sum(1.0 / rank for rank in range(start, start + size)) / max(1, len(truth))
        start += size
        i = j
    # Spearman correlation uses midranks and therefore handles score/impact ties.
    score_values = [scores[e] for e in impacts]
    impact_values = [impacts[e] for e in impacts]
    rho = spearmanr(score_values, impact_values).statistic
    return {
        "top1_impact_recall": _tie_aware_hits(scores, truth, 1) / max(1, len(truth)),
        "topk_impact_recall": _tie_aware_hits(scores, truth, k) / max(1, len(truth)),
        "expected_reciprocal_rank": expected_rr,
        "spearman_score_vs_impact": float(rho) if rho == rho else 0.0,
        "top_impact_edge_count": len(truth),
    }



def _tie_aware_hits(scores, truth, k):
    ordered = sorted(scores.items(), key=lambda x: -x[1])
    expected_hits = 0.0
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and abs(ordered[j][1] - ordered[i][1]) <= 1e-12:
            j += 1
        group = [edge for edge, _ in ordered[i:j]]
        slots = max(0, min(k - i, len(group)))
        expected_hits += slots * sum(edge in truth for edge in group) / len(group)
        i = j
    return expected_hits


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
    rows = []
    for family in FAMILIES:
        for trial in range(trials):
            graph = _make_graph(family, seed + trial, 16)
            # Freeze scores before counterfactual removals are evaluated.
            scores = _rank_scores(graph)
            baseline_eff = nx.global_efficiency(graph)
            impacts = {}
            for u, v in graph.edges():
                damaged = graph.copy()
                damaged.remove_edge(u, v)
                impacts[_key(u, v)] = baseline_eff - nx.global_efficiency(damaged)
            per_method = {
                method: _tie_aware_metrics(scores[method], impacts, k=min(3, graph.number_of_edges()))
                for method in METHODS
            }
            # Keep random-failure lookup as a secondary diagnostic, not the primary
            # structural-criticality endpoint.
            random_failed = _key(*rng.choice(sorted(graph.edges())))
            rows.append({
                "family": family, "trial": trial, "seed": seed + trial,
                "edge_count": graph.number_of_edges(),
                "random_failed_edge": list(random_failed),
                "random_failure_rank": {
                    method: _tie_aware_rank(scores[method], random_failed)
                    for method in METHODS
                },
                "methods": per_method,
            })
    return rows


def _tie_aware_rank(scores, target):
    ordered = sorted(scores.items(), key=lambda x: -x[1])
    start = 1
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and abs(ordered[j][1] - ordered[i][1]) <= 1e-12:
            j += 1
        group = [edge for edge, _ in ordered[i:j]]
        if target in group:
            return {
                "rank_min": start, "rank_max": start + len(group) - 1,
                "expected_reciprocal_rank": sum(1.0 / r for r in range(start, start + len(group))) / len(group),
            }
        start += len(group)
        i = j
    return {"rank_min": None, "rank_max": None, "expected_reciprocal_rank": 0.0}


def _bootstrap_ci(values, seed, iterations=4000):
    values = list(values)
    if not values:
        return {"estimate": None, "ci95": [None, None]}
    rng = random.Random(seed)
    n = len(values)
    means = [statistics.mean(values[rng.randrange(n)] for _ in range(n)) for _ in range(iterations)]
    means.sort()
    return {
        "estimate": statistics.mean(values),
        "ci95": [means[int(0.025 * iterations)], means[min(iterations - 1, int(0.975 * iterations))]],
        "bootstrap_iterations": iterations,
    }


def _paired_difference_ci(left, right, seed, iterations=4000):
    diffs = [a - b for a, b in zip(left, right)]
    result = _bootstrap_ci(diffs, seed, iterations)
    result["paired_difference_definition"] = "SRI minus comparator; positive favours SRI"
    result["n_paired_trials"] = len(diffs)
    return result


def _summarize_edges(raw, seed):
    summaries = []
    for family in FAMILIES:
        subset = [r for r in raw if r["family"] == family]
        for metric in ("top1_impact_recall", "topk_impact_recall",
                       "expected_reciprocal_rank", "spearman_score_vs_impact"):
            by_method = {
                method: [r["methods"][method][metric] for r in subset]
                for method in METHODS
            }
            summaries.append({
                "family": family, "metric": metric,
                "methods": {m: _bootstrap_ci(v, seed + i) for i, (m, v) in enumerate(by_method.items())},
                "paired_sri_minus_baseline": {
                    m: _paired_difference_ci(by_method["sri"], by_method[m], seed + 100 + i)
                    for i, m in enumerate(METHODS) if m != "sri"
                },
            })
    # Aggregate across all topology families, preserving paired trial records.
    for metric in ("top1_impact_recall", "topk_impact_recall",
                   "expected_reciprocal_rank", "spearman_score_vs_impact"):
        by_method = {m: [r["methods"][m][metric] for r in raw] for m in METHODS}
        summaries.append({
            "family": "all_families", "metric": metric,
            "methods": {m: _bootstrap_ci(v, seed + 500 + i) for i, (m, v) in enumerate(by_method.items())},
            "paired_sri_minus_baseline": {
                m: _paired_difference_ci(by_method["sri"], by_method[m], seed + 600 + i)
                for i, m in enumerate(METHODS) if m != "sri"
            },
        })
    return summaries


def _rca_trials(trials, seed):
    rng = random.Random(seed + 900000)
    outcomes = []
    for _ in range(trials):
        root_shift = rng.uniform(4.5, 5.5)
        decoy_shift = root_shift * rng.uniform(1.05, 1.25)
        samples = []
        for t in range(20):
            for service, shift in (("root", root_shift), ("decoy", decoy_shift), ("symptom", 8.0)):
                baseline = 10.0 + rng.uniform(-0.03, 0.03)
                value = baseline if t < 12 else baseline + shift
                samples.append({"timestamp": t, "service": service, "metrics": {"latency_ms": value}})
        payload = {
            "samples": samples,
            "dependencies": [{"service": "symptom", "dependency": "root"}],
            "symptom_service": "symptom", "baseline_points": 12,
        }
        result = analyze(payload)
        ranked = [row["service"] for row in result["ranked_candidates"]]
        metric_only = sorted(("root", "decoy"), key=lambda service: -max(
            row["metrics"]["latency_ms"] for row in samples
            if row["service"] == service and row["timestamp"] >= 12))
        outcomes.append({
            "phase_d_top1": int(bool(ranked) and ranked[0] == "root"),
            "phase_d_top2": int("root" in ranked[:2]),
            "metric_only_top1": int(metric_only[0] == "root"),
            "phase_d_mrr": 1.0 / (ranked.index("root") + 1) if "root" in ranked else 0.0,
        })
    return outcomes


def _summarize_rca(raw, seed):
    phase = [x["phase_d_top1"] for x in raw]
    metric = [x["metric_only_top1"] for x in raw]
    return {
        "trials": len(raw),
        "phase_d_top1_accuracy": _bootstrap_ci(phase, seed),
        "phase_d_top2_recall": _bootstrap_ci([x["phase_d_top2"] for x in raw], seed + 1),
        "phase_d_mean_reciprocal_rank": _bootstrap_ci([x["phase_d_mrr"] for x in raw], seed + 2),
        "metric_only_top1_accuracy": _bootstrap_ci(metric, seed + 3),
        "paired_top1_accuracy_difference": _paired_difference_ci(phase, metric, seed + 4),
        "raw_trial_count": len(raw),
        "note": "Synthetic single-root-cause benchmark; not production RCA evidence.",
    }


def run_validation(trials=100, seed=20261228, bootstrap_iterations=4000):
    if trials < 1 or bootstrap_iterations < 100:
        raise ValueError("trials must be >= 1 and bootstrap_iterations must be >= 100")
    edge_raw = _edge_trials(trials, seed)
    rca_raw = _rca_trials(trials, seed)
    return {
        "experiment": "phase-d1.1-impact-grounded-blind-validation",
        "seed": seed, "trials_per_topology_family": trials,
        "bootstrap_iterations": bootstrap_iterations,
        "edge_impact_validation": {
            "primary_endpoint": "global_efficiency_loss_after_single_edge_removal",
            "ranking_scores_frozen_before_counterfactual_impact_evaluation": True,
            "tie_policy": "fractional top-k credit and expected reciprocal rank over uniform within-tie permutations",
            "summaries": _summarize_edges(edge_raw, seed + 1000),
            "raw_trials": edge_raw,
        },
        "metric_root_cause_attribution": {
            **_summarize_rca(rca_raw, seed + 2000),
            "raw_trials": rca_raw,
        },
        "protocol": {
            "graph_families": list(FAMILIES),
            "methods": list(METHODS),
            "edge_impact_ground_truth": "global efficiency loss from removing each edge independently",
            "confidence_intervals": "paired nonparametric percentile bootstrap over independent seeded graph/trial units",
            "limitations": [
                "Synthetic graphs and metrics only",
                "Single-edge counterfactuals; no cascading or multi-edge failure dynamics",
                "Single synthetic RCA root cause; no production traces, logs or deployment events",
                "Experimental SRI remains 0.5 normalized effective resistance + 0.5 normalized endpoint-degree sum",
                "Bootstrap intervals quantify Monte Carlo trial variability under this generator, not external/production validity",
            ],
        },
    }


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261228)
    parser.add_argument("--bootstrap-iterations", type=int, default=4000)
    parser.add_argument("--output", default="artifacts/phase_d1_1_validation.json")
    args = parser.parse_args()
    result = run_validation(args.trials, args.seed, args.bootstrap_iterations)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

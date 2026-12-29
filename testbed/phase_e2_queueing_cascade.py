"""Phase E.2: queueing-aware, time-stepped overload cascade experiments.

This is a deliberately simplified discrete-time queue model, not a calibrated
production simulator. It adds stochastic arrivals, finite buffers, service
capacity, delayed redistribution, and bounded retry amplification to E.1.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import statistics
from pathlib import Path

import networkx as nx
import numpy as np

from testbed.phase_d2_e_experiments import TRAIN, HELD, make_graph

UTILIZATION_LEVELS = (0.50, 0.65, 0.75, 0.82)
REDISTRIBUTION_FRACTIONS = (0.50, 0.75, 1.00)
RETRY_FRACTIONS = (0.00, 0.10, 0.25)
METHODS = ("degree", "betweenness")


def _bootstrap(values, seed, iterations):
    values = list(values)
    if not values:
        return {"estimate": None, "ci95": [None, None], "n": 0}
    rng = random.Random(seed)
    n = len(values)
    draws = sorted(
        statistics.mean(values[rng.randrange(n)] for _ in range(n))
        for _ in range(iterations)
    )
    return {
        "estimate": statistics.mean(values),
        "ci95": [draws[int(0.025 * iterations)],
                 draws[min(iterations - 1, int(0.975 * iterations))]],
        "n": n,
        "bootstrap_iterations": iterations,
    }


def _capacity(g):
    return {v: 1.0 + 0.12 * g.degree(v) for v in g.nodes()}


def simulate_queue_cascade(
    g, initial_failure, utilization, redistribution_fraction,
    retry_fraction, seed, steps=60, buffer_service_seconds=4.0,
):
    """Run one outage realization and return graph-level cascade/queue metrics.

    Arrivals are Poisson with mean utilization*service_capacity per tick.
    Active nodes serve up to their capacity each tick. A node fails permanently
    when its backlog exceeds buffer_service_seconds * capacity. The failed
    node's backlog plus current arrivals are redistributed once, at the next
    tick, to active neighbours by capacity. A bounded fraction of redistributed
    work is duplicated as retry traffic. The untransferred share is shed.
    """
    if not 0 <= utilization < 1.5:
        raise ValueError("utilization must be in [0, 1.5)")
    if not 0 <= redistribution_fraction <= 1:
        raise ValueError("redistribution_fraction must be in [0, 1]")
    if not 0 <= retry_fraction <= 1:
        raise ValueError("retry_fraction must be in [0, 1]")
    if steps < 1 or buffer_service_seconds <= 0:
        raise ValueError("steps and buffer_service_seconds must be positive")

    rng = np.random.default_rng(seed)
    nodes = list(g.nodes())
    capacity = _capacity(g)
    active = set(nodes)
    active.remove(initial_failure)
    failed = {initial_failure}
    queue = {v: 0.0 for v in nodes}
    pending = {v: 0.0 for v in nodes}
    pending_failed_work = capacity[initial_failure] * utilization
    max_queue_ratio = 0.0
    total_arrivals = 0.0
    total_served = 0.0
    total_shed = 0.0
    total_retry = 0.0
    rounds_to_last_failure = 0

    def distribute(source, amount):
        nonlocal total_shed, total_retry
        neighbours = [v for v in g.neighbors(source) if v in active]
        transferable = amount * redistribution_fraction
        total_shed += amount - transferable
        if not neighbours or transferable <= 0:
            total_shed += transferable
            return
        weight = sum(capacity[v] for v in neighbours)
        retry_load = transferable * retry_fraction
        total_retry += retry_load
        routed = transferable + retry_load
        for v in neighbours:
            pending[v] += routed * capacity[v] / weight

    # Initial outage load is rerouted before the first simulated service tick.
    distribute(initial_failure, pending_failed_work)

    for tick in range(steps):
        if not active:
            break
        arrivals = {
            v: float(rng.poisson(capacity[v] * utilization))
            for v in active
        }
        for v in list(active):
            total_arrivals += arrivals[v] + pending[v]
            queue[v] += arrivals[v] + pending[v]
            pending[v] = 0.0
            total_served += min(queue[v], capacity[v])
            queue[v] = max(0.0, queue[v] - capacity[v])
            ratio = queue[v] / capacity[v]
            max_queue_ratio = max(max_queue_ratio, ratio)

        newly_failed = [
            v for v in active
            if queue[v] > buffer_service_seconds * capacity[v]
        ]
        if newly_failed:
            rounds_to_last_failure = tick + 1
        for v in newly_failed:
            active.remove(v)
            failed.add(v)
            # Queue plus one tick of expected incoming work is the failed load.
            failed_work = queue[v] + capacity[v] * utilization
            queue[v] = 0.0
            distribute(v, failed_work)

    n = max(1, len(nodes))
    return {
        "cascade_fraction": len(failed) / n,
        "failed_nodes": len(failed),
        "surviving_nodes": len(active),
        "max_queue_service_seconds": max_queue_ratio,
        "total_arrivals_and_routed_work": total_arrivals,
        "total_served_work": total_served,
        "total_shed_work": total_shed,
        "total_retry_work": total_retry,
        "rounds_to_last_failure": rounds_to_last_failure,
        "steps": steps,
    }


def _node_rankings(g):
    degree = {v: float(g.degree(v)) for v in g.nodes()}
    betweenness = nx.betweenness_centrality(g, normalized=True)
    return {"degree": degree, "betweenness": betweenness}


def _one_graph(g, family, split, trial, graph_seed, conditions, steps):
    rankings = _node_rankings(g)  # frozen before any intervention
    outcomes = []
    for ci, (util, redist, retry) in enumerate(conditions):
        impacts = {}
        for ni, node in enumerate(g.nodes()):
            result = simulate_queue_cascade(
                g, node, util, redist, retry,
                seed=graph_seed + 1000003 * ci + 97 * ni,
                steps=steps,
            )
            impacts[node] = result["cascade_fraction"]
        mean_impact = statistics.mean(impacts.values())
        no_cascade = statistics.mean(
            1.0 if value <= 1.0 / len(g) + 1e-12 else 0.0
            for value in impacts.values()
        )
        full_cascade = statistics.mean(
            1.0 if value >= 1.0 - 1e-12 else 0.0
            for value in impacts.values()
        )
        rank_corr = {}
        for method, scores in rankings.items():
            rho = nx.utils.misc
            from scipy.stats import spearmanr
            value = spearmanr(
                [scores[v] for v in g.nodes()],
                [impacts[v] for v in g.nodes()],
            ).statistic
            rank_corr[method] = float(value) if np.isfinite(value) else 0.0
        outcomes.append({
            "family": family, "split": split, "trial": trial,
            "graph_seed": graph_seed, "utilization": util,
            "redistribution_fraction": redist, "retry_fraction": retry,
            "mean_cascade_fraction": mean_impact,
            "no_cascade_fraction": no_cascade,
            "full_cascade_fraction": full_cascade,
            "risk_rank_correlation": rank_corr,
        })
    return outcomes


def run_phase_e2(
    trials_per_family=12, seed=20270102, bootstrap_iterations=1000,
    steps=60,
):
    if trials_per_family < 2 or bootstrap_iterations < 100:
        raise ValueError("trials_per_family >= 2 and bootstrap_iterations >= 100 required")
    conditions = [
        (u, r, q)
        for u in UTILIZATION_LEVELS
        for r in REDISTRIBUTION_FRACTIONS
        for q in RETRY_FRACTIONS
    ]
    records = []
    families = TRAIN + HELD
    for fi, family in enumerate(families):
        split = "train" if family in TRAIN else "held_out"
        for trial in range(trials_per_family):
            graph_seed = seed + fi * 100000 + trial
            g = make_graph(family, graph_seed, 16 + (trial % 3) * 2)
            records.extend(_one_graph(
                g, family, split, trial, graph_seed, conditions, steps
            ))

    condition_summaries = []
    for ci, (u, r, q) in enumerate(conditions):
        subset = [x for x in records
                  if x["utilization"] == u
                  and x["redistribution_fraction"] == r
                  and x["retry_fraction"] == q]
        held = [x for x in subset if x["split"] == "held_out"]
        def summarize(rows, field, offset=0):
            return _bootstrap([x[field] for x in rows],
                              seed + ci * 31 + offset, bootstrap_iterations)
        condition_summaries.append({
            "utilization": u, "redistribution_fraction": r, "retry_fraction": q,
            "all_families": {
                field: summarize(subset, field, i)
                for i, field in enumerate((
                    "mean_cascade_fraction", "no_cascade_fraction",
                    "full_cascade_fraction",
                ))
            },
            "held_out_families": {
                field: summarize(held, field, i + 10)
                for i, field in enumerate((
                    "mean_cascade_fraction", "no_cascade_fraction",
                    "full_cascade_fraction",
                ))
            },
            "risk_rank_correlation": {
                method: {
                    "all_families": _bootstrap(
                        [x["risk_rank_correlation"][method] for x in subset],
                        seed + ci * 41 + mi, bootstrap_iterations),
                    "held_out_families": _bootstrap(
                        [x["risk_rank_correlation"][method] for x in held],
                        seed + ci * 41 + mi + 10, bootstrap_iterations),
                } for mi, method in enumerate(METHODS)
            },
        })

    # Paired graph-level contrast against the lowest-load / no-retry reference.
    ref_condition = conditions[0]
    ref = {(x["family"], x["trial"]): x for x in records
           if (x["utilization"], x["redistribution_fraction"], x["retry_fraction"])
           == ref_condition}
    contrasts = []
    for ci, (u, r, q) in enumerate(conditions):
        cur = {(x["family"], x["trial"]): x for x in records
               if (x["utilization"], x["redistribution_fraction"], x["retry_fraction"])
               == (u, r, q)}
        all_delta = [cur[k]["mean_cascade_fraction"] - ref[k]["mean_cascade_fraction"]
                     for k in ref]
        held_delta = [cur[k]["mean_cascade_fraction"] - ref[k]["mean_cascade_fraction"]
                      for k in ref if cur[k]["split"] == "held_out"]
        contrasts.append({
            "utilization": u, "redistribution_fraction": r, "retry_fraction": q,
            "reference": {"utilization": ref_condition[0],
                          "redistribution_fraction": ref_condition[1],
                          "retry_fraction": ref_condition[2]},
            "all_families_delta": _bootstrap(all_delta, seed + 90000 + ci,
                                              bootstrap_iterations),
            "held_out_delta": _bootstrap(held_delta, seed + 91000 + ci,
                                          bootstrap_iterations),
        })

    return {
        "experiment": "phase-e2-queueing-aware-cascade",
        "seed": seed, "trials_per_family": trials_per_family,
        "graph_families": list(families), "development_families": list(TRAIN),
        "held_out_families": list(HELD),
        "graph_instances_per_condition": trials_per_family * len(families),
        "condition_count": len(conditions), "steps_per_run": steps,
        "bootstrap_iterations": bootstrap_iterations,
        "design": {
            "utilization_levels": list(UTILIZATION_LEVELS),
            "redistribution_fractions": list(REDISTRIBUTION_FRACTIONS),
            "retry_fractions": list(RETRY_FRACTIONS),
            "arrival_process": "Independent Poisson arrivals per active node per tick; mean = utilization × node service capacity.",
            "service_model": "Each active node serves up to capacity(v)=1+0.12×degree(v) per tick.",
            "finite_buffer": "Node fails permanently when post-service backlog exceeds 4×its service capacity.",
            "redistribution": "Failed backlog plus expected next-tick work is redistributed to active neighbours in proportion to capacity; untransferred work is shed.",
            "retry_model": "retry_fraction duplicates the redistributed workload as additional neighbour traffic; retry traffic is bounded by the tested fraction.",
            "ranking_freeze": "Degree and betweenness rankings are computed on the intact graph before any failure simulation.",
            "primary_endpoint": "Mean fraction of failed nodes across all single-node initiating failures, averaged per graph.",
            "uncertainty": "Percentile bootstrap over graph instances, with initiators nested inside graph.",
        },
        "conditions": condition_summaries,
        "paired_contrasts_vs_reference": contrasts,
        "limitations": [
            "Synthetic undirected unweighted graphs; no measured production topology.",
            "Poisson arrivals and degree-derived capacities are assumptions, not fitted operational distributions.",
            "Retry duplication is a simplified amplification mechanism, not a protocol-specific retry policy.",
            "No latency histograms, service-time distributions, timeout budgets, autoscaling or circuit-breaker dynamics.",
            "Results are not production outage probabilities, SLO forecasts or remediation recommendations.",
        ],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials-per-family", type=int, default=12)
    parser.add_argument("--seed", type=int, default=20270102)
    parser.add_argument("--bootstrap-iterations", type=int, default=1000)
    parser.add_argument("--steps", type=int, default=60)
    parser.add_argument("--output", default="artifacts/phase_e2_queueing_cascade.json")
    args = parser.parse_args()
    result = run_phase_e2(args.trials_per_family, args.seed,
                          args.bootstrap_iterations, args.steps)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({
        "experiment": result["experiment"],
        "conditions": result["condition_count"],
        "graph_instances_per_condition": result["graph_instances_per_condition"],
        "output": str(path),
    }, indent=2))


if __name__ == "__main__":
    main()

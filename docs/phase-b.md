# Phase B — Failure Injection and Counterfactual Experiments

## Purpose
Phase B adds deterministic structural failure experiments and repair counterfactuals. It runs entirely in GitHub Actions and does not connect to infrastructure.

## Experiments
For each supported graph family (path, cycle, grid, Erdős–Rényi), the report records baseline metrics, a targeted single-edge failure selected by the current effective-resistance ranking, a seeded random single-edge failure, a single-node failure, and a counterfactual restoring the targeted failed edge.

Each scenario records before/after node and edge counts, connected components, global efficiency and algebraic connectivity, plus metric deltas.

## Interpretation
A targeted failure is a ranking-based stress test, not a forecast that an edge will fail. The random case is a simple control, not a statistically powered comparison. Restoring the same edge is a controlled counterfactual, not proof that an operational remediation is safe or feasible.

## Limitations
- Synthetic graphs only; no live telemetry.
- Single-step structural failures only; no temporal cascade, queueing or workload redistribution.
- Structural metrics are proxies, not availability, latency or business impact.
- No automatic remediation or infrastructure mutation.
- Small graphs only; effective resistance currently uses dense linear algebra.

## Reproduction
GitHub Actions writes artifacts/phase_b_failure_experiments.json as a downloadable artifact.

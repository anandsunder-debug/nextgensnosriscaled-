# Phase E.1.1 — Corrected paired cascade sensitivity

## Objective
Separate utilization and redistribution effects from graph-to-graph demand-jitter variation.

## Six-step protocol
1. **Freeze graph identity:** generate each graph once per family/trial seed and reuse it across all 16 operating conditions.
2. **Pair demand jitter:** use the same per-node Uniform[-0.02,+0.02] realization for a graph at every utilization level; only the utilization baseline changes.
3. **Freeze structural scores:** compute SRI incident-mean, betweenness and degree on the intact graph before any failure simulation.
4. **Run the full factorial sweep:** 4 utilization targets × 4 redistribution fractions × 7 graph families × 100 graph instances; every node is a possible initiator.
5. **Quantify paired effects:** compare every condition with the 50% utilization / 25% redistribution reference using graph-matched differences and graph-cluster bootstrap 95% intervals (2,000 replicates). Report all seven graph families separately and retain development/held-out aggregates.
6. **Validate and archive:** run regression tests, execute the full CI experiment, upload the JSON artifact, and inspect all 16 conditions before interpretation.

## Model
- Capacity(v) = 1 + 0.12 × degree(v).
- Demand(v) = capacity(v) × (utilization + fixed graph-specific node jitter).
- On each synchronous cascade round, fraction r of a failed node's accumulated load is distributed to active neighbours proportional to capacity; fraction 1-r is shed.
- Primary endpoint: mean failed-node fraction averaged across all possible single-node initiators within each graph.
- Secondary endpoints: no-cascade fraction, full-cascade fraction, frozen-score Spearman association.

## Interpretation boundary
Paired jitter improves the fairness of condition comparisons. It does not make this model production-calibrated. The graphs remain synthetic, undirected and unweighted; the capacity rule is assumed. Queueing, retries, time-varying arrivals, latency, service-time distributions and traffic classes remain outside scope. Correlations are associations, not causal predictions.

## Reproducibility
`python -m testbed.phase_e1_sensitivity --trials-per-family 100 --seed 20261231 --bootstrap-iterations 2000 --output artifacts/phase_e1_1_corrected_paired.json`

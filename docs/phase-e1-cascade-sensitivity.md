# Phase E.1 — cascade sensitivity experiment

## Research question
Does the prior cascade saturation persist across plausible combinations of baseline utilization and failed-workload redistribution, and under which conditions do frozen structural node scores rank cascade impact?

## Preregistered design
- Utilization targets: 50%, 65%, 75%, 82%, with ±2 percentage-point node-level jitter.
- Redistribution fractions: 25%, 50%, 75%, 100%; the remainder is shed and not redistributed.
- Seven graph families: four development generators and three held-out generators.
- 100 seeded graph instances per family; identical graph seeds/topologies are reused across all 16 conditions.
- For every graph and condition, every node is used once as the initial failure.
- Node scores are frozen on the intact graph before cascade simulation.
- Primary endpoint: mean fraction of failed nodes averaged over all possible single-node initiators per graph.
- Secondary endpoints: no-cascade and full-cascade fractions, plus Spearman correlation between frozen node scores and cascade impact.
- 2,000 bootstrap replicates over graph instances; all initiating-node outcomes remain clustered within their graph.

## Explicit load-transfer rule
At each synchronous cascade round, a failed node passes fraction r of its accumulated workload to its active neighbours, proportionally to neighbour capacity. The remaining fraction (1-r) is shed. This is a simplified abstraction to expose sensitivity to load redistribution; it is not a model of any particular application's retry, failover, queueing or load-shedding policy.

Capacity(v) = 1 + 0.12 × degree(v). Demand(v) = capacity(v) × (utilization target + Uniform[-0.02,+0.02]).

## Interpretation rules
- A condition with nearly universal full cascades is considered saturated and uninformative for ranking.
- A condition with almost no cascades is considered under-stressed and also uninformative for ranking.
- A discriminative regime must show meaningful variation in cascade outcomes and reproducible held-out ranking association; no single winning condition will be selected by tuning against the held-out set.
- Report all 16 conditions, not only the most favourable one.

## Limitations
Synthetic unweighted undirected graphs, degree-derived capacity, static workload, no queueing/latency/retry model, no temporal arrivals, no calibration from production traces. Results are model sensitivity evidence only.

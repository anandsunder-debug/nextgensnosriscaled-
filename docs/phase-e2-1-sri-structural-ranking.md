# Phase E.2.1 — SRI-inclusive structural ranking

## Objective

Test whether the existing SRI-derived node ranking predicts node-specific
cascade impact under the Phase E.2 queueing-aware cascade model, compared with
degree and betweenness. This phase directly addresses the E.2 gap: SRI was not
included in the prior ranking comparison.

## Frozen structural scores

The existing edge score in `engine/sri_engine.py` is retained unchanged:

`experimental_sri_score = 0.5 × normalized effective resistance + 0.5 × normalized endpoint degree sum`.

The exploratory node proxy is the arithmetic mean of incident edge SRI scores.
Degree and normalized betweenness are computed on the intact graph. All scores
are frozen before any initiating failure is simulated. The node proxy is not
claimed to be a theoretically derived node-SRI.

## Experimental design

- Seven graph families: path, cycle, grid, Erdős–Rényi, Watts–Strogatz,
  Barabási–Albert, and random regular.
- 24 graph instances per family (168 total per condition); 72 held-out
  instances per condition across the three held-out families.
- 36 factorial conditions: utilization 50/65/75/82%; redistribution
  50/75/100%; retry amplification 0/10/25%.
- 60 ticks per realization; 2,000 graph-instance bootstrap iterations.
- Same graph and initiating node are paired across conditions.
- Common random numbers: one uniform arrival-quantile matrix per
  graph/initiating-node pair is reused across all conditions. Condition-specific
  Poisson arrivals are obtained through inverse-CDF transformation.

## Ranking outcomes

For each condition and method, report:
- Spearman correlation with node-specific cascade fraction;
- tie-aware Top-1 recall;
- tie-aware Top-3 recall;
- tie-neutral MRR;
- all-family and held-out summaries with percentile bootstrap intervals.

Paired metric deltas are calculated against the 50% utilization / 50%
redistribution / 0% retry reference condition.

## Interpretation guardrails

This is a synthetic structural-ranking benchmark. A positive association does
not prove causality or establish production remediation value. The queueing
model retains Poisson arrivals, degree-derived capacities, a four-service-second
backlog threshold, and simplified retry duplication. It does not model measured
service-time distributions, application latency, timeout budgets, retry
backoff, circuit breakers, autoscaling, or production telemetry.

The E.2.1 output must be inspected before drawing conclusions. No method is
pre-declared as the winner; SRI, degree, and betweenness are compared on the
same graph instances and arrival-quantile streams.

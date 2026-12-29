# Phase E.2 — Queueing-aware dynamic cascade validation

## Research question
Do the nonlinear cascade and topology-generalization patterns observed in Phase E.1.1 persist when the static load-transfer abstraction is replaced by a time-stepped queue model with stochastic arrivals, finite buffers, service capacity and retry amplification?

## Model
- Four utilization targets: 50%, 65%, 75%, 82%.
- Three failed-workload redistribution fractions: 50%, 75%, 100%.
- Three retry amplification fractions: 0%, 10%, 25%.
- Seven graph families; development and held-out families remain separated.
- Independent Poisson arrivals per active node per tick, with mean equal to utilization × node service capacity.
- Service capacity(v) = 1 + 0.12 × degree(v).
- Each active node serves up to its capacity per tick.
- A node fails permanently when post-service backlog exceeds four service-capacity ticks.
- Failed backlog plus expected next-tick work is redistributed to active neighbours in proportion to capacity. The untransferred fraction is shed.
- Retry fraction duplicates the redistributed workload as additional neighbour traffic.
- Degree and betweenness are frozen on the intact graph before failure experiments.

## Outcomes
Primary: mean failed-node fraction over every possible single-node initiating failure, averaged per graph.

Secondary: no-cascade fraction, full-cascade fraction, maximum queue/service-capacity ratio, shed work, retry work, and frozen-score Spearman association.

## Paired design and uncertainty
All 36 operating conditions use the same graph seeds/topologies. Conditions are compared with 50% utilization / 50% redistribution / 0% retry using graph-matched differences. Bootstrap confidence intervals resample graph instances, keeping node initiators clustered within each graph.

## Interpretation boundary
This is a synthetic queueing-aware extension, not a calibrated discrete-event production simulator. Poisson arrivals, degree-derived service capacities, finite-buffer threshold and retry duplication are assumptions. It omits service-time distributions, protocol-specific retry/backoff, latency histograms, timeouts, autoscaling, circuit breakers and measured production topology. It cannot produce production outage probabilities or SLO forecasts.

## Reproduction
`python -m testbed.phase_e2_queueing_cascade --trials-per-family 12 --seed 20270102 --bootstrap-iterations 1000 --steps 60 --output artifacts/phase_e2_queueing_cascade.json`

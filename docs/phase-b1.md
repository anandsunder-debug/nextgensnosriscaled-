# Phase B.1 — Repeated Paired Trials and Statistical Comparison

## Design
The experiment runs 100 seeded trials per graph family: path, cycle, grid and Erdős–Rényi. In each trial, targeted and random edge failures are applied to the same graph. The targeted edge is selected by the existing top-effective-resistance ranking. The random edge is selected deterministically from the same graph using a trial-specific seed.

## Outcomes
Primary endpoint: loss in global efficiency after edge removal. Secondary endpoints: loss in algebraic connectivity and increase in connected-component count. Each family reports targeted and random means, medians, sample standard deviations, percentile-bootstrap 95% confidence intervals, paired mean differences and paired Cohen's dz where defined.

Positive paired differences mean targeted failures caused more structural damage than random failures. A confidence interval crossing zero does not establish a directional difference. Cohen's dz is descriptive and is not a substitute for the interval or a pre-registered inferential test.

## Counterfactual repair comparison
The experiment reports the efficiency gain from restoring the exact failed edge. When a failure disconnects the graph, it also searches cross-component candidate edges and reports the best structural repair by global efficiency (with algebraic connectivity as a tie-breaker). This is an oracle upper-bound comparator, not a deployable policy. It is not evaluated as an independent intervention with real-world cost or feasibility constraints.

## Reproducibility and limits
The root seed, trial count and graph size are included in the JSON. Bootstrap resampling uses deterministic seeds. This is a synthetic paired simulation, not evidence from independent real-world incidents. Graph metrics are structural proxies, not availability, latency, throughput or business outcomes. No temporal cascade, load redistribution or production remediation is modeled.

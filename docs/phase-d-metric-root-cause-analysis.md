# Phase D — Metric-led root-cause analysis

## Objective
Move beyond static edge criticality toward evidence-ranked diagnosis of an observed service symptom using time-series metric deviations and the measured dependency graph.

## Implemented baseline
- Accepts time-aligned samples with service, timestamp and numeric metrics.
- Uses a pre-incident baseline and median absolute deviation (MAD) to quantify robust shifts.
- Ranks anomalous services using anomaly magnitude and dependency distance to the symptom service. Existing topology semantics are caller -> dependency.
- Emits per-metric evidence and an explicit insufficient-evidence state.
- Deterministic unit tests cover upstream anomaly ranking, stable metrics and invalid inputs.

## Critical interpretation
The diagnostic score is a ranking heuristic, not a probability, causal effect, or proof of root cause. Shared infrastructure, common-cause events, missing telemetry and clock skew can mislead.

## Next validation gate
Run blinded fault injections with known injected root-cause service and varied topologies/workloads. Freeze windows and parameters before injection. Compare top-1/top-3 accuracy, mean reciprocal rank, false-positive rate, time-to-diagnosis and abstention against largest single-metric deviation, dependency distance, degree, effective resistance and SRI. Report confidence intervals over independent seeds. Include no-fault controls and multi-fault runs. No remediation is enabled.

See testbed/phase_d_rca_example.json for synthetic input format; it is not experimental evidence.

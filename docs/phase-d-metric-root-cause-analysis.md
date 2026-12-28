# Phase D — Metric-led root-cause analysis

## Objective
Move beyond static edge criticality toward evidence-ranked diagnosis of an observed service symptom using time-series metric deviations and the measured dependency graph.

## Implemented baseline
- Accepts time-aligned samples with service, timestamp and numeric metrics.
- Uses a pre-incident baseline and median absolute deviation (MAD) to quantify robust shifts.
- Ranks anomalous services using anomaly magnitude and dependency distance to the symptom service. Existing topology semantics are caller -> dependency.
- Emits per-metric evidence and an explicit insufficient-evidence state.
- Deterministic unit tests cover upstream anomaly ranking, stable metrics and invalid inputs.

## Prometheus integration

`testbed/phase_d_rca_prometheus.py` now collects time-series metrics through the Prometheus HTTP API `query_range` endpoint and dependency counters through an instant query. It aligns metric samples by timestamp and service, then passes the resulting payload to the Phase D analyzer. The default PromQL examples expect `http_requests_total`, `http_request_duration_seconds_bucket`, and `demo_dependency_calls_total` with `service` and `dependency` labels. Supply `--metrics-json` and `--dependency-query` to adapt to an environment's metric names. The default dependency query uses a trailing five-minute `increase()` window.

Example (replace the service name and timestamps with the incident window):

```bash
python -m testbed.phase_d_rca_prometheus --prometheus-url http://localhost:9090 --symptom-service checkout --start 1798400000 --step 30s --baseline-points 12 --output artifacts/phase_d_prometheus_rca.json
```

The adapter does not infer missing dependency edges, and it requires at least `baseline_points + 1` aligned samples per service/metric for an anomaly score. Query expressions must match the actual Prometheus schema. This adapter is not yet a trace/log/change-event correlation engine.

## Critical interpretation
The diagnostic score is a ranking heuristic, not a probability, causal effect, or proof of root cause. Shared infrastructure, common-cause events, missing telemetry and clock skew can mislead.

## Next validation gate
Run blinded fault injections with known injected root-cause service and varied topologies/workloads. Freeze windows and parameters before injection. Compare top-1/top-3 accuracy, mean reciprocal rank, false-positive rate, time-to-diagnosis and abstention against largest single-metric deviation, dependency distance, degree, effective resistance and SRI. Report confidence intervals over independent seeds. Include no-fault controls and multi-fault runs. No remediation is enabled.

See testbed/phase_d_rca_example.json for synthetic input format; it is not experimental evidence.

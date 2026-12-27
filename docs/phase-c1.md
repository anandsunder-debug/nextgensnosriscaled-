# Phase C.1 — repeated fault/recovery and telemetry validation

Phase C.1 extends the isolated Phase C Docker Compose test bed.

## Changes
- Effective-resistance and degree normalization treat values within relative tolerance 1e-9 and absolute tolerance 1e-12 as tied. A constant/tied vector receives neutral score 0.5.
- Live telemetry is queried through the Prometheus HTTP API at /api/v1/query. Service reachability remains a separate direct /health check.
- A configurable repeated inventory fault experiment (10 cycles in CI) records the observed gateway transition time to HTTP 503 after fault activation and HTTP 200 after recovery.
- JSON artifacts preserve trial-level measurements and evidence boundaries.

## Interpretation
Fault detection and recovery durations are test-harness HTTP transition times on the CI runner. They are not production RTO, MTTR, SLO, or customer-impact measurements.

## Limitations
The three-node dependency graph remains statically declared and represented as undirected. The test injects an application-level controlled fault, not a host, network, database, or Kubernetes failure. No production validity, predictive accuracy, causal superiority, or safe autonomous remediation is established.

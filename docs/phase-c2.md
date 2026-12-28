# Phase C.2 — dynamic structural observation and comparative ranking

## Objective
Replace the Phase C.1 statically declared dependency graph with a graph reconstructed from observed service-to-service dependency-call counters exposed to Prometheus.

## Implementation
- Reads `demo_dependency_calls_total` through the Prometheus HTTP API.
- Retains the observed directed graph and its cumulative call counts.
- Creates a weighted undirected projection by summing counts for opposite-direction calls. This projection is used only because the current effective-resistance and experimental SRI implementation requires an undirected graph.
- Compares edge-level scores from the experimental SRI, effective-resistance baseline, endpoint-degree baseline, and edge-betweenness baseline.
- Emits a JSON artifact with graph provenance, observations, scores, connectivity state, and explicit evidence boundaries.

## Interpretation
The Prometheus samples are cumulative counters at collection time, not interval rates. Scores are descriptive structural priorities, not validated failure predictions. The current SRI score remains the existing experimental blend of normalized effective resistance and endpoint degree; it is not an independently validated new metric.

## Limitations
- Only dependencies instrumented by the demo service are observable.
- The directed-to-undirected projection loses directionality and aggregates opposite directions.
- Cumulative counts depend on process lifetime and scrape timing; they are not normalized traffic rates.
- Effective resistance requires a connected undirected graph. Disconnected projections are reported without ranking rather than silently repaired.
- This phase does not yet inject blind multi-service failures or calculate prediction accuracy, precision/recall, false-positive rates, confidence intervals, or causal superiority.
- Results are from an isolated local CI testbed, not production systems.

## Reproduction
Run `python testbed/dynamic_topology.py --output artifacts/phase_c2_dynamic_topology.json` while the Compose testbed and Prometheus are running.

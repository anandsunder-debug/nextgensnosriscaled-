# Next experimental programme — Phases D.1.2.1, D.2, E, F and G

## Purpose and status
This programme corrects the tie-handling defect in Phase D.1.2, extends static impact testing to compound edge and node failures, introduces a transparent synthetic workload-overload cascade model, compares equal-budget capacity interventions, and adds a fail-closed quality/provenance gate for the Prometheus demo testbed.

## D.1.2.1 — tie-aware correction
Top-1 and Top-3 impact recall award expected fractional credit over all uniform permutations within equal-score groups. Ranking scores remain frozen before single-edge counterfactual impacts are computed. The original Phase D.1.2 artifact is retained as the historical, provisional result; the corrected run writes a separate artifact.

## D.2 — compound edge and node failures
For each generated graph, structural scores are computed before removal. The experiment removes the top two edges selected by SRI, betweenness, effective resistance, and degree, then compares the outcomes with a paired random two-edge removal on that same graph. A parallel single-node failure experiment compares the top node under a mean incident-edge SRI proxy, node betweenness and degree against a paired random node.

Endpoints: global-efficiency loss, largest-component loss, and algebraic-connectivity loss. The incident-edge SRI aggregation is exploratory and must not be described as a derived node-SRI theory.

## E — dynamic workload and cascading failures
The model assigns each service a capacity based on graph degree and an initial workload at 82% ± 2% of capacity. An initial service failure redistributes its current workload among active adjacent services in proportion to their capacity. Services exceeding capacity fail synchronously in the next round; their accumulated workload is redistributed in subsequent rounds.

The primary endpoint is the fraction of services failed after one initiating service failure. Node score/cascade-impact ranking correlation is reported. This is a deliberately simplified discrete overload model, not a calibrated queueing or production failure model.

## G — equal-budget intervention comparison
One seeded initiating failure is selected per graph. Each intervention policy receives the same total capacity addition (8% of baseline network capacity), split evenly across its two protected services. The failed initiating service is excluded from protection. Policies are SRI incident-mean, betweenness, degree, and random. The experiment reports cascade-fraction reduction versus no intervention. No policy is assumed to win.

## F — telemetry quality and provenance gate
The GitHub Actions live testbed collects dependency counters and service snapshots through the Prometheus HTTP API. The quality gate checks Prometheus provenance, positive observed dependencies, connected projection, minimum service count, counter validity, nonzero request activity, and timestamp alignment.

This is still telemetry from the isolated synthetic demo services. The repository does not contain production enterprise telemetry, so Phase F does not establish external or production validity.

## Reproduction commands
D.1.2.1: python -m testbed.phase_d1_2_incremental_value --trials-per-family 100 --seed 20261229 --bootstrap-iterations 4000 --output artifacts/phase_d1_2_1_tie_aware.json

D.2/E/G: python -m testbed.phase_d2_e_experiments --trials-per-family 100 --seed 20261230 --bootstrap-iterations 2000 --output artifacts/phase_d2_e_dynamic_resilience.json

F: python -m testbed.phase_f_telemetry_validation --topology artifacts/phase_c2_dynamic_topology.json --snapshot artifacts/live_service_snapshot.json --require-valid --output artifacts/phase_f_telemetry_validation.json

## Limits
All D.2/E/G graph experiments are synthetic. The dynamic model has no time-varying arrivals, service-time distributions, latency/queueing, retries, traffic classes, application-specific dependency semantics, or calibrated capacities. Equal-budget simulated capacity additions are not operational recommendations. F checks the local demo testbed only. Real service traces and incident labels remain necessary for external validation.

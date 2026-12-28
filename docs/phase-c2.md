# Phase C.2.1 — telemetry-window validation and data-sufficiency gate

## Objective

Resolve the Phase C.2 result in which the corrected collector found no positive dependency observations. The revision makes telemetry freshness and observation-window semantics explicit, generates a fresh dependency workload before collection, and prevents a data-insufficient run from being treated as a successful ranking experiment.

## Changes

- The collector now queries a defined trailing-window counter increase:
  `sum by (service, dependency) (increase(demo_dependency_calls_total[1m]))`.
- The JSON artifact records the exact PromQL query, observation window, number of raw series returned, directed edges, and observed call increases.
- Non-finite values, zero/non-positive increases, missing labels, and self-dependencies are excluded.
- The demo service explicitly declares HELP and TYPE metadata for dependency-call and dependency-error counters. Calls are counted when attempted, including failed calls.
- CI generates a fresh gateway workload after the C.1 fault/recovery trials, waits for a new 5-second Prometheus scrape, then runs C.2.
- CI invokes the collector with `--require-edges`. If no connected rankable graph is present, the job fails the data-sufficiency gate. Artifact upload runs even on failure so the diagnostic JSON is retained.
- Unit tests cover query-window construction, invalid windows, filtering, directed topology, projection, and disconnected-graph handling.

## Measurement semantics

Prometheus `increase(counter[1m])` estimates the increase over the trailing one-minute range, accounting for counter resets and scrape interpolation. It is a windowed count estimate, not a per-second rate. The five-second scrape interval and one-minute range are recorded as experiment configuration.

## Expected test-bed topology

A successful workload should yield positive directed edges:
- gateway → catalog
- gateway → inventory

The two edges form a connected three-node undirected projection for the current ranking engine. These expected edges are test-fixture expectations, not claims about any external or production topology.

## Acceptance criteria

1. Unit tests pass.
2. The CI workload produces positive dependency counter increases.
3. The artifact reports at least two directed positive edges and a connected projection.
4. The data-sufficiency gate passes only when the comparison status is `ranked`.
5. The artifact preserves raw edge counts, the exact query and the evidence boundary.

## Evidence limits

A successful C.2.1 run validates telemetry instrumentation and descriptive ranking in the local Docker Compose harness only. It does not validate failure prediction, ranking accuracy, causal superiority, production performance, or autonomous remediation. Those require separate blind, seeded, held-out experiments.

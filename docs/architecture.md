# Architecture

```mermaid
flowchart LR
  A[250 monitored services] --> B[OTel and Prometheus exporters]
  A --> C[Fluent Bit]
  B --> D[Prometheus]
  C --> E[Approved log archive]
  D --> F[Telemetry normalization]
  E --> F
  F --> G[Versioned dependency graph]
  G --> H[Effective-resistance baseline]
  G --> I[Experimental SRI evaluation]
  H --> J[IRISSA decision support]
  I --> J
  J --> K[Human approval control room]
  K --> L[Audited operator action]
  D --> M[Grafana]
  J --> N[S3 experiment and audit records]
```

## Components and boundaries
- **Sources:** Tomcat/JVM, IBM MQ/ITX, EKS workloads, APIs and databases. Integrate through supported exporters or OpenTelemetry instrumentation; source coverage must be measured.
- **Collection:** OTel Collector for configured telemetry, Prometheus for selected scrape targets, Fluent Bit for approved logs. Enforce label allowlists and cardinality budgets.
- **Storage:** Prometheus is the short-retention operational store (15-day pilot default). S3 stores approved aggregates, graph snapshots, experiment outputs and audit records.
- **Graph analytics:** Create versioned graph snapshots with timestamp, data window, source coverage, missing-edge indicators, directionality and component count.
- **Decision support:** Calculate an effective-resistance baseline for eligible undirected weighted graphs. Compare experimental SRI outputs against this and simple operational heuristics. Record abstentions and uncertainty.
- **Control room:** IRISSA displays evidence, rationale, policy checks and proposed actions. Production-affecting actions require human approval.

## Scientific limits
Effective resistance is defined for connected undirected networks with a specified conductance interpretation. Disconnected graphs need component-aware handling; directed, temporal and multilayer graphs need separately justified operators. Do not silently symmetrize production dependency graphs.

Synthetic experiments to date do not establish production effectiveness, operational safety, causality or a universal resilience score. The tested direct max-effective-resistance heuristic outperformed the learned adaptive SRI policy across six synthetic graph families. Preserve this baseline and report comparative outcomes honestly.

## Availability and scaling
- EKS worker nodes span three AZs in private subnets.
- The pilot uses one NAT gateway to reduce fixed cost; this is an egress availability dependency, not a production HA design.
- Prometheus is a StatefulSet with persistent storage; define backup/restore objectives and test recovery.
- Keep SRI batch workloads isolated from telemetry ingestion. Batch jobs should be on-demand and retry-safe.
- Scale Grafana and IRISSA horizontally only after load testing and state/dependency review.

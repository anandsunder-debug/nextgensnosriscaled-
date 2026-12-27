# Capacity and cost model

## Pilot assumptions

| Input | Planning assumption |
|---|---:|
| Monitored services | 250 |
| Active metric series/service | 40 |
| Service scrape interval | 30 seconds |
| Platform metric series | 5,000 |
| Platform scrape interval | 15 seconds |
| Approximate ingest rate | 667 samples/second |
| Approximate monthly samples | 1.73 billion |
| Log volume | 5 GB/day (150 GB/month) |
| Prometheus hot retention | 15 days |
| Trace sampling | 5% baseline, selectively increased during incidents |

These are modelling inputs, not measured guarantees. Cardinality, histogram expansion, label churn, scrape failures and bursts can materially change sizing.

## Initial sizing hypothesis
- Baseline worker pool: 3 × `m7g.xlarge` across three AZs (12 vCPU / 48 GiB aggregate).
- Optional SRI batch pool: `c7g.xlarge`, 0–3 nodes, only for retry-safe workloads.
- Optional memory pool: `r7g.large`, 0–2 nodes only if profiling demonstrates need.
- Prometheus initial request: 2 vCPU / 8 GiB; 300 GB gp3 PVC.
- Grafana initial request: 250m CPU / 512 MiB.
- IRISSA API initial request: 500m CPU / 1 GiB, two replicas for production-like testing.
- Collection-agent resources must be measured against actual endpoint count and log rate.

Graviton compatibility must be confirmed for every collector, exporter and custom image. Load-test and observe CPU throttling, memory, WAL growth, disk IOPS, scrape duration and query latency.

## Illustrative monthly cost envelope
A prior planning worksheet estimated approximately **US$500–700/month** (roughly **₹46,500–65,100 at ₹93/USD**) for a small pilot footprint, before tax. This is not a current AWS quote. Region, instance rates, EKS pricing, NAT traffic, ALB usage, CloudWatch ingestion, endpoints, backups and transfer can materially change it.

Price these categories in AWS Pricing Calculator before provisioning: EKS control plane, EC2, EBS, NAT hourly and per-GB processing, public IPv4, ALB/LCU, S3 storage and requests, CloudWatch, KMS, interface endpoints, snapshots and data transfer.

## FinOps controls
1. Enforce metric label allowlists and cardinality budgets.
2. Downsample or drop low-value metrics only with service-owner and SLO review.
3. Filter, compress and lifecycle logs; avoid unnecessary hot retention.
4. Validate diagnostic impact before adaptive trace sampling.
5. Run graph calculations on demand and cache immutable snapshots.
6. Use Spot only for checkpointed/retry-safe batch jobs, never for the sole telemetry store.
7. Use an S3 gateway endpoint for S3 traffic from private subnets.
8. Configure AWS Budgets and cost anomaly alerts before scaling ingestion.

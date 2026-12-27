# Security and operations guardrails

## Security baseline
- Keep worker nodes in private subnets. Restrict cluster API access to approved networks or a controlled access path.
- Encrypt EBS and S3 according to organizational policy; use customer-managed KMS keys where required.
- Enable S3 versioning, block public access, bucket-owner-enforced ownership and lifecycle policies.
- Use IRSA/OIDC for workload identity; do not distribute node-role credentials to application pods.
- Run containers as non-root, drop Linux capabilities, use read-only root filesystems where compatible, and set requests/limits.
- Pin chart versions and image digests in release environments.
- Store secrets in an approved secret manager, never in Git, Helm values, ConfigMaps or CI logs.
- Apply network policies and restrict egress to required destinations.
- Separate application, telemetry and audit permissions.

## Operational guardrails
- No production auto-remediation is enabled by this repository.
- Human approval is mandatory for production-affecting actions.
- Record graph snapshot ID, data window, feature version, policy version, baseline comparison, uncertainty/abstention and operator decision.
- Provide kill switches for recommendation generation and any future action executor.
- Require idempotency, bounded retries, rate limits, dry-run and rollback plans before introducing automation.
- Do not use model output as the sole basis for failover, scaling, restart or traffic-shift decisions.

## Validation gates
1. Threat model and data classification complete.
2. Exporter coverage and metric cardinality measured.
3. Load test at expected peak plus agreed headroom.
4. Prometheus backup and restore demonstrated.
5. Multi-AZ failure and node replacement tested.
6. SRI and effective-resistance baseline evaluated on representative anonymized infrastructure graphs.
7. Independent replication and prospective shadow-mode review completed before operational claims.

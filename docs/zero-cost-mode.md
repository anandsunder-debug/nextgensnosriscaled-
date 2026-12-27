# Zero-cost operating mode

For the current research phase, use GitHub Actions only. Do not run Terraform, create AWS resources, enable paid APIs, or provision EKS. The Actions workflow installs open-source Python dependencies on a hosted runner, executes deterministic tests and synthetic graph experiments, and publishes a JSON artifact. GitHub Actions usage is subject to current account and repository quotas; monitor usage in GitHub Settings. No live service telemetry is collected in this mode.

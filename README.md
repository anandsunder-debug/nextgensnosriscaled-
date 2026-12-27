# Next-Gen SNO–SRI Scaled Observability Platform

Cost-conscious reference architecture for graph-aware observability and resilience analysis across up to 250 monitored services.

## Research boundary
The current SNO–SRI evidence is based on synthetic benchmarks, not production validation. In the tested comparisons, direct max-effective-resistance ranking outperformed the learned adaptive SRI policy across six synthetic graph families. This repository therefore retains effective resistance as a transparent baseline and treats SRI/IRISSA as experimental decision-support components—not as a proven operational resilience standard or autonomous remediation authority.

## Planned contents
Terraform reference infrastructure, Helm deployment charts, architecture and capacity documentation, deployment runbook, security guardrails, and CI validation.

## Safety
No production auto-remediation is enabled by default. Human approval is required for production-affecting actions. Never commit credentials, kubeconfigs, Terraform state, customer telemetry, or private keys.

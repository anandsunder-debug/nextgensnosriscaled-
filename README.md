# Next-Gen SNO–SRI Scaled Observability Platform

A **₹0 research and prototype path** for graph-aware observability. The initial implementation runs in GitHub Actions and requires no AWS account, cluster, paid API or local installation.

## Research boundary
The current evidence is synthetic. Prior experiments found that direct max-effective-resistance ranking outperformed the learned adaptive SRI policy in six tested synthetic graph families. This prototype preserves effective resistance as a transparent baseline and labels the combined resistance/degree score as experimental. It does not claim production validation, causal proof, operational safety or a universal resilience standard.

## Repository modules
- `engine/`: graph generation, graph metrics, effective resistance and experimental ranking.
- `telemetry/`: deterministic synthetic service metrics and Prometheus exposition text.
- `tests/`: mathematical and telemetry regression tests.
- `.github/workflows/sno-sri-ci.yml`: GitHub Actions test and benchmark workflow.
- `terraform/` and `helm/`: deferred deployment scaffolding; do not run these for the ₹0 path.

## Run in GitHub
Every push to `main`, pull request and manual workflow dispatch runs pytest and creates a downloadable JSON benchmark artifact. Find it under **Actions → SNO-SRI free research pipeline → Artifacts**.

## Phase C: live microservices test bed\n\nA Docker Compose integration harness with gateway, catalog and inventory HTTP services, Prometheus scraping, controlled fault injection and a live SNO–SRI telemetry collector is available in [`testbed/`](testbed/README.md). It runs in CI on the Phase C pull request and publishes a live telemetry snapshot as an artifact. This is an isolated demo, not production validation.\n\n## Optional local execution
```bash
python -m pip install -r requirements.txt
pytest
python -m engine.resilience_simulator
```

## Mathematical definition
For a connected undirected weighted graph with Laplacian (L), effective resistance between nodes (u,v) is
[
R_{uv}=(e_u-e_v)^T L^+ (e_u-e_v),
]
where (L^+) is the Moore–Penrose pseudoinverse. The current dense implementation is intended for small research graphs, not production-scale computation. Directed or disconnected graphs are rejected by the edge-resistance routine rather than silently coerced.

## Important limitations
- Synthetic telemetry is not connected to live services.
- The experimental score is a transparent heuristic, not a trained or calibrated predictor.
- No production remediation, cloud provisioning or external API calls occur.
- GitHub Actions usage is subject to GitHub account and repository limits.
- Cloud deployment remains deferred until funding and a security review are available.

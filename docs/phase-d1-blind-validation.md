# Phase D.1 — Blind RCA and structural prediction validation

## Purpose

Phase D.1 adds two explicit evidence gates:

1. Measure root-cause attribution against a known injected service, comparing dependency-aware metric RCA with a metric-only baseline.
2. Measure pre-fault structural edge ranking against blind edge failures, comparing experimental SRI with effective resistance, endpoint degree and edge betweenness.

## Protocol

- Freeze all structural rankings before selecting the injected edge.
- Select the edge uniformly at random after ranking freeze.
- Run independent seeded trials across path, cycle, grid and connected Erdős–Rényi graph families.
- Report Top-1 recall, Top-3 recall and mean reciprocal rank.
- For RCA, inject a known root service anomaly and a stronger unrelated decoy anomaly; compare Phase D's dependency-aware ranking with largest-anomaly-only ranking.
- Preserve the seed and raw aggregate results in a JSON artifact.

## Interpretation boundary

This is a synthetic, single-edge and single-root-cause validation harness. It is a first blind benchmark, not production validation. The current experimental SRI score is the existing equal-weight combination of normalized effective resistance and endpoint-degree sum. The harness deliberately reports comparative results without assuming SRI wins. If it does not outperform baselines, that is a valid and important result.

## Run

```bash
python -m testbed.phase_d1_blind_validation --trials 100 --seed 20261228 --output artifacts/phase_d1_blind_validation.json
pytest -q tests/test_phase_d1_blind_validation.py
```

## Next evidence requirements

Before claiming generalization, extend this protocol to multi-edge and service failures, temporal telemetry, noisy/missing metrics, common-cause faults, held-out graph generators, and real testbed fault injection with independently recorded ground truth.

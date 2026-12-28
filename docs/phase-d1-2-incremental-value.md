# Phase D.1.2 — Incremental value and held-out generator validation

## Research question
Does the existing SRI ranking add predictive information beyond effective resistance, endpoint degree, and edge betweenness?

## Frozen protocol
- Development generators: path, cycle, grid and connected Erdős–Rényi.
- Held-out generators: Watts–Strogatz, Barabási–Albert and random regular.
- No fitting or tuning occurs. The split is a generator-transfer evaluation, not a machine-learning training process.
- Methods: effective resistance, endpoint degree, existing SRI, edge betweenness, and exploratory equal-weight betweenness+SRI.
- Ground truth: global-efficiency loss after independently removing each edge.
- Metrics: Top-1/Top-3 impact recall and Spearman score-impact correlation; paired bootstrap intervals compare SRI with each baseline and fusion with betweenness.
- Scores are frozen before counterfactual impact is calculated.

## Interpretation
Positive paired differences favour the named left-hand method. An interval crossing zero is inconclusive under this protocol. Held-out results demonstrate transfer across these synthetic generators only, not real-world external validity.

SRI remains 0.5 normalized effective resistance plus 0.5 normalized endpoint-degree score. The fusion comparator is exploratory and equally weighted, not trained or optimized.

## Run
```bash
python -m testbed.phase_d1_2_incremental_value --trials-per-family 100 --seed 20261229 --bootstrap-iterations 4000 --output artifacts/phase_d1_2_incremental_value.json
pytest -q tests/test_phase_d1_2_incremental_value.py
```

## Limitations
Static synthetic unweighted graphs; single-edge removals; one impact endpoint; no cascades, temporal load, node failures, telemetry noise or production traces. Held-out graph generators do not establish production validity.

# Phase D.1.1 — Impact-grounded blind validation

## Changes from D.1

The earlier D.1 benchmark asked whether a uniformly random failed edge appeared in a structural ranking. That is a weak proxy for structural criticality. D.1.1 adds a primary counterfactual-impact endpoint: for every graph, remove each edge independently and measure the resulting loss in global efficiency. Structural scores are frozen before those removals are evaluated.

## Evaluation

- Graph families: path, cycle, 4x4 grid and connected Erdős–Rényi.
- Methods: experimental SRI, effective resistance, endpoint degree and edge betweenness.
- Primary ground truth: all edges tied for maximum global-efficiency loss after single-edge removal.
- Metrics: tie-aware Top-1 and Top-3 impact recall, expected reciprocal rank, and Spearman correlation between structural score and counterfactual impact.
- Ties: fractional top-k credit and expected reciprocal rank under uniform permutations within equal-score groups; Spearman uses midranks.
- Uncertainty: 4,000-replicate paired percentile bootstrap over the same graph/trial units. Paired SRI-minus-baseline intervals are reported for every comparator.
- RCA: retains the constructed single-root/stronger-decoy scenario, adds raw trial outcomes and paired bootstrap intervals for the top-1 accuracy difference.

## Interpretation

The bootstrap intervals quantify variation across trials sampled from these specific synthetic generators. They do not establish external validity or production performance. A CI excluding zero for a paired difference is evidence within this simulation protocol, not proof of causal or operational superiority. The SRI formula remains the existing equal-weight combination of normalized effective resistance and endpoint-degree sum; this phase does not tune or redefine it.

## Run

```bash
python -m testbed.phase_d1_blind_validation --trials 100 --seed 20261228 --bootstrap-iterations 4000 --output artifacts/phase_d1_1_validation.json
pytest -q tests/test_phase_d1_blind_validation.py
```

## Remaining research gaps

This phase still uses static synthetic graphs and single-edge counterfactuals. It does not test cascades, multi-edge or node/service failures, temporal workloads, changing topology, noisy/missing telemetry, held-out graph generators, real testbed fault injection, or production RCA. These require separate protocols and ground-truth instrumentation.

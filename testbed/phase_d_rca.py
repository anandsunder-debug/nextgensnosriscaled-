"""Metric-led, evidence-bounded root-cause ranking for Phase D."""
from __future__ import annotations
import math, statistics
from collections import defaultdict, deque

def _median(values):
    return statistics.median(values) if values else 0.0

def _robust_anomaly(values, baseline_points):
    if len(values) <= baseline_points: return 0.0, {"baseline_median": None, "incident_median": None, "mad": None}
    baseline = [float(x) for x in values[:baseline_points] if math.isfinite(float(x))]
    incident = [float(x) for x in values[baseline_points:] if math.isfinite(float(x))]
    if not baseline or not incident: return 0.0, {"baseline_median": None, "incident_median": None, "mad": None}
    center = _median(baseline); mad = _median([abs(x-center) for x in baseline])
    spread = max(1.4826 * mad, abs(center) * 0.01, 1e-9)
    delta = _median(incident) - center
    return min(abs(delta)/spread, 20.0), {"baseline_median": center, "incident_median": _median(incident), "mad": mad, "direction": "increase" if delta > 0 else "decrease"}

def _distances_to_symptom(dependencies, symptom):
    # Dependency semantics are caller -> dependency. Traverse dependencies from symptom.
    forward = defaultdict(list)
    for item in dependencies:
        caller, dependency = item.get("service"), item.get("dependency")
        if caller and dependency and caller != dependency: forward[caller].append(dependency)
    distances = {symptom: 0}; queue = deque([symptom])
    while queue:
        node = queue.popleft()
        for dep in forward[node]:
            if dep not in distances: distances[dep] = distances[node] + 1; queue.append(dep)
    return distances

def analyze(payload):
    samples, dependencies, symptom = payload.get("samples", []), payload.get("dependencies", []), payload.get("symptom_service")
    baseline_points = int(payload.get("baseline_points", 12))
    if baseline_points < 3: raise ValueError("baseline_points must be >= 3")
    if not symptom: raise ValueError("symptom_service is required")
    grouped = defaultdict(lambda: defaultdict(list))
    for row in sorted(samples, key=lambda x: float(x.get("timestamp", 0))):
        service = row.get("service")
        if not service: continue
        for metric, value in row.get("metrics", {}).items():
            try: number = float(value)
            except (TypeError, ValueError): continue
            if math.isfinite(number): grouped[service][metric].append(number)
    distances = _distances_to_symptom(dependencies, symptom); candidates = []
    for service, metrics in grouped.items():
        # The symptom endpoint is the observed effect, not an upstream root-cause candidate.
        if service == symptom:
            continue
        details, scores = {}, []
        for metric, values in metrics.items():
            score, stats = _robust_anomaly(values, baseline_points)
            details[metric] = {"robust_anomaly_score": round(score, 5), **stats}
            if score > 0: scores.append(score)
        if not scores: continue
        anomaly = max(scores); distance = distances.get(service)
        proximity = 1.0/(1.0+distance) if distance is not None else 0.0
        candidates.append({"service": service, "diagnostic_score": round(anomaly*(0.65+0.35*proximity),5),
          "max_robust_anomaly_score": round(anomaly,5), "dependency_distance_to_symptom": distance,
          "metrics": details, "evidence": ["metric shift against pre-incident robust baseline"] +
          (["dependency path reaches symptom service"] if distance is not None else ["no dependency path to symptom service observed"])})
    candidates.sort(key=lambda x: (-x["diagnostic_score"], x["service"]))
    for i, row in enumerate(candidates,1): row["rank"] = i
    return {"experiment":"phase-d-metric-root-cause-ranking","symptom_service":symptom,
      "baseline_points":baseline_points,"candidate_count":len(candidates),"ranked_candidates":candidates,
      "decision":"ranked_candidates_available" if candidates else "insufficient_metric_evidence",
      "evidence_boundary":"Metric anomaly plus dependency proximity is a diagnostic hypothesis, not causal identification. Confirm with traces, logs, change events and blinded interventions."}

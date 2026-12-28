"""Prometheus adapter for Phase D RCA (query_range metrics + dependency edges)."""
from __future__ import annotations
import argparse, json, time
from collections import defaultdict
from urllib.parse import urlencode
from urllib.request import urlopen

DEFAULT_METRICS = {
    "request_rate": "sum by (service) (rate(http_requests_total[5m]))",
    "error_rate": "sum by (service) (rate(http_requests_total{status=~\"5..\"}[5m])) / clamp_min(sum by (service) (rate(http_requests_total[5m])), 1e-9)",
    "p95_latency_seconds": "histogram_quantile(0.95, sum by (service, le) (rate(http_request_duration_seconds_bucket[5m])))",
}
DEPENDENCY_QUERY = "sum by (service, dependency) (increase(demo_dependency_calls_total[5m]))"

def _get_json(url, timeout=10):
    with urlopen(url, timeout=timeout) as response:
        payload = json.loads(response.read().decode())
    if payload.get("status") != "success": raise RuntimeError(f"Prometheus API returned {payload.get(chr(101)+chr(114)+chr(114)+chr(111)+chr(114), payload)}")
    return payload

def query_range(base_url, expression, start, end, step, timeout=10):
    params = urlencode({"query": expression, "start": start, "end": end, "step": step})
    payload = _get_json(base_url.rstrip("/") + "/api/v1/query_range?" + params, timeout)
    return payload.get("data", {}).get("result", [])

def query_instant(base_url, expression, timeout=10):
    params = urlencode({"query": expression})
    payload = _get_json(base_url.rstrip("/") + "/api/v1/query?" + params, timeout)
    return payload.get("data", {}).get("result", [])

def collect_payload(base_url, symptom_service, start, end, step="30s", baseline_points=12,
                    metric_queries=None, dependency_query=DEPENDENCY_QUERY, timeout=10):
    queries = metric_queries or DEFAULT_METRICS
    aligned = defaultdict(lambda: defaultdict(dict))
    for metric_name, expression in queries.items():
        for series in query_range(base_url, expression, start, end, step, timeout):
            service = series.get("metric", {}).get("service")
            if not service: continue
            for timestamp, value in series.get("values", []):
                try: number = float(value)
                except (TypeError, ValueError): continue
                aligned[float(timestamp)][service][metric_name] = number
    samples = []
    for timestamp in sorted(aligned):
        for service, metrics in aligned[timestamp].items():
            samples.append({"timestamp": timestamp, "service": service, "metrics": metrics})
    dependencies = []
    for series in query_instant(base_url, dependency_query, timeout):
        labels = series.get("metric", {}); caller, dependency = labels.get("service"), labels.get("dependency")
        try: calls = float(series.get("value", [None, "0"])[1])
        except (TypeError, ValueError, IndexError): continue
        if caller and dependency and caller != dependency and calls > 0:
            dependencies.append({"service": caller, "dependency": dependency, "observed_calls_in_window": calls})
    return {"samples": samples, "dependencies": dependencies, "symptom_service": symptom_service,
            "baseline_points": baseline_points, "source": {"type": "prometheus_http_api",
            "base_url": base_url.rstrip("/"), "range_start": start, "range_end": end, "step": step,
            "metric_queries": queries, "dependency_query": dependency_query,
            "note": "query_range values are sampled metric series; dependency edge weights are counter increases over the query window."}}

def main():
    p = argparse.ArgumentParser(description="Collect Prometheus telemetry and run Phase D RCA")
    p.add_argument("--prometheus-url", default="http://127.0.0.1:9090")
    p.add_argument("--symptom-service", required=True)
    p.add_argument("--start", type=float, required=True, help="Unix epoch seconds")
    p.add_argument("--end", type=float, default=None, help="Unix epoch seconds; defaults to now")
    p.add_argument("--step", default="30s")
    p.add_argument("--baseline-points", type=int, default=12)
    p.add_argument("--metrics-json", default=None, help="JSON object mapping metric names to PromQL expressions")
    p.add_argument("--dependency-query", default=DEPENDENCY_QUERY)
    p.add_argument("--output", default="artifacts/phase_d_prometheus_rca.json")
    args = p.parse_args(); end = args.end if args.end is not None else time.time()
    if end <= args.start: p.error("--end must be greater than --start")
    metric_queries = json.loads(open(args.metrics_json).read()) if args.metrics_json else DEFAULT_METRICS
    payload = collect_payload(args.prometheus_url, args.symptom_service, args.start, end, args.step,
                              args.baseline_points, metric_queries, args.dependency_query)
    from testbed.phase_d_rca import analyze
    result = analyze(payload); result["source"] = payload["source"]
    from pathlib import Path
    output = Path(args.output); output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\\n"); print(json.dumps(result, indent=2))

if __name__ == "__main__": main()

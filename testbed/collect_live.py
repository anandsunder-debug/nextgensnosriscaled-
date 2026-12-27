"""Collect live demo-service telemetry and evaluate its dependency graph."""
from __future__ import annotations
import argparse, json, time
from urllib.request import urlopen
from urllib.error import URLError
import networkx as nx
from engine.sri_engine import rank_edges

TARGETS = {"gateway": "http://127.0.0.1:8080", "catalog": "http://127.0.0.1:18001",
           "inventory": "http://127.0.0.1:18002"}
EDGES = [("gateway", "catalog"), ("gateway", "inventory")]

def scrape(url: str) -> dict:
    with urlopen(url + "/metrics", timeout=2) as response:
        text = response.read().decode()
    values = {}
    for line in text.splitlines():
        if not line or line.startswith("#") or " " not in line:
            continue
        key, value = line.rsplit(" ", 1)
        values[key] = float(value)
    return values

def collect() -> dict:
    # The current SRI ranking implementation expects integer node IDs.
    # Preserve readable service names in the output while mapping internally.
    node_ids = {name: index for index, name in enumerate(TARGETS)}
    graph = nx.Graph()
    graph.add_edges_from((node_ids[u], node_ids[v]) for u, v in EDGES)
    services = {}
    for name, url in TARGETS.items():
        try:
            metrics = scrape(url)
            services[name] = {"reachable": True, "requests_total": metrics.get(
                f'demo_requests_total{{service="{name}"}}', 0.0),
                "errors_total": metrics.get(f'demo_errors_total{{service="{name}"}}', 0.0),
                "latency_sum_seconds": metrics.get(
                f'demo_request_duration_seconds_sum{{service="{name}"}}', 0.0)}
        except Exception as exc:
            services[name] = {"reachable": False, "error": str(exc)}
    ranked = rank_edges(graph)
    return {"timestamp_unix": time.time(), "testbed": "sno-sri-live-demo",
            "topology": {"nodes": list(TARGETS), "edges": [list(e) for e in EDGES]},
            "structural": {"node_count": graph.number_of_nodes(),
                "edge_count": graph.number_of_edges(),
                "connected": nx.is_connected(graph), "edge_ranking": [{**row, "u": list(TARGETS)[row["u"]], "v": list(TARGETS)[row["v"]]} for row in ranked]},
            "services": services,
            "evidence_boundary": "Local demo-service telemetry; not production validation."}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="artifacts/live_service_snapshot.json")
    args = parser.parse_args()
    result = collect()
    import pathlib
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))

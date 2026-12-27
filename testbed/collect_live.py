from __future__ import annotations
import argparse, json, time
from urllib.parse import urlencode
from urllib.request import urlopen
import networkx as nx
from engine.sri_engine import rank_edges

PROMETHEUS = "http://127.0.0.1:9090"
TARGETS = {"gateway":"http://127.0.0.1:8080","catalog":"http://127.0.0.1:18001","inventory":"http://127.0.0.1:18002"}
EDGES = [("gateway","catalog"),("gateway","inventory")]
METRICS = {"requests_total":"demo_requests_total","errors_total":"demo_errors_total","latency_sum_seconds":"demo_request_duration_seconds_sum"}

def prometheus_query(metric, prometheus_url=PROMETHEUS):
    url = prometheus_url.rstrip("/") + "/api/v1/query?" + urlencode({"query":metric})
    with urlopen(url, timeout=4) as response: payload=json.loads(response.read().decode())
    if payload.get("status") != "success": raise RuntimeError(f"Prometheus query failed: {payload}")
    return {s.get("metric",{}).get("service"):float(s["value"][1]) for s in payload.get("data",{}).get("result",[]) if s.get("metric",{}).get("service")}

def service_health(url):
    with urlopen(url+"/health",timeout=2) as response: return response.status==200

def collect(prometheus_url=PROMETHEUS):
    names=list(TARGETS); ids={n:i for i,n in enumerate(names)}
    graph=nx.Graph(); graph.add_edges_from((ids[u],ids[v]) for u,v in EDGES)
    samples={k:prometheus_query(q,prometheus_url) for k,q in METRICS.items()}
    services={}
    for name,url in TARGETS.items():
        try: reachable=service_health(url); error=None
        except Exception as exc: reachable=False; error=str(exc)
        services[name]={"reachable":reachable,**{k:v.get(name,0.0) for k,v in samples.items()}}
        if error: services[name]["error"]=error
    ranking=[{**row,"u":names[row["u"]],"v":names[row["v"]]} for row in rank_edges(graph)]
    return {"timestamp_unix":time.time(),"testbed":"sno-sri-live-demo","telemetry_source":"Prometheus HTTP API /api/v1/query","topology":{"nodes":names,"edges":[list(e) for e in EDGES],"topology_origin":"static test-bed declaration"},"structural":{"node_count":graph.number_of_nodes(),"edge_count":graph.number_of_edges(),"connected":nx.is_connected(graph),"edge_ranking":ranking},"services":services,"evidence_boundary":"Local demo-service telemetry; not production validation."}

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--output",default="artifacts/live_service_snapshot.json"); p.add_argument("--prometheus-url",default=PROMETHEUS); a=p.parse_args()
    result=collect(a.prometheus_url)
    from pathlib import Path
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2)+"\n"); print(json.dumps(result,indent=2))

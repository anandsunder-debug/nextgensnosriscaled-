"""Phase F: quality/provenance gate for Prometheus-backed demo telemetry artifacts."""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

def validate_telemetry(topology: dict, snapshot: dict, max_skew_seconds: float = 60.0) -> dict:
    issues=[]
    topo_ts=topology.get("timestamp_unix"); snap_ts=snapshot.get("timestamp_unix")
    if not isinstance(topo_ts,(int,float)) or not isinstance(snap_ts,(int,float)):
        issues.append("missing_numeric_timestamps"); skew=None
    else:
        skew=abs(float(snap_ts)-float(topo_ts))
        if skew>max_skew_seconds: issues.append("topology_snapshot_time_skew_exceeded")
    observed=topology.get("topology",{}); snapshot_topology=snapshot.get("topology",{})
    edges=observed.get("directed_edges",[]); services=snapshot.get("services",{})
    if "prometheus" not in str(topology.get("telemetry_source","")).lower(): issues.append("topology_source_not_prometheus")
    if "prometheus" not in str(snapshot.get("telemetry_source","")).lower(): issues.append("snapshot_source_not_prometheus")
    if topology.get("comparison",{}).get("status")!="ranked": issues.append("structural_comparison_not_ranked")
    if not observed.get("projection_connected",False): issues.append("observed_dependency_projection_not_connected")
    if not edges: issues.append("no_positive_observed_dependency_edges")
    if not isinstance(services,dict) or len(services)<3:
        issues.append("fewer_than_three_service_snapshots"); services={}
    request_values=[]
    for name,row in services.items():
        for metric in ("requests_total","errors_total","latency_sum_seconds"):
            try: value=float(row[metric])
            except (KeyError,TypeError,ValueError):
                issues.append(f"missing_or_invalid_{metric}_{name}"); continue
            if not math.isfinite(value) or value<0: issues.append(f"nonfinite_or_negative_{metric}_{name}")
            if metric=="requests_total": request_values.append(value)
        if "reachable" not in row: issues.append(f"missing_health_state_{name}")
    if not request_values or max(request_values)<=0: issues.append("no_observed_request_counter_activity")
    if not isinstance(snapshot_topology.get("nodes"),list) or len(snapshot_topology["nodes"])<3:
        issues.append("snapshot_topology_has_fewer_than_three_declared_services")
    return {"experiment":"phase-f-prometheus-demo-telemetry-quality-gate","valid":not issues,"issues":issues,
        "timestamp_skew_seconds":skew,"observed_dependency_edges":len(edges),"snapshot_services":len(services),
        "topology_projection_connected":bool(observed.get("projection_connected",False)),
        "topology_source":topology.get("telemetry_source"),"snapshot_source":snapshot.get("telemetry_source"),
        "evidence_boundary":"This validates Prometheus telemetry from the isolated synthetic demo services; it is not production telemetry validation."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--topology",required=True); p.add_argument("--snapshot",required=True)
    p.add_argument("--max-skew-seconds",type=float,default=60.0)
    p.add_argument("--output",default="artifacts/phase_f_telemetry_validation.json")
    p.add_argument("--require-valid",action="store_true")
    a=p.parse_args()
    result=validate_telemetry(json.loads(Path(a.topology).read_text()),json.loads(Path(a.snapshot).read_text()),a.max_skew_seconds)
    out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    if a.require_valid and not result["valid"]: raise SystemExit("Phase F telemetry quality gate failed")
if __name__=="__main__": main()

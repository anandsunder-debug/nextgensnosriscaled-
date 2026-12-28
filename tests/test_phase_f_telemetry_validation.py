from testbed.phase_f_telemetry_validation import validate_telemetry

def _fixtures():
    topology={"timestamp_unix":1000.0,"telemetry_source":"Prometheus HTTP API","comparison":{"status":"ranked"},
        "topology":{"projection_connected":True,"directed_edges":[{"source":"a","target":"b"}]}}
    snapshot={"timestamp_unix":1001.0,"telemetry_source":"Prometheus HTTP API /api/v1/query",
        "topology":{"nodes":["gateway","catalog","inventory"]},
        "services":{name:{"requests_total":10,"errors_total":0,"latency_sum_seconds":1.2,"reachable":True}
            for name in ("gateway","catalog","inventory")}}
    return topology,snapshot

def test_valid_prometheus_demo_payload_passes():
    result=validate_telemetry(*_fixtures())
    assert result["valid"] is True and result["issues"]==[]

def test_stale_or_missing_dependency_evidence_fails_closed():
    topology,snapshot=_fixtures(); topology["topology"]["directed_edges"]=[]
    snapshot["timestamp_unix"]=1100
    result=validate_telemetry(topology,snapshot)
    assert result["valid"] is False
    assert "no_positive_observed_dependency_edges" in result["issues"]
    assert "topology_snapshot_time_skew_exceeded" in result["issues"]

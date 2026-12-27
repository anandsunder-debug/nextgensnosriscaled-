from testbed import collect_live

def test_collector_uses_prometheus_api(monkeypatch):
    calls=[]
    data={"demo_requests_total":{"gateway":12.0,"catalog":12.0,"inventory":12.0},"demo_errors_total":{"gateway":1.0},"demo_request_duration_seconds_sum":{"gateway":0.1}}
    def query(metric,url):
        calls.append((metric,url)); return data[metric]
    monkeypatch.setattr(collect_live,"prometheus_query",query)
    monkeypatch.setattr(collect_live,"service_health",lambda url:True)
    r=collect_live.collect("http://prometheus:9090")
    assert len(calls)==3 and r["telemetry_source"]=="Prometheus HTTP API /api/v1/query"
    assert r["services"]["gateway"]["requests_total"]==12.0 and r["structural"]["connected"]
def test_collector_preserves_unreachable_status(monkeypatch):
    monkeypatch.setattr(collect_live,"prometheus_query",lambda metric,url:{})
    def health(url):
        if url.endswith(":18002"): raise OSError("service unavailable")
        return True
    monkeypatch.setattr(collect_live,"service_health",health)
    r=collect_live.collect()
    assert not r["services"]["inventory"]["reachable"] and "service unavailable" in r["services"]["inventory"]["error"]

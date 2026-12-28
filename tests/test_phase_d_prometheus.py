from testbed import phase_d_rca_prometheus as adapter

class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self):
        import json
        return json.dumps(self.payload).encode()

def test_query_range_uses_prometheus_range_endpoint(monkeypatch):
    seen = {}
    def fake_open(url, timeout=10):
        seen["url"] = url
        return FakeResponse({"status":"success","data":{"result":[]}})
    monkeypatch.setattr(adapter, "urlopen", fake_open)
    assert adapter.query_range("http://prom:9090", "up", 1, 2, "5s") == []
    assert "/api/v1/query_range?" in seen["url"] and "query=up" in seen["url"]

def test_collect_aligns_metrics_and_extracts_positive_dependencies(monkeypatch):
    def fake_range(base, expression, start, end, step, timeout):
        if expression == "latency":
            return [{"metric":{"service":"db"},"values":[[1,"10"],[2,"90"]]},
                    {"metric":{"service":"api"},"values":[[1,"20"],[2,"50"]]}]
        return [{"metric":{"service":"db"},"values":[[1,"0.01"],[2,"0.1"]]}]
    def fake_instant(base, expression, timeout):
        return [{"metric":{"service":"api","dependency":"db"},"value":[2,"45"]},
                {"metric":{"service":"db","dependency":"db"},"value":[2,"9"]},
                {"metric":{"service":"api","dependency":"cache"},"value":[2,"0"]}]
    monkeypatch.setattr(adapter, "query_range", fake_range)
    monkeypatch.setattr(adapter, "query_instant", fake_instant)
    result = adapter.collect_payload("http://prom:9090","api",1,2,"1s",1,
                                     {"latency":"latency","errors":"errors"})
    assert len(result["samples"]) == 4
    first = next(x for x in result["samples"] if x["service"]=="db" and x["timestamp"]==1)
    assert first["metrics"] == {"latency":10.0,"errors":0.01}
    assert result["dependencies"] == [{"service":"api","dependency":"db","observed_calls_in_window":45.0}]

def test_prometheus_api_error_is_not_silently_ignored(monkeypatch):
    monkeypatch.setattr(adapter, "urlopen", lambda *a, **k: FakeResponse({"status":"error","error":"bad query"}))
    import pytest
    with pytest.raises(RuntimeError): adapter.query_range("http://prom", "bad", 1, 2, "1s")

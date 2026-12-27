from testbed import collect_live


def test_collect_reports_service_telemetry_and_declared_topology(monkeypatch):
    samples = {
        "gateway": {"demo_requests_total{service=\"gateway\"}": 12.0,
                    "demo_errors_total{service=\"gateway\"}": 1.0},
        "catalog": {"demo_requests_total{service=\"catalog\"}": 12.0},
        "inventory": {"demo_requests_total{service=\"inventory\"}": 12.0},
    }
    monkeypatch.setattr(collect_live, "scrape", lambda url: samples[
        "gateway" if url.endswith(":8080") else
        "catalog" if url.endswith(":18001") else "inventory"])
    result = collect_live.collect()
    assert result["structural"]["node_count"] == 3
    assert result["structural"]["edge_count"] == 2
    assert result["structural"]["connected"] is True
    assert result["services"]["gateway"]["requests_total"] == 12.0
    assert result["services"]["gateway"]["errors_total"] == 1.0
    assert len(result["structural"]["edge_ranking"]) == 2


def test_collect_records_unreachable_service(monkeypatch):
    def failing_scrape(url):
        if url.endswith(":18002"):
            raise OSError("service unavailable")
        return {}
    monkeypatch.setattr(collect_live, "scrape", failing_scrape)
    result = collect_live.collect()
    assert result["services"]["inventory"]["reachable"] is False
    assert "service unavailable" in result["services"]["inventory"]["error"]

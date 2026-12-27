from telemetry.synthetic_metrics import generate_metrics, prometheus_text


def test_synthetic_metrics_are_reproducible_except_timestamp():
    first = generate_metrics(seed=4)
    second = generate_metrics(seed=4)
    for a, b in zip(first, second):
        a.pop("timestamp")
        b.pop("timestamp")
        assert a == b


def test_prometheus_text_contains_expected_metrics():
    payload = prometheus_text(generate_metrics(service_count=2))
    assert "sno_sri_latency_ms" in payload
    assert 'service="service-01"' in payload

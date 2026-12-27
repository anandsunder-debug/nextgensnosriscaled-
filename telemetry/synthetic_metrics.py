"""Synthetic service telemetry generator; no external systems are contacted."""
from __future__ import annotations

import math
import random
import time


def generate_metrics(service_count: int = 12, seed: int = 11) -> list[dict[str, float | str]]:
    rng = random.Random(seed)
    now = time.time()
    samples = []
    for i in range(service_count):
        degraded = (i % 7 == 0)
        samples.append({
            "service": f"service-{i + 1:02d}",
            "timestamp": now,
            "request_rate": round(rng.uniform(20, 150), 2),
            "latency_ms": round(rng.uniform(180, 650) if degraded else rng.uniform(8, 120), 2),
            "error_rate": round(rng.uniform(0.03, 0.15) if degraded else rng.uniform(0.0, 0.02), 4),
            "cpu_utilization": round(rng.uniform(0.65, 0.95) if degraded else rng.uniform(0.15, 0.65), 3),
        })
    return samples


def prometheus_text(samples: list[dict]) -> str:
    lines = [
        "# HELP sno_sri_request_rate Synthetic requests per second",
        "# TYPE sno_sri_request_rate gauge",
        "# HELP sno_sri_latency_ms Synthetic service latency in milliseconds",
        "# TYPE sno_sri_latency_ms gauge",
        "# HELP sno_sri_error_rate Synthetic error ratio",
        "# TYPE sno_sri_error_rate gauge",
        "# HELP sno_sri_cpu_utilization Synthetic CPU utilization ratio",
        "# TYPE sno_sri_cpu_utilization gauge",
    ]
    for item in samples:
        label = f'service="{item["service"]}"'
        for metric in ("request_rate", "latency_ms", "error_rate", "cpu_utilization"):
            lines.append(f"sno_sri_{metric}{{{label}}} {item[metric]}")
    return "\n".join(lines) + "\n"

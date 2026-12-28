"""Tiny dependency-aware demo service with Prometheus-compatible metrics.

This application is intentionally for an isolated local research test bed.
Do not expose the test-control endpoint to an untrusted network.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from urllib.request import urlopen
import json, os, threading, time

NAME = os.getenv("SERVICE_NAME", "gateway")
PORT = int(os.getenv("PORT", "8000"))
CATALOG_URL = os.getenv("CATALOG_URL", "http://catalog:8000")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory:8000")
LOCK = threading.Lock()
REQUESTS = 0
ERRORS = 0
TOTAL_LATENCY = 0.0
FAULT_ENABLED = False
DEPENDENCY_CALLS = {"catalog": 0, "inventory": 0}
DEPENDENCY_ERRORS = {"catalog": 0, "inventory": 0}


def dependency(url, name):
    # Count every attempted dependency call, including failed calls. This
    # measures observed dependency pressure, not only successful responses.
    with LOCK:
        DEPENDENCY_CALLS[name] += 1
    try:
        with urlopen(url + "/data", timeout=1.5) as response:
            return json.loads(response.read().decode())
    except Exception:
        with LOCK:
            DEPENDENCY_ERRORS[name] += 1
        raise


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, payload, content_type="application/json"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        global REQUESTS, ERRORS, TOTAL_LATENCY
        started = time.perf_counter()
        path = urlparse(self.path).path
        status = 200
        try:
            if path == "/health":
                result = {"status": "ok", "service": NAME}
            elif path == "/data":
                if FAULT_ENABLED:
                    raise RuntimeError("controlled test-bed fault")
                result = {"service": NAME, "value": 1, "timestamp": time.time()}
            elif path == "/":
                if NAME == "gateway":
                    catalog = dependency(CATALOG_URL, "catalog")
                    inventory = dependency(INVENTORY_URL, "inventory")
                    result = {"service": NAME, "status": "ok",
                              "catalog": catalog, "inventory": inventory}
                else:
                    result = {"service": NAME, "status": "ok"}
            elif path == "/metrics":
                with LOCK:
                    requests, errors, total = REQUESTS, ERRORS, TOTAL_LATENCY
                    calls, dep_errors = dict(DEPENDENCY_CALLS), dict(DEPENDENCY_ERRORS)
                lines = [
                    "# HELP demo_requests_total Total HTTP requests handled",
                    "# TYPE demo_requests_total counter",
                    f'demo_requests_total{{service="{NAME}"}} {requests}',
                    "# HELP demo_errors_total Total failed HTTP requests",
                    "# TYPE demo_errors_total counter",
                    f'demo_errors_total{{service="{NAME}"}} {errors}',
                    "# HELP demo_request_duration_seconds_sum Cumulative request latency",
                    "# TYPE demo_request_duration_seconds_sum counter",
                    f'demo_request_duration_seconds_sum{{service="{NAME}"}} {total:.9f}',
                    "# HELP demo_dependency_calls_total Total attempted calls from a service to a dependency",
                    "# TYPE demo_dependency_calls_total counter",
                    "# HELP demo_dependency_errors_total Total failed calls from a service to a dependency",
                    "# TYPE demo_dependency_errors_total counter",
                ]
                for dep in calls:
                    lines += [
                        f'demo_dependency_calls_total{{service="{NAME}",dependency="{dep}"}} {calls[dep]}',
                        f'demo_dependency_errors_total{{service="{NAME}",dependency="{dep}"}} {dep_errors[dep]}',
                    ]
                return self.respond(200, ("\n".join(lines) + "\n").encode(),
                                   "text/plain; version=0.0.4")
            elif path == "/__test__/fault/on":
                if NAME not in ("catalog", "inventory"):
                    status, result = 400, {"error": "fault toggle only enabled on leaf services"}
                else:
                    globals()["FAULT_ENABLED"] = True
                    result = {"service": NAME, "fault_enabled": True}
            elif path == "/__test__/fault/off":
                globals()["FAULT_ENABLED"] = False
                result = {"service": NAME, "fault_enabled": False}
            else:
                status, result = 404, {"error": "not found"}
        except Exception as exc:
            status, result = 503, {"service": NAME, "error": str(exc)}
        elapsed = time.perf_counter() - started
        if path not in ("/metrics", "/health"):
            with LOCK:
                REQUESTS += 1
                TOTAL_LATENCY += elapsed
                if status >= 500:
                    ERRORS += 1
        self.respond(status, result)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()

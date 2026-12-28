# SNO–SRI Phase C: live microservices test bed

This isolated Docker Compose test bed runs three real HTTP services (gateway, catalog, inventory) plus Prometheus. The gateway calls both leaf services. Each service exposes `/health` and Prometheus text metrics at `/metrics`.

## Start (Docker Engine + Compose required)

From the repository root:

```bash
docker compose -f testbed/docker-compose.yml up -d
```

- Gateway: http://127.0.0.1:8080/
- Prometheus: http://127.0.0.1:9090/
- Metrics: http://127.0.0.1:8080/metrics

Wait for Prometheus to scrape, then query:

```promql
rate(demo_requests_total[1m])
sum by (service, dependency) (increase(demo_dependency_calls_total[1m]))
```

## Generate real traffic

```bash
for i in $(seq 1 20); do curl -s http://127.0.0.1:8080/ >/dev/null; done
sleep 7
```

The gateway increments dependency counters for every attempted call to catalog and inventory, including failed attempts. Prometheus scrapes every five seconds; allow a fresh scrape after generating traffic before querying the one-minute increase.

## Inject and recover a controlled fault

The fault endpoints are intentionally reachable only on the private Compose network. Run commands inside a one-off container attached to that network:

```bash
docker compose -f testbed/docker-compose.yml exec gateway python -c "from urllib.request import urlopen; print(urlopen('http://inventory:8000/__test__/fault/on').read().decode())"
curl -i http://127.0.0.1:8080/
docker compose -f testbed/docker-compose.yml exec gateway python -c "from urllib.request import urlopen; print(urlopen('http://inventory:8000/__test__/fault/off').read().decode())"
curl http://127.0.0.1:8080/
```

A separate hard-failure experiment can stop a service with `docker compose ... stop inventory`, then restore it with `start inventory`.

## Collect SNO–SRI snapshot

Install repository requirements and run:

```bash
python -m pip install -r requirements.txt
python testbed/collect_live.py
```

## Phase C.2.1 dynamic topology

Run while Compose and Prometheus are active:

```bash
python testbed/dynamic_topology.py --window 1m --output artifacts/phase_c2_dynamic_topology.json
```

To enforce the experimental data-sufficiency gate:

```bash
python testbed/dynamic_topology.py --window 1m --require-edges --output artifacts/phase_c2_dynamic_topology.json
```

The collector uses `sum by (service, dependency) (increase(demo_dependency_calls_total[1m]))`, preserving directed dependencies and constructing an undirected weighted projection only for the existing structural metrics. The artifact records the exact query and window. The `--require-edges` flag exits non-zero unless a connected, rankable graph is observed.

## Safety and research limits

- Bind published ports to loopback; do not expose Prometheus or the demo to the internet.
- Fault toggles are test-only controls and must never be copied into production.
- No production systems, cloud resources, credentials or paid APIs are used.
- The topology represents only instrumented calls in this small local harness.
- Current structural ranking remains descriptive and uses an undirected projection. It is not a validated failure predictor or production model.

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

Wait several seconds for Prometheus to scrape, then query:
```promql
rate(demo_requests_total[1m])
rate(demo_errors_total[1m])
```

## Generate real traffic

```bash
for i in $(seq 1 20); do curl -s http://127.0.0.1:8080/ >/dev/null; done
```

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

The collector runs from the repository root (install the repository requirements first):
```bash
python -m pip install -r requirements.txt
python testbed/collect_live.py
```

It reads live service metrics and evaluates the declared dependency graph with the existing SNO–SRI edge-ranking layer. The initial graph is deliberately small (three nodes, two directed-call relationships represented as an undirected graph for the current engine). This is an integration harness, not a validated production model.

## Safety and research limits

- Bind published ports to loopback; do not expose Prometheus or the demo to the internet.
- The fault toggles are test-only controls and must never be copied into production.
- No production systems, cloud resources, credentials or paid APIs are used.
- Initial topology is declared in this harness; dynamic service discovery and graph inference are future work.
- Current SRI engine uses an undirected graph and dense small-graph mathematics. Directed, weighted and production-scale modelling remain future research.


## Phase C.2

Run `python testbed/dynamic_topology.py --output artifacts/phase_c2_dynamic_topology.json` while the Compose testbed and Prometheus are running. This reconstructs directed dependencies from observed Prometheus counters and compares descriptive edge rankings. See [Phase C.2 methodology](../docs/phase-c2.md).

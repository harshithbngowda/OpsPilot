# Multi-Agent Evaluation Results (Live `qwen2.5:3b` + `nomic-embed-text` + Docker Lab)

Observed on 2026-12-04:

| Scenario | Routing Path | Observed Latency | Result |
| :--- | :--- | :--- | :--- |
| **A: Healthy App** | `supervisor -> observability -> rca -> composer` | `123.78s` | `HTTP 200`, `django_app` verified healthy |
| **B: Nginx 502** | `supervisor -> observability -> knowledge -> rca -> composer` | `206.47s` | `HTTP 200`, `django_app` stopped detected + `nginx-502-bad-gateway.md` cited |
| **C: DB Stop** | `supervisor -> observability -> knowledge -> rca -> composer` | `173.94s` | `HTTP 200`, `HTTP 503` detected + `django-db-connection-failure.md` cited |
| **D: Doc Only** | `supervisor -> knowledge -> rca -> composer` | `55.82s` | `HTTP 200`, Observability skipped, runbooks cited |
| **E: No Match** | `supervisor -> knowledge -> rca -> composer` | `53.36s` | `HTTP 200`, `citations: []` (zero fabricated sources) |

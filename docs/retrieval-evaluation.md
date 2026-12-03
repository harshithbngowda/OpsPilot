# RAG Retrieval Evaluation (Live `nomic-embed-text` + `pgvector`)

Evaluated on 2026-12-04 with 4 indexed runbooks (`15` chunks total) in PostgreSQL `pgvector`:

| Query | Top Hit | Section | Cosine Similarity | Threshold |
| :--- | :--- | :--- | :--- | :--- |
| "What causes Nginx to return 502 when Django is stopped?" | `nginx-502-bad-gateway.md` | `Symptoms` | `0.7344` | `0.35` |
| "How do I troubleshoot a Django database connection failure?" | `django-db-connection-failure.md` | `Runbook: Django Database Connection Failure (HTTP 503)` | `0.8627` | `0.35` |
| "How do I verify PostgreSQL availability?" | `docker-container-healthchecks.md` | `Verifying PostgreSQL Availability` | `0.8657` | `0.35` |
| "How do I configure Kubernetes Istio Envoy mTLS ingress certificates?" | *(No match — `count: 0`)* | — | `< 0.65` | `0.65` |

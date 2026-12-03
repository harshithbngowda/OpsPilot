---
trigger: always_on
---
# OpsPilot Engineering & Quality Rules

1. **No Fabricated Data**: Never return hardcoded container statuses, fake logs, fake metrics, or simulated AI diagnoses in production code paths. Surface real errors or unavailable states when a dependency (e.g., Docker, Ollama, PostgreSQL) is unreachable.
2. **Evidence Distinction**: Always separate `observations`, `hypotheses`, `confirmed_diagnosis`, `proposed_action`, `executed_action`, and `verified_outcome`.
3. **Verify Before Resolving**: Never mark an incident resolved unless a post-remediation health check succeeds.
4. **Keep Docs Synchronized**: Update `README.md`, `docs/`, and the development log (`docs/dev-log.md`) as phases are completed.

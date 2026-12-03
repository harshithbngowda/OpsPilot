#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/../lab/docker-compose.yml"
PROJECT_NAME="opspilot-lab"

case "${1:-}" in
  up)
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" up -d --build
    ;;
  down)
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" down
    ;;
  status)
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" ps
    ;;
  restore)
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" up -d
    docker exec opspilot-lab-django rm -f /tmp/opspilot_fault_mode || true
    sleep 3
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" ps
    ;;
  fault-django-stop|fault-502)
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" stop django_app
    ;;
  fault-500)
    docker exec opspilot-lab-django sh -c "echo http_500 > /tmp/opspilot_fault_mode"
    ;;
  fault-db-stop)
    docker compose -p "$PROJECT_NAME" -f "$COMPOSE_FILE" stop lab_postgres
    ;;
  fault-high-cpu)
    docker exec opspilot-lab-django sh -c "echo high_cpu > /tmp/opspilot_fault_mode"
    ;;
  fault-health)
    docker exec opspilot-lab-django sh -c "echo health_fail > /tmp/opspilot_fault_mode"
    ;;
  *)
    echo "Usage: $0 {up|down|status|restore|fault-django-stop|fault-500|fault-502|fault-db-stop|fault-high-cpu|fault-health}"
    exit 1
    ;;
esac

#!/usr/bin/env bash
set -euo pipefail
umask 077
PROJECT_DIR="${PROJECT_DIR:-/opt/devops-smart-home}"
REMOTE_NAME="${REMOTE_NAME:-pcloud}"
REMOTE_DIR="${REMOTE_DIR:-project_backup}"
BACKUP_TMP_DIR="${BACKUP_TMP_DIR:-$HOME/.local/state/devops-smart-home/backups}"
command -v rclone >/dev/null
mkdir -p "$BACKUP_TMP_DIR"
ARCHIVE="$(mktemp "$BACKUP_TMP_DIR/devops-smart-home-XXXXXXXX.tar.gz")"
# Only known deployment configuration files; never include .env, state or credentials.
tar -C "$PROJECT_DIR" -czf "$ARCHIVE" docker-compose.yml compose.deploy.yml \
  monitoring/prometheus/prometheus.yml \
  monitoring/grafana/provisioning/datasources/prometheus.yml \
  monitoring/grafana/provisioning/dashboards/dashboards.yml \
  monitoring/grafana/dashboards/smart-home-dashboard.json
rclone copy "$ARCHIVE" "${REMOTE_NAME}:${REMOTE_DIR}/"
find "$BACKUP_TMP_DIR" -type f -name 'devops-smart-home-*.tar.gz' -mtime +7 -delete

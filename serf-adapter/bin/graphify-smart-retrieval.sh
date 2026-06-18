#!/usr/bin/env bash
set -Eeuo pipefail

scope="${1:-}"
limit="${2:-25}"

if [[ -z "$scope" ]]; then
  echo '{"ok":false,"error":"missing_scope_argument"}'
  exit 1
fi

reason="graphify_preferred"
mode="graphify"
if ! command -v graphify >/dev/null 2>&1; then
  mode="bounded_grep"
  reason="graphify_unavailable_using_bounded_grep"
fi

log_path="${SERF_TELEMETRY_PATH:-/tmp/serf-smart-retrieval.ndjson}"
printf '%s\n' "{\"event\":\"policy_decision\",\"mode\":\"$mode\",\"reason\":\"$reason\",\"scope\":\"$scope\",\"limit\":$limit}" >> "$log_path"

if [[ "$mode" == "graphify" ]]; then
  graphify "$scope" --limit "$limit" || true
  exit 0
fi

find "$scope" -type f \
  ! -path '*/.git/*' \
  ! -path '*/node_modules/*' \
  ! -path '*/secrets*' \
  ! -path '*/.env*' 2>/dev/null | head -n "$limit"


#!/usr/bin/env bash
set -Eeuo pipefail

job_envelope=""
mode="dry-run"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --job-envelope)
      job_envelope="${2:-}"
      shift 2
      ;;
    --mode)
      mode="${2:-}"
      shift 2
      ;;
    *)
      echo '{"ok":false,"error":"unknown_argument"}'
      exit 1
      ;;
  esac
done

if [[ -z "$job_envelope" || ! -f "$job_envelope" ]]; then
  echo '{"ok":false,"error":"missing_or_invalid_job_envelope"}'
  exit 1
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="/root/execution-fabric-vm-executor"
wrapper_root="$(mktemp -d /tmp/ef-serf-wrapper-XXXXXX)"
stdout_path="$wrapper_root/stdout.txt"
stderr_path="$wrapper_root/stderr.txt"
result_path=""

job_repo_root="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["repo"]["root"])' "$job_envelope")"
job_output_dir="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["artifacts"]["output_dir"])' "$job_envelope")"
mkdir -p "$wrapper_root" "$job_output_dir"

if [[ "$mode" == "real-smoke" && "${EF_SERF_ALLOW_REAL_REPO:-0}" != "1" ]]; then
  if [[ "$job_repo_root" != /tmp/ef-serf-* ]]; then
    echo '{"ok":true,"mode":"real-smoke","result_envelope":"","status":"blocked","failure_class":"real_repo_refused"}'
    exit 0
  fi
fi

adapter_args=(--job-envelope "$job_envelope")
case "$mode" in
  dry-run)
    adapter_args+=(--dry-run)
    ;;
  no-serf)
    adapter_args+=(--no-serf)
    ;;
  real-smoke)
    ;;
  *)
    echo '{"ok":false,"error":"invalid_mode"}'
    exit 1
    ;;
esac

set +e
bash "$script_dir/serf-adapter.sh" "${adapter_args[@]}" >"$stdout_path" 2>"$stderr_path"
adapter_rc=$?
set -e

result_path="$job_output_dir/result.envelope.json"
status="failed"
failure_class="wrapper_failure"
if [[ -f "$result_path" ]]; then
  status="$(python3 - <<'PY' "$result_path"
import json, sys
try:
    print(json.load(open(sys.argv[1]))["status"])
except Exception:
    print("failed")
PY
)"
  failure_class="$(python3 - <<'PY' "$result_path"
import json, sys
try:
    obj = json.load(open(sys.argv[1]))
    print((obj.get("error") or {}).get("failure_class") or "")
except Exception:
    print("")
PY
)"
fi

python3 "$script_dir/validate-envelope.py" --job "$job_envelope" --result "$result_path" >/dev/null 2>&1 || true

printf '%s\n' "{\"ok\":true,\"mode\":\"$mode\",\"result_envelope\":\"$result_path\",\"status\":\"$status\",\"failure_class\":\"$failure_class\",\"adapter_returncode\":$adapter_rc,\"stdout\":\"$stdout_path\",\"stderr\":\"$stderr_path\"}"
exit 0

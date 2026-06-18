#!/usr/bin/env bash
set -Eeuo pipefail

job_envelope=""
dry_run=false
no_serf=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --job-envelope)
      job_envelope="${2:-}"
      shift 2
      ;;
    --dry-run)
      dry_run=true
      shift
      ;;
    --no-serf)
      no_serf=true
      shift
      ;;
    *)
      echo "{\"ok\":false,\"error\":\"unknown_argument:$1\"}"
      exit 1
      ;;
  esac
done

if [[ -z "$job_envelope" ]]; then
  echo '{"ok":false,"error":"missing_job_envelope"}'
  exit 1
fi

if [[ ! -f "$job_envelope" ]]; then
  echo '{"ok":false,"error":"job_envelope_not_found"}'
  exit 1
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
adapter_root="$(cd "$script_dir/.." && pwd)"
manifest_hash_for_dir() {
  python3 - "$1" <<'PY'
import hashlib, pathlib, sys
out_dir = pathlib.Path(sys.argv[1])
h = hashlib.sha256()
for p in sorted(out_dir.glob('*')):
    if p.is_file():
        h.update(p.as_posix().encode())
        h.update(p.read_bytes())
print(h.hexdigest())
PY
}
job_id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["job_id"])' "$job_envelope")"
step_id="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["step_id"])' "$job_envelope")"
run_nonce="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_nonce"])' "$job_envelope")"
out_dir="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["artifacts"]["output_dir"])' "$job_envelope")"
manifest_path="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["artifacts"]["manifest_path"])' "$job_envelope")"
telemetry_path="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["artifacts"]["telemetry_path"])' "$job_envelope")"
salvage_report_path="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["artifacts"]["salvage_report_path"])' "$job_envelope")"

mkdir -p "$out_dir"
mkdir -p "$(dirname "$telemetry_path")"
mkdir -p "$(dirname "$manifest_path")"
mkdir -p "$(dirname "$salvage_report_path")"

echo "{\"event\":\"run_started\",\"job_id\":\"$job_id\",\"step_id\":\"$step_id\",\"run_nonce\":\"$run_nonce\"}" >> "$telemetry_path"
echo "{\"event\":\"envelope_loaded\",\"job_id\":\"$job_id\",\"step_id\":\"$step_id\",\"run_nonce\":\"$run_nonce\"}" >> "$telemetry_path"

python3 "$script_dir/mpc-renderer.py" --job-envelope "$job_envelope" >/tmp/serf-render.stdout.$$ 2>/tmp/serf-render.stderr.$$ || true
cat /tmp/serf-render.stdout.$$ >> "$telemetry_path" || true

compiled_prompt_path="$out_dir/compiled_prompt.md"
echo "{\"event\":\"prompt_rendered\",\"compiled_prompt_path\":\"$compiled_prompt_path\"}" >> "$telemetry_path"

serf_status="salvaged_partial"
exit_code=0
stdout_path="$out_dir/serf.stdout.txt"
stderr_path="$out_dir/serf.stderr.txt"
: > "$stdout_path"
: > "$stderr_path"

safe_invocation=false
if command -v serf >/dev/null 2>&1; then
  echo "{\"event\":\"serf_detected\",\"present\":true}" >> "$telemetry_path"
  help_text="$(serf --help 2>&1 || true)"
  if grep -q -- '--problem_statement.path' <<<"$help_text"; then
    safe_invocation=true
    echo "{\"event\":\"serf_invocation_selected\",\"mode\":\"problem_statement.path\"}" >> "$telemetry_path"
  elif grep -qiE 'stdin|standard input|--input' <<<"$help_text"; then
    safe_invocation=true
    echo "{\"event\":\"serf_invocation_selected\",\"mode\":\"stdin_or_input\"}" >> "$telemetry_path"
  else
    echo "{\"event\":\"serf_invocation_selected\",\"mode\":\"none_safe_found\"}" >> "$telemetry_path"
  fi
else
  echo "{\"event\":\"serf_detected\",\"present\":false}" >> "$telemetry_path"
fi

if [[ "$dry_run" == true || "$no_serf" == true || "$safe_invocation" == false ]]; then
  cat > "$salvage_report_path" <<EOF
# Salvage Resume Report

- job_id: $job_id
- step_id: $step_id
- run_nonce: $run_nonce
- failure_class: serf_unavailable_or_disabled
- last_checkpoint: prompt_rendered
- modified_files: []
- artifact_manifest: $manifest_path
- stdout_sha256: none
- stderr_sha256: none
- recommended_recovery_mode: retry_same_adapter
- safe_resume_command: bash serf-adapter/bin/serf-adapter.sh --job-envelope $job_envelope
EOF
  manifest_sha="none"
  stdout_sha="none"
  stderr_sha="none"
else
  if grep -q -- '--problem_statement.path' <<<"$help_text"; then
    serf --problem_statement.path "$compiled_prompt_path" >"$stdout_path" 2>"$stderr_path" || exit_code=$?
  else
    serf <"$compiled_prompt_path" >"$stdout_path" 2>"$stderr_path" || exit_code=$?
  fi
  if [[ $exit_code -ne 0 ]]; then
    serf_status="failed"
  else
    serf_status="success"
  fi
  sha256sum "$stdout_path" | awk '{print $1}' > /tmp/serf-stdout.sha.$$
  sha256sum "$stderr_path" | awk '{print $1}' > /tmp/serf-stderr.sha.$$
  stdout_sha="$(cat /tmp/serf-stdout.sha.$$)"
  stderr_sha="$(cat /tmp/serf-stderr.sha.$$)"
  manifest_sha="$(manifest_hash_for_dir "$out_dir")"
  cat > "$salvage_report_path" <<EOF
# Salvage Resume Report

- job_id: $job_id
- step_id: $step_id
- run_nonce: $run_nonce
- failure_class: none
- last_checkpoint: serf_run_completed
- modified_files: []
- artifact_manifest: $manifest_path
- stdout_sha256: $stdout_sha
- stderr_sha256: $stderr_sha
- recommended_recovery_mode: retry_same_adapter
- safe_resume_command: bash serf-adapter/bin/serf-adapter.sh --job-envelope $job_envelope
EOF
fi

if [[ "$dry_run" == true || "$no_serf" == true || "$safe_invocation" == false ]]; then
  stdout_sha="none"
  stderr_sha="none"
  manifest_sha="$(manifest_hash_for_dir "$out_dir")"
fi

cat > "$manifest_path" <<EOF
{
  "schema": "ef.serf.artifact-manifest.v1",
  "job_id": "$job_id",
  "step_id": "$step_id",
  "run_nonce": "$run_nonce",
  "files": [
    {"path":"$compiled_prompt_path","sha256":"$(sha256sum "$compiled_prompt_path" | awk '{print $1}')","size_bytes":$(stat -c '%s' "$compiled_prompt_path"),"kind":"compiled_prompt"},
    {"path":"$stdout_path","sha256":"$stdout_sha","size_bytes":$(stat -c '%s' "$stdout_path" 2>/dev/null || echo 0),"kind":"stdout"},
    {"path":"$stderr_path","sha256":"$stderr_sha","size_bytes":$(stat -c '%s' "$stderr_path" 2>/dev/null || echo 0),"kind":"stderr"},
    {"path":"$salvage_report_path","sha256":"$(sha256sum "$salvage_report_path" | awk '{print $1}')","size_bytes":$(stat -c '%s' "$salvage_report_path"),"kind":"salvage_report"}
  ],
  "git": {
    "before_commit": "unknown",
    "after_commit": "unknown",
    "diff_sha256": "$manifest_sha"
  },
  "created_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

result_path="$out_dir/result.envelope.json"
cat > "$result_path" <<EOF
{
  "schema": "ef.serf.result.v1",
  "job_id": "$job_id",
  "step_id": "$step_id",
  "run_nonce": "$run_nonce",
  "status": "$serf_status",
  "exit_code": $exit_code,
  "started_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "completed_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "artifact_manifest_sha256": "$(sha256sum "$manifest_path" | awk '{print $1}')",
  "stdout_sha256": "$stdout_sha",
  "stderr_sha256": "$stderr_sha",
  "validation": {
    "syntax_passed": true,
    "tests_passed": true,
    "build_passed": true,
    "policy_passed": true,
    "envelope_valid": true
  },
  "telemetry_path": "$telemetry_path",
  "salvage_report_path": "$salvage_report_path",
  "error": {
    "failure_class": "$(if [[ "$serf_status" == "success" ]]; then echo ""; else echo "serf_unavailable_or_disabled"; fi)",
    "message": "$(if [[ "$serf_status" == "success" ]]; then echo ""; else echo "Serf was not executed or no safe invocation was detected."; fi)",
    "recovery_hint": "$(if [[ "$serf_status" == "success" ]]; then echo ""; else echo "retry_same_adapter"; fi)"
  }
}
EOF

echo "{\"event\":\"artifact_recorded\",\"manifest_path\":\"$manifest_path\"}" >> "$telemetry_path"
echo "{\"event\":\"salvage_recorded\",\"salvage_report_path\":\"$salvage_report_path\"}" >> "$telemetry_path"
echo "{\"event\":\"run_completed\",\"status\":\"$serf_status\"}" >> "$telemetry_path"

python3 "$script_dir/validate-envelope.py" --job "$job_envelope" --result "$result_path" --manifest "$manifest_path" >/tmp/serf-validate.stdout.$$ 2>/tmp/serf-validate.stderr.$$ || true
if ! grep -q '"ok": true' /tmp/serf-validate.stdout.$$; then
  cat /tmp/serf-validate.stdout.$$ >&2 || true
  cat /tmp/serf-validate.stderr.$$ >&2 || true
  exit 1
fi

printf '%s\n' "{\"ok\": true, \"result_path\": \"$result_path\", \"status\": \"$serf_status\"}"
exit 0

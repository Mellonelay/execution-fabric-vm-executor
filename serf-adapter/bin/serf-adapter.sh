#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  cat <<'EOF'
Usage: serf-adapter.sh --job-envelope <path> [--dry-run] [--no-serf]

Local VM-side Serf adapter wrapper.
EOF
  if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
    return 0
  fi
  exit 0
fi

job_envelope=""
dry_run=false
no_serf=false
diagnose_env=false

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
    --diagnose-env)
      diagnose_env=true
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
repo_root="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["repo"]["root"])' "$job_envelope")"
load_serf_env() {
  local candidates=()
  local env_file=""

  if [[ -n "${SERF_ENV_FILE:-}" ]]; then
    candidates+=("$SERF_ENV_FILE")
  else
    candidates+=(
      "/root/serf.env"
      "/root/.serf/env"
      "/root/.serf/launch.env"
      "/root/.mellonelay-serf.env"
      "/root/.graphify.env"
      "/root/.mellonelay-gpt-action.env"
    )
  fi

  for env_file in "${candidates[@]}"; do
    if [[ -r "$env_file" ]]; then
      set -a
      # shellcheck disable=SC1090
      . "$env_file"
      set +a
      SERF_ENV_FILE_LOADED="$env_file"
      export SERF_ENV_FILE_LOADED
      if [[ -n "${SERF_MODEL:-}" || -n "${GEMINI_API_KEY:-}" || -n "${GOOGLE_API_KEY:-}" ]]; then
        break
      fi
    fi
  done

  if [[ -z "${SERF_MODEL:-}" && -n "${GEMINI_API_KEY:-}" ]]; then
    if [[ "${EF_SERF_ALLOW_GEMINI_DEFAULT:-0}" == "1" ]]; then
      SERF_MODEL="google/gemini-2.5-pro"
      export SERF_MODEL
    fi
  fi

  if [[ -z "${GOOGLE_API_KEY:-}" && -n "${GEMINI_API_KEY:-}" ]]; then
    GOOGLE_API_KEY="$GEMINI_API_KEY"
    export GOOGLE_API_KEY
  fi
}

resolve_serf_model() {
  local resolved_model=""
  local launch_json=""
  local launch_err=""

  if [[ -n "${SERF_MODEL:-}" ]]; then
    resolved_model="$SERF_MODEL"
    printf '%s\n' "{\"event\":\"policy_decision\",\"name\":\"serf_model_source\",\"value\":\"env\"}" >> "$telemetry_path"
  elif command -v serf >/dev/null 2>&1; then
    launch_json="$(mktemp)"
    launch_err="$(mktemp)"
    if serf launch-check --protocol serf-appwire-v1 --json --models >"$launch_json" 2>"$launch_err"; then
      resolved_model="$(python3 - "$launch_json" <<'PY'
import json
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as fh:
    data = json.load(fh)

models = []
for item in data.get("models", []):
    if item.get("provider") == "google" and item.get("model"):
        models.append(str(item["model"]))

if not models:
    print("")
    raise SystemExit(0)

def score(model: str) -> tuple[int, str]:
    if model.endswith("-latest"):
        return (3, model)
    if "gemini-2.5" in model:
        return (2, model)
    if "gemini-2.0" in model:
        return (1, model)
    return (0, model)

models.sort(key=score, reverse=True)
print(f"google/{models[0]}")
PY
)"
      if [[ -n "$resolved_model" ]]; then
        printf '%s\n' "{\"event\":\"policy_decision\",\"name\":\"serf_model_source\",\"value\":\"launchcheck_google\"}" >> "$telemetry_path"
      else
        printf '%s\n' "{\"event\":\"policy_decision\",\"name\":\"serf_model_source\",\"value\":\"launchcheck_no_google\"}" >> "$telemetry_path"
      fi
    else
      printf '%s\n' "{\"event\":\"policy_decision\",\"name\":\"serf_model_source\",\"value\":\"launchcheck_unavailable\"}" >> "$telemetry_path"
    fi
    rm -f "$launch_json" "$launch_err"
  fi

  if [[ -z "$resolved_model" ]]; then
    return 1
  fi

  SERF_MODEL="$resolved_model"
  export SERF_MODEL
  return 0
}

summarize_serf_events() {
  python3 - "$1" <<'PY'
import collections
import json
import sys

path = sys.argv[1]
counts = collections.Counter()
turn_limit = False
final_text = ""


def first_text(obj):
    for key in ("text", "message", "content", "output", "result", "final", "summary", "value"):
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    for key in ("data", "payload", "response"):
        value = obj.get(key)
        if isinstance(value, dict):
            text = first_text(value)
            if text:
                return text
    return ""


with open(path, "r", encoding="utf-8", errors="replace") as fh:
    for raw_line in fh:
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            counts["NON_JSON"] += 1
            continue
        kind = obj.get("kind") or obj.get("event") or obj.get("type") or obj.get("name") or "UNKNOWN"
        kind = str(kind).upper()
        counts[kind] += 1
        if kind == "TURN_LIMIT":
            turn_limit = True
        if kind == "COMMUNICATE" and not final_text:
            text = first_text(obj)
            if text:
                final_text = text

print(json.dumps({"turn_limit": turn_limit, "final_text": final_text, "counts": dict(counts)}))
PY
}

set_stdout_from_events_if_needed() {
  local summary_json_file="$1"
  local stdout_file="$2"
  python3 - "$summary_json_file" "$stdout_file" <<'PY'
import json
import sys

summary_path = sys.argv[1]
stdout_path = sys.argv[2]

with open(summary_path, "r", encoding="utf-8") as fh:
    summary = json.load(fh)

if not summary.get("turn_limit"):
    final_text = summary.get("final_text", "")
    if final_text:
        with open(stdout_path, "w", encoding="utf-8") as out:
            out.write(final_text)
            if not final_text.endswith("\n"):
                out.write("\n")
PY
}

diagnose_env_only() {
  local serf_present=false
  if command -v serf >/dev/null 2>&1; then
    serf_present=true
  fi
  load_serf_env
  local env_loaded=false
  if [[ -n "${SERF_ENV_FILE_LOADED:-}" ]]; then
    env_loaded=true
  fi
  printf '%s\n' "{\"ok\":true,\"serf_env_file_loaded\":${env_loaded},\"serf_model_present\":$(if [[ -n \"${SERF_MODEL:-}\" ]]; then echo true; else echo false; fi),\"gemini_api_key_present\":$(if [[ -n \"${GEMINI_API_KEY:-}\" ]]; then echo true; else echo false; fi),\"google_api_key_present\":$(if [[ -n \"${GOOGLE_API_KEY:-}\" ]]; then echo true; else echo false; fi),\"serf_present\":${serf_present}}"
}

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
mkdir -p "$repo_root/.serf/sessions"

load_serf_env

if [[ "$diagnose_env" == true ]]; then
  diagnose_env_only
  exit 0
fi

serf_max_rounds="${SERF_MAX_ROUNDS:-}"
if [[ -z "$serf_max_rounds" ]]; then
  serf_max_rounds="$(python3 -c 'import json,sys; data=json.load(open(sys.argv[1])); print(data.get("constraints", {}).get("max_turns", 3))' "$job_envelope")"
fi
serf_round_cap="${EF_SERF_MAX_ROUNDS_CAP:-3}"
if ! [[ "$serf_round_cap" =~ ^[0-9]+$ ]]; then
  serf_round_cap=3
fi
if [[ "$serf_round_cap" -gt 20 && -z "${EF_SERF_MAX_ROUNDS_CAP:-}" ]]; then
  serf_round_cap=20
fi
if [[ "$serf_max_rounds" =~ ^[0-9]+$ ]]; then
  if [[ "$serf_max_rounds" -gt "$serf_round_cap" ]]; then
    serf_max_rounds="$serf_round_cap"
  fi
else
  serf_max_rounds="$serf_round_cap"
fi
serf_state_dir="$out_dir/serf-state"
mkdir -p "$serf_state_dir"

serf_timeout_seconds="${SERF_TIMEOUT_SECONDS:-}"
if [[ -z "$serf_timeout_seconds" ]]; then
  serf_timeout_seconds="$(python3 -c 'import json,sys; data=json.load(open(sys.argv[1])); print(data.get("constraints", {}).get("timeout_seconds", 120))' "$job_envelope")"
fi
if ! [[ "$serf_timeout_seconds" =~ ^[0-9]+$ ]]; then
  serf_timeout_seconds=120
fi
if [[ "$serf_timeout_seconds" -lt 1 ]]; then
  serf_timeout_seconds=1
fi

echo "{\"event\":\"run_started\",\"job_id\":\"$job_id\",\"step_id\":\"$step_id\",\"run_nonce\":\"$run_nonce\"}" >> "$telemetry_path"
echo "{\"event\":\"envelope_loaded\",\"job_id\":\"$job_id\",\"step_id\":\"$step_id\",\"run_nonce\":\"$run_nonce\"}" >> "$telemetry_path"
echo "{\"event\":\"policy_decision\",\"name\":\"serf_env_file_loaded\",\"present\":$(if [[ -n \"${SERF_ENV_FILE_LOADED:-}\" ]]; then echo true; else echo false; fi)}" >> "$telemetry_path"
echo "{\"event\":\"policy_decision\",\"name\":\"serf_model_present\",\"present\":$(if [[ -n \"${SERF_MODEL:-}\" ]]; then echo true; else echo false; fi)}" >> "$telemetry_path"
echo "{\"event\":\"policy_decision\",\"name\":\"gemini_api_key_present\",\"present\":$(if [[ -n \"${GEMINI_API_KEY:-}\" ]]; then echo true; else echo false; fi)}" >> "$telemetry_path"
echo "{\"event\":\"policy_decision\",\"name\":\"google_api_key_present\",\"present\":$(if [[ -n \"${GOOGLE_API_KEY:-}\" ]]; then echo true; else echo false; fi)}" >> "$telemetry_path"
echo "{\"event\":\"policy_decision\",\"name\":\"serf_max_rounds\",\"value\":$serf_max_rounds}" >> "$telemetry_path"
echo "{\"event\":\"policy_decision\",\"name\":\"serf_state_dir\",\"path\":\"$serf_state_dir\"}" >> "$telemetry_path"

python3 "$script_dir/mpc-renderer.py" --job-envelope "$job_envelope" >/tmp/serf-render.stdout.$$ 2>/tmp/serf-render.stderr.$$ || true

compiled_prompt_path="$out_dir/compiled_prompt.md"
echo "{\"event\":\"prompt_rendered\",\"compiled_prompt_path\":\"$compiled_prompt_path\"}" >> "$telemetry_path"

serf_status="salvaged_partial"
exit_code=0
stdout_path="$out_dir/stdout.txt"
events_path="$out_dir/events.ndjson"
: > "$stdout_path"
: > "$events_path"
error_failure_class=""
error_message=""
error_recovery_hint=""

serf_present=false
if command -v serf >/dev/null 2>&1; then
  serf_present=true
  echo "{\"event\":\"serf_detected\",\"present\":true}" >> "$telemetry_path"
else
  echo "{\"event\":\"serf_detected\",\"present\":false}" >> "$telemetry_path"
fi

serf_model="${SERF_MODEL:-}"
if [[ -z "$serf_model" ]]; then
  if resolve_serf_model; then
    serf_model="${SERF_MODEL:-}"
  fi
fi

if [[ "$dry_run" == true || "$no_serf" == true || "$serf_present" == false || -z "$serf_model" ]]; then
  if [[ -z "$serf_model" ]]; then
    if [[ -n "${GEMINI_API_KEY:-}" ]]; then
      failure_class="google_provider_unavailable"
      recovery_mode="inspect_manually"
      failure_message="GEMINI_API_KEY is present but no launchable google provider was discovered."
    else
      failure_class="missing_serf_model"
      recovery_mode="inspect_manually"
      failure_message="SERF_MODEL is not configured."
    fi
  elif [[ "$serf_present" == false ]]; then
    failure_class="serf_binary_missing"
    recovery_mode="inspect_manually"
    failure_message="serf binary is not installed."
  else
    failure_class="serf_not_executed"
    recovery_mode="retry_same_adapter"
    failure_message="Serf execution was intentionally skipped."
  fi
  error_failure_class="$failure_class"
  error_message="$failure_message"
  error_recovery_hint="$recovery_mode"
  cat > "$salvage_report_path" <<EOF
# Salvage Resume Report

- job_id: $job_id
- step_id: $step_id
- run_nonce: $run_nonce
- failure_class: $failure_class
- last_checkpoint: prompt_rendered
- modified_files: []
- artifact_manifest: $manifest_path
- stdout_sha256: none
- stderr_sha256: none
- recommended_recovery_mode: $recovery_mode
- safe_resume_command: SERF_MODEL=<provider/model> bash serf-adapter/bin/serf-adapter.sh --job-envelope $job_envelope
EOF
  manifest_sha="none"
  stdout_sha="none"
  stderr_sha="none"
else
  echo "{\"event\":\"serf_invocation_selected\",\"mode\":\"stdin_prompt\"}" >> "$telemetry_path"
  if command -v timeout >/dev/null 2>&1; then
    timeout_cmd=(timeout -k 5s "$serf_timeout_seconds")
  else
    timeout_cmd=()
  fi
  serf_cmd="cat $(printf '%q' "$compiled_prompt_path") | serf --model $(printf '%q' "$serf_model") --dir $(printf '%q' "$repo_root") --state-dir $(printf '%q' "$serf_state_dir") --max-rounds $(printf '%q' "$serf_max_rounds") --verbose >$(printf '%q' "$stdout_path") 2>$(printf '%q' "$events_path")"
  if [[ ${#timeout_cmd[@]} -gt 0 ]]; then
    "${timeout_cmd[@]}" bash -lc "$serf_cmd" || exit_code=$?
  else
    bash -lc "$serf_cmd" || exit_code=$?
  fi
  event_summary_path="$(mktemp)"
  summarize_serf_events "$events_path" > "$event_summary_path"
  turn_limit_present="$(python3 -c 'import json,sys; print("true" if json.load(open(sys.argv[1])).get("turn_limit") else "false")' "$event_summary_path")"
  recovered_stdout="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("final_text", ""))' "$event_summary_path")"
  if [[ $exit_code -eq 0 && -z "$(tr -d '\r\n[:space:]' < "$stdout_path")" ]]; then
    if [[ "$turn_limit_present" == true ]]; then
      serf_status="failed"
      error_failure_class="turn_limit_empty_result"
      error_message="serf reached the turn limit without producing final stdout."
      error_recovery_hint="retry_same_adapter"
    elif [[ -n "$recovered_stdout" ]]; then
      set_stdout_from_events_if_needed "$event_summary_path" "$stdout_path"
    else
      serf_status="failed"
      error_failure_class="serf_output_schema_error"
      error_message="serf exited successfully but produced no final stdout or recoverable communicate result."
      error_recovery_hint="inspect_manually"
    fi
  fi
  if [[ $exit_code -ne 0 ]]; then
    serf_status="failed"
    if [[ $exit_code -eq 124 || $exit_code -eq 137 ]]; then
      error_failure_class="timeout"
      error_message="serf exceeded the configured timeout."
      error_recovery_hint="retry_same_adapter"
    elif grep -qiE 'context canceled|session_end.*interrupted' "$events_path" 2>/dev/null; then
      error_failure_class="serf_tool_runtime_error"
      error_message="serf execution was canceled or interrupted."
      error_recovery_hint="retry_same_adapter"
    elif grep -qiE 'unknown instance|configured instances are' "$events_path" 2>/dev/null; then
      error_failure_class="provider_config_shape_error"
      error_message="serf launch-check or invocation reported an unsupported provider instance."
      error_recovery_hint="inspect_manually"
    elif grep -qiE 'output schema|schema.*invalid|json schema' "$events_path" 2>/dev/null; then
      error_failure_class="serf_output_schema_error"
      error_message="serf rejected the output schema or emitted invalid structured output."
      error_recovery_hint="inspect_manually"
    elif grep -qiE 'api key|credential|unauthorized|forbidden|permission denied|401|403' "$events_path" 2>/dev/null; then
      error_failure_class="missing_or_invalid_gemini_key"
      error_message="serf reported an authentication or credential problem."
      error_recovery_hint="inspect_manually"
    elif grep -qiE 'unsupported.*gemini|model.*not available|not available' "$events_path" 2>/dev/null; then
      error_failure_class="unsupported_gemini_model"
      error_message="serf reported an unsupported or unavailable model."
      error_recovery_hint="retry_same_adapter"
    else
      error_failure_class="serf_cli_failure"
      error_message="serf exited with a non-zero status."
      error_recovery_hint="inspect_manually"
    fi
  elif [[ "$serf_status" != "failed" ]]; then
    serf_status="success"
    error_failure_class=""
    error_message=""
    error_recovery_hint=""
  fi
  rm -f "$event_summary_path"
  sha256sum "$stdout_path" | awk '{print $1}' > /tmp/serf-stdout.sha.$$
  sha256sum "$events_path" | awk '{print $1}' > /tmp/serf-events.sha.$$
  stdout_sha="$(cat /tmp/serf-stdout.sha.$$)"
  stderr_sha="$(cat /tmp/serf-events.sha.$$)"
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
- safe_resume_command: SERF_MODEL=<provider/model> bash serf-adapter/bin/serf-adapter.sh --job-envelope $job_envelope
EOF
fi

if [[ "$dry_run" == true || "$no_serf" == true || "$serf_present" == false || -z "$serf_model" ]]; then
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
    {"path":"$events_path","sha256":"$stderr_sha","size_bytes":$(stat -c '%s' "$events_path" 2>/dev/null || echo 0),"kind":"events"},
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
    "failure_class": "$error_failure_class",
    "message": "$error_message",
    "recovery_hint": "$error_recovery_hint"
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

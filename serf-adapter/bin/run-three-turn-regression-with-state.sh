#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="/root/execution-fabric-vm-executor"
BASE_SCRIPT="$ROOT/serf-adapter/bin/run-three-turn-regression-via-router.sh"
DRY_RUN="${SERF_SHADOW_DRY_RUN:-0}"
STATE_DIR="${SERF_STATE_DIR:-}"
AUDIT_DIR="${EXECUTION_AUDIT_DIR:-}"

cd "$ROOT"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run|--state-smoke)
      DRY_RUN=1
      shift
      ;;
    --state-dir)
      STATE_DIR="${2:-}"
      shift 2
      ;;
    --audit-dir)
      AUDIT_DIR="${2:-}"
      shift 2
      ;;
    --help|-h)
      cat <<'EOF'
Usage: run-three-turn-regression-with-state.sh [--dry-run|--state-smoke] [--state-dir PATH] [--audit-dir PATH]

Shadow wrapper for the three-turn regression flow.
Dry-run/state-smoke mode validates Serf state and audit writes without calling the live vmRouter flow.
EOF
      exit 0
      ;;
    *)
      echo "unknown_argument:$1" >&2
      exit 2
      ;;
  esac
done

if [[ "$DRY_RUN" != "1" && -z "$STATE_DIR" && -z "$AUDIT_DIR" ]]; then
  exec "$BASE_SCRIPT"
fi

if [[ -z "$STATE_DIR" ]]; then
  STATE_DIR="$(mktemp -d "${TMPDIR:-/tmp}/serf-state-XXXXXX")"
fi
if [[ -z "$AUDIT_DIR" ]]; then
  AUDIT_DIR="$STATE_DIR/audit"
fi

mkdir -p "$STATE_DIR" "$AUDIT_DIR"
export SERF_STATE_DIR="$STATE_DIR"
export EXECUTION_AUDIT_DIR="$AUDIT_DIR"

if [[ "$DRY_RUN" == "1" ]]; then
  python3 - "$STATE_DIR" "$AUDIT_DIR" <<'PY'
import json
import sys
from pathlib import Path

from execution_audit.writer import read_events
from serf_service.state_store import add_step, create_workflow, load_workflow, mark_step_terminal

state_dir = sys.argv[1]
audit_dir = sys.argv[2]

workflow = create_workflow(
    state_dir,
    workflow_type="regression-shadow-dry-run",
    audit_dir=audit_dir,
)
workflow_id = workflow["workflow_id"]

add_step(state_dir, workflow_id, step_id="dry-run-validation", name="dry-run validation", required=True)
add_step(state_dir, workflow_id, step_id="vm-backed-execution", name="vm-backed execution", required=True)
mark_step_terminal(
    state_dir,
    workflow_id,
    "dry-run-validation",
    audit_dir=audit_dir,
    vm_job_id=None,
    state="completed",
    returncode=0,
    stdout_summary="dry-run validation ok",
    stderr_summary="",
)

loaded = load_workflow(state_dir, workflow_id)
events = read_events(state_dir=state_dir, audit_dir=audit_dir)

validation_step = next(step for step in loaded["steps"] if step["step_id"] == "dry-run-validation")
vm_step = next(step for step in loaded["steps"] if step["step_id"] == "vm-backed-execution")

checks = {
    "workflow_created": bool(workflow_id),
    "workflow_loaded": loaded["workflow_id"] == workflow_id,
    "audit_written": len(events) >= 2,
    "validation_completed": validation_step["state"] == "completed",
    "vm_step_not_completed": vm_step["state"] != "completed",
    "vm_step_pending": vm_step["state"] == "pending",
    "no_live_router": True,
}

report = {
    "ok": all(checks.values()),
    "mode": "dry-run",
    "state_dir": state_dir,
    "audit_dir": audit_dir,
    "workflow_id": workflow_id,
    "workflow_status": loaded["status"],
    "validation_step_state": validation_step["state"],
    "vm_step_state": vm_step["state"],
    "checks": checks,
}

print(json.dumps(report, indent=2, sort_keys=True))
if not report["ok"]:
    raise SystemExit(1)
PY
  exit 0
fi

: "${EXECUTION_FABRIC_TOKEN:?EXECUTION_FABRIC_TOKEN missing}"

workflow_id="$(
  python3 - <<'PY'
from serf_service.state_store import create_workflow
import os

workflow = create_workflow(
    os.environ["SERF_STATE_DIR"],
    workflow_type="regression",
    audit_dir=os.environ.get("EXECUTION_AUDIT_DIR"),
)
print(workflow["workflow_id"])
PY
)"

export WORKFLOW_ID="$workflow_id"

output=""
status=0
set +e
output="$("$BASE_SCRIPT" 2>&1)"
status=$?
set -e
printf '%s\n' "$output"

runner_job_id="$(awk -F= '/^runner_job_id=/{print $2}' <<<"$output" | tail -n1)"
serf_job_id="$(awk -F= '/^serf_job_id=/{print $2}' <<<"$output" | tail -n1)"
result_path="$(awk -F= '/^result=/{print $2}' <<<"$output" | tail -n1)"
report_path="$(awk -F= '/^report=/{print $2}' <<<"$output" | tail -n1)"
export RUNNER_JOB_ID="$runner_job_id"
export SERF_JOB_ID="$serf_job_id"
export RESULT_PATH="$result_path"
export REPORT_PATH="$report_path"

python3 - <<'PY'
import json
import os
from pathlib import Path

from serf_service.state_store import add_step, attach_vm_job, mark_step_terminal, update_workflow_status

state_dir = os.environ["SERF_STATE_DIR"]
audit_dir = os.environ.get("EXECUTION_AUDIT_DIR")
workflow_id = os.environ["WORKFLOW_ID"]
runner_job_id = os.environ.get("RUNNER_JOB_ID", "")
serf_job_id = os.environ.get("SERF_JOB_ID", "")
result_path = os.environ.get("RESULT_PATH", "")
report_path = os.environ.get("REPORT_PATH", "")

workflow = add_step(state_dir, workflow_id, step_id="runner", name="workspace materialization")
workflow = attach_vm_job(state_dir, workflow_id, "runner", runner_job_id or "unknown", audit_dir=audit_dir)
workflow = mark_step_terminal(
    state_dir,
    workflow_id,
    "runner",
    audit_dir=audit_dir,
    vm_job_id=runner_job_id or "unknown",
    state="completed" if runner_job_id else "failed",
    returncode=0 if runner_job_id else 1,
    stdout_summary="runner completed",
    stderr_summary="",
)

if result_path and Path(result_path).exists():
    result = json.loads(Path(result_path).read_text())
    step_state = "completed" if result.get("status") == "completed" and result.get("exit_code") == 0 else "failed"
else:
    result = {}
    step_state = "failed"

workflow = add_step(state_dir, workflow_id, step_id="serf", name="serf regression")
workflow = attach_vm_job(state_dir, workflow_id, "serf", serf_job_id or "unknown", audit_dir=audit_dir)
workflow = mark_step_terminal(
    state_dir,
    workflow_id,
    "serf",
    audit_dir=audit_dir,
    vm_job_id=serf_job_id or "unknown",
    state=step_state,
    returncode=int(result.get("exit_code", 1)) if result else 1,
    stdout_summary=(result.get("stdout", "")[:200] if result else ""),
    stderr_summary=(result.get("stderr", "")[:200] if result else ""),
)

if report_path and Path(report_path).exists() and json.loads(Path(report_path).read_text()).get("passed"):
    update_workflow_status(state_dir, workflow_id, "completed")
PY

exit "$status"

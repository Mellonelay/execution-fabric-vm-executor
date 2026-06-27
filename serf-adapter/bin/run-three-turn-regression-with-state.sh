#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="/root/execution-fabric-vm-executor"
BASE_SCRIPT="$ROOT/serf-adapter/bin/run-three-turn-regression-via-router.sh"

if [[ -z "${SERF_STATE_DIR:-}" && -z "${EXECUTION_AUDIT_DIR:-}" ]]; then
  exec "$BASE_SCRIPT"
fi

state_dir="${SERF_STATE_DIR:-${TMPDIR:-/tmp}/serf-state}"
audit_dir="${EXECUTION_AUDIT_DIR:-$state_dir/audit}"
mkdir -p "$state_dir" "$audit_dir"

workflow_id="$(
  python3 - <<'PY'
from serf_service.state_store import create_workflow
import os
workflow = create_workflow(os.environ["SERF_STATE_DIR"], workflow_type="regression")
print(workflow["workflow_id"])
PY
)"

export SERF_STATE_DIR="$state_dir"
export EXECUTION_AUDIT_DIR="$audit_dir"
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
workflow_id = os.environ["WORKFLOW_ID"]
runner_job_id = os.environ.get("RUNNER_JOB_ID", "")
serf_job_id = os.environ.get("SERF_JOB_ID", "")
result_path = os.environ.get("RESULT_PATH", "")
report_path = os.environ.get("REPORT_PATH", "")

workflow = add_step(state_dir, workflow_id, step_id="runner", name="workspace materialization")
workflow = attach_vm_job(state_dir, workflow_id, "runner", runner_job_id or "unknown")
workflow = mark_step_terminal(
    state_dir,
    workflow_id,
    "runner",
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
workflow = attach_vm_job(state_dir, workflow_id, "serf", serf_job_id or "unknown")
workflow = mark_step_terminal(
    state_dir,
    workflow_id,
    "serf",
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

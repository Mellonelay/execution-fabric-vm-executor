from __future__ import annotations

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .audit import append_audit_event


TERMINAL_STATUSES = {"completed", "failed", "timeout", "cancelled"}


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _root_state_dir(state_dir: str | None = None) -> Path:
    if state_dir:
        return Path(state_dir)
    env_dir = os.environ.get("SERF_STATE_DIR")
    if env_dir:
        return Path(env_dir)
    default = Path("/var/lib/serf/workflows")
    if default.parent.exists() and os.access(default.parent, os.W_OK):
        return default
    raise RuntimeError("SERF_STATE_DIR is required when /var/lib/serf/workflows is not writable")


def init_state_dir(state_dir: str | None = None) -> Path:
    root = _root_state_dir(state_dir)
    (root / "workflows").mkdir(parents=True, exist_ok=True)
    (root / "audit").mkdir(parents=True, exist_ok=True)
    return root


def _workflow_dir(state_dir: str | None = None) -> Path:
    return init_state_dir(state_dir) / "workflows"


def _workflow_path(state_dir: str | None, workflow_id: str) -> Path:
    return _workflow_dir(state_dir) / f"{workflow_id}.json"


def _write_atomic(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=path.name, dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp_path, path)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        except OSError:
            pass


def _load_workflow_data(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _save_workflow(state_dir: str | None, workflow: dict[str, Any]) -> dict[str, Any]:
    _write_atomic(_workflow_path(state_dir, workflow["workflow_id"]), workflow)
    return workflow


def create_workflow(
    state_dir: str | None,
    *,
    workflow_type: str,
    vm_id: str = "primary",
    audit_dir: str | None = None,
) -> dict[str, Any]:
    if vm_id != "primary":
        raise ValueError("vm_id must be primary")
    workflow = {
        "workflow_id": str(uuid.uuid4()),
        "workflow_type": workflow_type,
        "status": "running",
        "vm_id": vm_id,
        "created_at": _timestamp(),
        "updated_at": _timestamp(),
        "steps": [],
    }
    saved = _save_workflow(state_dir, workflow)
    append_audit_event(
        state_dir,
        audit_dir=audit_dir,
        event_type="serf.workflow.started",
        source="serf_service",
        trace_id=saved["workflow_id"],
        actor="serf",
        payload={"workflow_id": saved["workflow_id"], "workflow_type": workflow_type, "vm_id": vm_id},
    )
    return saved


def load_workflow(state_dir: str | None, workflow_id: str) -> dict[str, Any]:
    return _load_workflow_data(_workflow_path(state_dir, workflow_id))


def list_workflows(state_dir: str | None) -> list[dict[str, Any]]:
    workflows = []
    for path in sorted(_workflow_dir(state_dir).glob("*.json")):
        workflows.append(_load_workflow_data(path))
    return workflows


def update_workflow_status(state_dir: str | None, workflow_id: str, status: str) -> dict[str, Any]:
    workflow = load_workflow(state_dir, workflow_id)
    workflow["status"] = status
    workflow["updated_at"] = _timestamp()
    return _save_workflow(state_dir, workflow)


def add_step(state_dir: str | None, workflow_id: str, *, step_id: str, name: str, vm_id: str = "primary", required: bool = True) -> dict[str, Any]:
    if vm_id != "primary":
        raise ValueError("vm_id must be primary")
    workflow = load_workflow(state_dir, workflow_id)
    step = {
        "step_id": step_id,
        "name": name,
        "state": "pending",
        "required": required,
        "vm_id": vm_id,
        "vm_job_id": None,
        "result": {},
    }
    workflow.setdefault("steps", []).append(step)
    workflow["updated_at"] = _timestamp()
    return _save_workflow(state_dir, workflow)


def attach_vm_job(
    state_dir: str | None,
    workflow_id: str,
    step_id: str,
    vm_job_id: str,
    *,
    audit_dir: str | None = None,
) -> dict[str, Any]:
    workflow = load_workflow(state_dir, workflow_id)
    for step in workflow.get("steps", []):
        if step.get("step_id") == step_id:
            step["vm_job_id"] = vm_job_id
            step["state"] = "attached"
            step["attached_at"] = _timestamp()
            break
    workflow["updated_at"] = _timestamp()
    _save_workflow(state_dir, workflow)
    append_audit_event(
        state_dir,
        audit_dir=audit_dir,
        event_type="serf.step.attached_job",
        source="serf_service",
        trace_id=workflow_id,
        actor="serf",
        payload={"workflow_id": workflow_id, "step_id": step_id, "vm_job_id": vm_job_id, "vm_id": "primary"},
    )
    return workflow


def _apply_terminal_state(step: dict[str, Any], *, state: str, returncode: int | None, stdout_summary: str, stderr_summary: str, vm_job_id: str | None) -> str:
    if state == "completed" and returncode == 0:
        step_state = "completed"
    elif state == "completed":
        step_state = "failed"
    elif state in TERMINAL_STATUSES:
        step_state = state
    else:
        step_state = "failed"
    step["state"] = step_state
    step["result"] = {
        "state": state,
        "returncode": returncode,
        "stdout_summary": stdout_summary,
        "stderr_summary": stderr_summary,
        "vm_job_id": vm_job_id,
    }
    step["completed_at"] = _timestamp()
    return step_state


def mark_step_terminal(
    state_dir: str | None,
    workflow_id: str,
    step_id: str,
    *,
    audit_dir: str | None = None,
    vm_job_id: str | None,
    state: str,
    returncode: int | None,
    stdout_summary: str,
    stderr_summary: str,
) -> dict[str, Any]:
    workflow = load_workflow(state_dir, workflow_id)
    new_state = None
    for step in workflow.get("steps", []):
        if step.get("step_id") == step_id:
            new_state = _apply_terminal_state(step, state=state, returncode=returncode, stdout_summary=stdout_summary, stderr_summary=stderr_summary, vm_job_id=vm_job_id)
            break
    if new_state is None:
        raise KeyError(f"missing step: {step_id}")

    required_steps = [step for step in workflow.get("steps", []) if step.get("required", True)]
    if all(step.get("state") == "completed" for step in required_steps):
        workflow["status"] = "completed"
    elif any(step.get("state") in {"failed", "timeout", "cancelled"} for step in required_steps):
        workflow["status"] = next(step.get("state") for step in required_steps if step.get("state") in {"failed", "timeout", "cancelled"})
    else:
        workflow["status"] = "running"
    workflow["updated_at"] = _timestamp()
    _save_workflow(state_dir, workflow)

    append_audit_event(
        state_dir,
        audit_dir=audit_dir,
        event_type=f"serf.step.{new_state}",
        source="serf_service",
        trace_id=workflow_id,
        actor="serf",
        payload={
            "workflow_id": workflow_id,
            "step_id": step_id,
            "vm_job_id": vm_job_id,
            "state": new_state,
            "returncode": returncode,
            "stdout_summary": stdout_summary,
            "stderr_summary": stderr_summary,
            "vm_id": "primary",
        },
    )
    return workflow


def append_audit_event(
    state_dir: str | None,
    *,
    audit_dir: str | None = None,
    event_type: str,
    source: str,
    trace_id: str,
    actor: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    from .audit import append_audit_event as _append

    return _append(state_dir, audit_dir=audit_dir, event_type=event_type, source=source, trace_id=trace_id, actor=actor, payload=payload)

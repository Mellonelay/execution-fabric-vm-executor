from __future__ import annotations

from typing import Any

from .state_store import list_workflows, load_workflow


def find_orphans(state_dir: str, vm_ledger_jobs: list[Any]) -> list[dict[str, Any]]:
    ledger_ids = set()
    for item in vm_ledger_jobs:
        if isinstance(item, dict):
            job_id = item.get("job_id") or item.get("id")
        else:
            job_id = item
        if job_id:
            ledger_ids.add(str(job_id))

    orphans: list[dict[str, Any]] = []
    for workflow in list_workflows(state_dir):
        loaded = load_workflow(state_dir, workflow["workflow_id"])
        for step in loaded.get("steps", []):
            vm_job_id = step.get("vm_job_id")
            if vm_job_id and vm_job_id not in ledger_ids and step.get("state") in {"pending", "attached", "running"}:
                orphans.append(
                    {
                        "workflow_id": loaded["workflow_id"],
                        "step_id": step["step_id"],
                        "vm_job_id": vm_job_id,
                        "state": step.get("state"),
                    }
                )
    return orphans


def recover_incomplete_workflows(state_dir: str) -> list[dict[str, Any]]:
    return [workflow for workflow in list_workflows(state_dir) if workflow.get("status") not in {"completed", "failed", "timeout", "cancelled"}]

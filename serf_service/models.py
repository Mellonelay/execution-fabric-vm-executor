from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class WorkflowStep:
    step_id: str
    name: str
    state: str = "pending"
    required: bool = True
    vm_id: str = "primary"
    vm_job_id: str | None = None
    result: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowRecord:
    workflow_id: str
    workflow_type: str
    status: str = "running"
    vm_id: str = "primary"
    steps: list[WorkflowStep] = field(default_factory=list)

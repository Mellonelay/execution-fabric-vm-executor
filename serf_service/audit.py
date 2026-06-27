from __future__ import annotations

from typing import Any

from execution_audit.events import create_event
from execution_audit.writer import append_event


def append_audit_event(state_dir: str, *, event_type: str, source: str, trace_id: str, actor: str, payload: dict[str, Any]) -> dict[str, Any]:
    event = create_event(type=event_type, source=source, trace_id=trace_id, actor=actor, payload=payload)
    return append_event(event, audit_dir=None if not state_dir else f"{state_dir}/audit")

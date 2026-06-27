from __future__ import annotations

from typing import Any

from execution_audit.events import create_event
from execution_audit.writer import append_event, resolve_audit_dir


def append_audit_event(
    state_dir: str | None = None,
    *,
    audit_dir: str | None = None,
    event_type: str,
    source: str,
    trace_id: str,
    actor: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    event = create_event(type=event_type, source=source, trace_id=trace_id, actor=actor, payload=payload)
    resolved_audit_dir = resolve_audit_dir(state_dir=state_dir, audit_dir=audit_dir)
    return append_event(event, audit_dir=resolved_audit_dir.as_posix())

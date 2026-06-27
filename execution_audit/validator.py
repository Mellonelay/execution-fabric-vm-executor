from __future__ import annotations

from collections import defaultdict
from typing import Any


REQUIRED_FIELDS = {
    "event_id",
    "schema_version",
    "timestamp",
    "type",
    "source",
    "trace_id",
    "actor",
    "vm_id",
    "event_hash",
    "payload_hash",
}


def validate_event_schema(event: dict[str, Any]) -> dict[str, Any]:
    missing = sorted(field for field in REQUIRED_FIELDS if field not in event)
    if missing:
        return {"ok": False, "error": f"missing required fields: {', '.join(missing)}"}
    if event.get("vm_id") not in (None, "primary"):
        return {"ok": False, "error": "vm_id must be primary"}
    return {"ok": True}


def validate_trace_consistency(events: list[dict[str, Any]], strict: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    started = defaultdict(int)
    terminal = defaultdict(int)

    for event in events:
        event_type = str(event.get("type", ""))
        if event_type == "vm.execution.started":
            started[str(event.get("trace_id", ""))] += 1
        if event_type in {"vm.execution.completed", "vm.execution.failed", "vm.execution.timeout", "vm.execution.cancelled"}:
            terminal[str(event.get("trace_id", ""))] += 1
        if event_type == "repo.write.completed":
            payload = event.get("payload") or {}
            if not isinstance(payload, dict) or ("diff_hash" not in payload and "commit_sha" not in payload):
                errors.append("repo.write.completed requires diff_hash or commit_sha")

        schema_result = validate_event_schema(event)
        if not schema_result["ok"]:
            errors.append(schema_result["error"])

    if strict:
        for trace_id, count in started.items():
            if count and not terminal.get(trace_id):
                errors.append(f"trace {trace_id} is missing a terminal vm.execution event")

    return {"ok": not errors, "error": "; ".join(errors) if errors else None, "errors": errors}

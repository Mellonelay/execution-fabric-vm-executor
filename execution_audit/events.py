from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
from collections.abc import Mapping
from typing import Any

from .redaction import redact_payload


SCHEMA_VERSION = "1.0"


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def hash_payload(payload: Any) -> str:
    blob = _canonical_json(payload).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _base_event(
    *,
    type: str,
    source: str,
    trace_id: str,
    actor: str,
    payload: Any = None,
    vm_id: str = "primary",
    redaction_level: str = "standard",
    previous_event_hash: str | None = None,
    **extra: Any,
) -> dict[str, Any]:
    if vm_id != "primary":
        raise ValueError("vm_id must be primary")
    redacted_payload = redact_payload(payload if payload is not None else {})
    event = {
        "event_id": str(uuid.uuid4()),
        "schema_version": SCHEMA_VERSION,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "type": type,
        "source": source,
        "trace_id": trace_id,
        "actor": actor,
        "vm_id": vm_id,
        "redaction_level": redaction_level,
        "payload": redacted_payload,
        "payload_hash": hash_payload(redacted_payload),
        "previous_event_hash": previous_event_hash,
        **extra,
    }
    event["event_hash"] = hash_payload({k: v for k, v in event.items() if k != "event_hash"})
    return event


def create_event(
    *,
    type: str,
    source: str,
    trace_id: str,
    actor: str,
    payload: Any = None,
    vm_id: str = "primary",
    redaction_level: str = "standard",
    previous_event_hash: str | None = None,
    **extra: Any,
) -> dict[str, Any]:
    return _base_event(
        type=type,
        source=source,
        trace_id=trace_id,
        actor=actor,
        payload=payload,
        vm_id=vm_id,
        redaction_level=redaction_level,
        previous_event_hash=previous_event_hash,
        **extra,
    )


def _matches(value: Any, trace_id: str) -> bool:
    return isinstance(value, Mapping) and str(value.get("trace_id", "")) == trace_id


def get_trace(trace_id: str, audit_dir: str | None = None) -> list[dict[str, Any]]:
    from .writer import read_events

    return [event for event in read_events(audit_dir=audit_dir) if _matches(event, trace_id)]


def list_traces(audit_dir: str | None = None) -> list[str]:
    from .writer import read_events

    seen: list[str] = []
    for event in read_events(audit_dir=audit_dir):
        trace = str(event.get("trace_id", ""))
        if trace and trace not in seen:
            seen.append(trace)
    return seen


def summarize_trace(trace_id: str, audit_dir: str | None = None) -> dict[str, Any]:
    events = get_trace(trace_id, audit_dir=audit_dir)
    return {
        "trace_id": trace_id,
        "count": len(events),
        "types": [event.get("type") for event in events],
        "last_event_hash": events[-1]["event_hash"] if events else None,
    }

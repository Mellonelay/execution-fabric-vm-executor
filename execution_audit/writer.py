from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


AUDIT_FILENAME = "events.jsonl"


def resolve_audit_dir(state_dir: str | None = None, audit_dir: str | None = None) -> Path:
    if audit_dir:
        return Path(audit_dir)
    env_dir = os.environ.get("EXECUTION_AUDIT_DIR")
    if env_dir:
        return Path(env_dir)
    serf_state = os.environ.get("SERF_STATE_DIR")
    if serf_state:
        return Path(serf_state) / "audit"
    if state_dir:
        return Path(state_dir) / "audit"
    raise RuntimeError("EXECUTION_AUDIT_DIR or SERF_STATE_DIR is required to resolve the audit directory")


def _audit_file(state_dir: str | None = None, audit_dir: str | None = None) -> Path:
    resolved = resolve_audit_dir(state_dir=state_dir, audit_dir=audit_dir)
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved / AUDIT_FILENAME


def _last_event_hash(path: Path) -> str | None:
    if not path.exists():
        return None
    last = None
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            last = json.loads(line)
    if isinstance(last, dict):
        return last.get("event_hash")
    return None


def append_event(event: dict[str, Any], audit_dir: str | None = None, state_dir: str | None = None) -> dict[str, Any]:
    path = _audit_file(state_dir=state_dir, audit_dir=audit_dir)
    from .events import hash_payload

    stored = dict(event)
    previous_hash = stored.get("previous_event_hash")
    if not previous_hash:
        previous_hash = _last_event_hash(path)
    stored["previous_event_hash"] = previous_hash
    stored["event_hash"] = hash_payload({k: v for k, v in stored.items() if k != "event_hash"})
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(stored, sort_keys=True, ensure_ascii=False) + "\n")
    return stored


def read_events(audit_dir: str | None = None, state_dir: str | None = None) -> list[dict[str, Any]]:
    path = _audit_file(state_dir=state_dir, audit_dir=audit_dir)
    if not path.exists():
        return []
    events: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events

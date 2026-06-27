from __future__ import annotations

import argparse
import json
import sys

from .events import create_event, get_trace, list_traces, summarize_trace
from .validator import validate_trace_consistency
from .writer import append_event, read_events


def _json_dumps(value: object) -> str:
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False)


def _load_payload(text: str | None) -> object:
    if not text:
        return {}
    return json.loads(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="execution_audit")
    sub = parser.add_subparsers(dest="command", required=True)

    append = sub.add_parser("append", help="Append an audit event")
    append.add_argument("--type", required=True)
    append.add_argument("--source", required=True)
    append.add_argument("--trace-id", required=True)
    append.add_argument("--actor", default="codex")
    append.add_argument("--payload-json", default="{}")
    append.add_argument("--audit-dir", default=None)

    listing = sub.add_parser("list", help="List traces")
    listing.add_argument("--audit-dir", default=None)

    trace = sub.add_parser("trace", help="Show a trace")
    trace.add_argument("--trace-id", required=True)
    trace.add_argument("--audit-dir", default=None)

    validate = sub.add_parser("validate", help="Validate the audit log")
    validate.add_argument("--audit-dir", default=None)

    args = parser.parse_args(argv)

    if args.command == "append":
        event = create_event(
            type=args.type,
            source=args.source,
            trace_id=args.trace_id,
            actor=args.actor,
            payload=_load_payload(args.payload_json),
        )
        stored = append_event(event, audit_dir=args.audit_dir)
        print(_json_dumps(stored))
        return 0

    if args.command == "list":
        print(_json_dumps({"ok": True, "traces": list_traces(audit_dir=args.audit_dir)}))
        return 0

    if args.command == "trace":
        print(_json_dumps({"ok": True, "events": get_trace(args.trace_id, audit_dir=args.audit_dir), "summary": summarize_trace(args.trace_id, audit_dir=args.audit_dir)}))
        return 0

    if args.command == "validate":
        events = read_events(audit_dir=args.audit_dir)
        result = validate_trace_consistency(events, strict=True)
        print(_json_dumps(result))
        return 0 if result["ok"] else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())

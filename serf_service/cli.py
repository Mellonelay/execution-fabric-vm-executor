from __future__ import annotations

import argparse
import json
import time
import sys
from pathlib import Path

from .recovery import find_orphans, recover_incomplete_workflows
from .state_store import (
    add_step,
    attach_vm_job,
    create_workflow,
    init_state_dir,
    list_workflows,
    load_workflow,
    mark_step_terminal,
    update_workflow_status,
)


def _dump(value: object) -> None:
    print(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="serf_service")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Initialize the Serf state directory")
    init.add_argument("--state-dir", default=None)

    create = sub.add_parser("create-workflow", help="Create a workflow")
    create.add_argument("--workflow-type", required=True)
    create.add_argument("--state-dir", default=None)

    status = sub.add_parser("status", help="Show a workflow")
    status.add_argument("--workflow-id", required=True)
    status.add_argument("--state-dir", default=None)

    listing = sub.add_parser("list", help="List workflows")
    listing.add_argument("--state-dir", default=None)

    recover = sub.add_parser("recover", help="Recover incomplete workflows")
    recover.add_argument("--state-dir", default=None)

    serve = sub.add_parser("serve", help="Run a lightweight Serf state recovery loop")
    serve.add_argument("--state-dir", default=None)
    serve.add_argument("--interval-seconds", type=float, default=15.0)

    orphans = sub.add_parser("detect-orphans", help="Detect orphan workflows")
    orphans.add_argument("--state-dir", default=None)
    orphans.add_argument("--ledger-json", required=True)

    args = parser.parse_args(argv)

    if args.command == "init":
        root = init_state_dir(args.state_dir)
        _dump({"ok": True, "state_dir": str(root)})
        return 0
    if args.command == "create-workflow":
        workflow = create_workflow(args.state_dir, workflow_type=args.workflow_type)
        _dump({"ok": True, "workflow": workflow})
        return 0
    if args.command == "status":
        _dump({"ok": True, "workflow": load_workflow(args.state_dir, args.workflow_id)})
        return 0
    if args.command == "list":
        _dump({"ok": True, "workflows": list_workflows(args.state_dir)})
        return 0
    if args.command == "recover":
        _dump({"ok": True, "recovered": recover_incomplete_workflows(args.state_dir)})
        return 0
    if args.command == "serve":
        init_state_dir(args.state_dir)
        try:
            while True:
                recover_incomplete_workflows(args.state_dir)
                time.sleep(args.interval_seconds)
        except KeyboardInterrupt:
            return 0
    if args.command == "detect-orphans":
        with open(args.ledger_json, "r", encoding="utf-8") as handle:
            ledger = json.load(handle)
        _dump({"ok": True, "orphans": find_orphans(args.state_dir, ledger)})
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

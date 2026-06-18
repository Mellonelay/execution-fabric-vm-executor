#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate_job(job: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    required = ["schema", "job_id", "step_id", "run_nonce", "task", "constraints", "artifacts"]
    for key in required:
        if key not in job:
            errors.append(f"job missing required key: {key}")
    if job.get("schema") != "ef.serf.job.envelope.v1":
        errors.append("job schema mismatch")
    return errors


def validate_result(result: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    required = ["schema", "job_id", "step_id", "run_nonce", "status", "exit_code"]
    for key in required:
        if key not in result:
            errors.append(f"result missing required key: {key}")
    if result.get("schema") != "ef.serf.result.v1":
        errors.append("result schema mismatch")
    if result.get("status") not in {
        "success",
        "failed",
        "timeout",
        "policy_blocked",
        "format_exhausted",
        "cost_exhausted",
        "salvaged_partial",
        "forfeit",
    }:
        errors.append("result status invalid")
    return errors


def validate_manifest(manifest: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    required = ["schema", "job_id", "step_id", "run_nonce", "files", "git", "created_at"]
    for key in required:
        if key not in manifest:
            errors.append(f"manifest missing required key: {key}")
    if manifest.get("schema") != "ef.serf.artifact-manifest.v1":
        errors.append("manifest schema mismatch")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Serf envelope artifacts.")
    parser.add_argument("--job", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--manifest", required=False)
    args = parser.parse_args()

    errors: List[str] = []
    job = load_json(Path(args.job))
    result = load_json(Path(args.result))

    errors.extend(validate_job(job))
    errors.extend(validate_result(result))

    if job.get("run_nonce") != result.get("run_nonce"):
        errors.append("run_nonce mismatch between job and result")
    if job.get("job_id") != result.get("job_id"):
        errors.append("job_id mismatch between job and result")
    if job.get("step_id") != result.get("step_id"):
        errors.append("step_id mismatch between job and result")

    if args.manifest:
        manifest = load_json(Path(args.manifest))
        errors.extend(validate_manifest(manifest))
        if manifest.get("run_nonce") != job.get("run_nonce"):
            errors.append("run_nonce mismatch between job and manifest")
        if manifest.get("job_id") != job.get("job_id"):
            errors.append("job_id mismatch between job and manifest")
        if manifest.get("step_id") != job.get("step_id"):
            errors.append("step_id mismatch between job and manifest")

    if errors:
        print(json.dumps({"ok": False, "errors": errors}, indent=None))
        return 1

    print(json.dumps({"ok": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


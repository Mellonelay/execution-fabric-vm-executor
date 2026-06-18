#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def simple_render(template_text: str, values: Dict[str, str]) -> str:
    rendered = template_text
    for key, value in values.items():
        rendered = rendered.replace("{{ " + key + " }}", value)
        rendered = rendered.replace("{{" + key + "}}", value)
    return rendered


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the Serf MPC prompt deterministically.")
    parser.add_argument("--job-envelope", required=True)
    parser.add_argument("--template", required=False)
    args = parser.parse_args()

    job_path = Path(args.job_envelope).resolve()
    job = load_json(job_path)

    template_path = Path(args.template).resolve() if args.template else Path(__file__).resolve().parent.parent / "templates" / "serf_prompt.md.j2"
    template_text = template_path.read_text(encoding="utf-8")

    out_dir = Path(job["artifacts"]["output_dir"]).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    compiled_prompt_path = out_dir / "compiled_prompt.md"

    values = {
        "active_stack_context": "Execution Fabric OS -> Serf adapter foundation -> VM executor local-only",
        "task_objective": job["task"]["objective"],
        "repository_boundary": json.dumps(job.get("repo", {}), indent=2, sort_keys=True),
        "execution_constraints": json.dumps(job.get("constraints", {}), indent=2, sort_keys=True),
        "validation_protocol": json.dumps(job.get("validation", {}), indent=2, sort_keys=True),
        "tdad_checklist": "1. Validate envelope\n2. Render prompt\n3. Run adapter dry run\n4. Produce result envelope\n5. Validate result",
        "aware_policy_summary": "Local-only execution, no deploy, no secrets, no Worker routing changes.",
        "graphify_retrieval_policy": "Prefer graphify retrieval; allow bounded grep fallback with reason and scope logging.",
        "completion_envelope_requirements": "Nonce-bound result envelope, artifact manifest, telemetry path, and salvage report path.",
        "escalation_conditions": "Schema mismatch, nonce mismatch, unsafe Serf invocation, or missing artifacts.",
    }

    try:
        from jinja2 import Template  # type: ignore

        rendered = Template(template_text).render(**values)
    except Exception:
        rendered = simple_render(template_text, values)

    compiled_prompt_path.write_text(rendered, encoding="utf-8")
    print(json.dumps({"ok": True, "compiled_prompt_path": str(compiled_prompt_path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


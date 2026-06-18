# Serf Adapter Foundation

This directory contains the VM-side Serf adapter foundation for the Execution Fabric stack.

## Scope

- This is a local VM executor package.
- It is **not** active Worker routing.
- It does **not** change `/agent/create`.
- It prepares the VM executor to later support `serf_exec`.

## Current execution path

Until a future approved integration exists, the active path remains:

`/router/vm -> /vm/jobs/create -> shell_exec`

Serf lives behind the VM executor and adapter boundary, not inside the Worker router.

## Real Serf CLI contract

- Build with `make build`.
- Run as `serf --model <provider/model> [flags] <prompt>`.
- Prompt input may be passed as arguments or piped via stdin.
- Use `--dir <path>` for the working directory hint.
- Use `--verbose` to emit NDJSON telemetry to stderr.
- stdout is final result text only.
- Sessions auto-save under `.serf/sessions/`.
- `SERF_MODEL` may supply the default `provider/model`.
- `--output-schema` accepts inline JSON only, not a file path.

## Deprecated wrapper-era assumptions

These are not native Serf facts and must not be treated as such unless the local environment proves them:

- `--problem_statement.path`
- `.traj`
- `.forge/resume.md`
- `SWE_AGENT_SUBMISSION`
- built-in bash `-n` enforcement
- hard grep denial

## Package contents

- `bin/` contains the adapter wrapper, prompt renderer, envelope validator, and graphify retrieval hook.
- `schemas/` defines the job, result, and artifact-manifest contracts.
- `templates/` contains the compiled prompt template.
- `verification/` contains TDAD verification artifacts and a smoke test.
- `policies/` contains the AWARE guardrail policy.
- `telemetry/` defines append-only sidechain telemetry rules.
- `recovery/` defines salvage and resume reporting.
- `examples/` contains validated sample envelopes and results.
- `reports/` contains a materialization report for local review.

## Non-goals

- Do not deploy from this package.
- Do not modify Worker runtime routing.
- Do not add `serf_exec` to the Worker yet.
- Do not collapse research, workflow, VM, ops, graph, or skill paths under `/agent/create`.
- Do not execute raw shell commands from the renderer.
- Do not treat deprecated wrapper assumptions as Serf-native features.

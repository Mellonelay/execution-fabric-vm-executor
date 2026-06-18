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


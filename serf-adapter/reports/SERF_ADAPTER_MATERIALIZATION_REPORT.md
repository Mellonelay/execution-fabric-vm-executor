# Serf Adapter Materialization Report

## Summary

The Serf adapter foundation was materialized locally under `serf-adapter/` only.
The wrapper now targets the real Serf CLI contract: stdin prompt, `--model`, `--dir`, and `--verbose`, with stdout reserved for final text and stderr reserved for NDJSON telemetry.

## Confirmed boundaries

- Worker runtime routing was not changed.
- `/agent/create` was not edited.
- `/vm/jobs/*` behavior was not edited.
- No deploy was run.
- Serf execution remains behind the VM executor boundary.
- `--output-schema` is treated as inline JSON only.
- Deprecated wrapper assumptions are not treated as native Serf facts.

## Created artifacts

- Integration spec
- JSON schemas
- MPC renderer
- adapter wrapper
- envelope validator
- graphify retrieval hook
- TDAD verification matrix
- AWARE policy
- telemetry contract
- salvage report contract
- examples
- smoke test

## Notes for follow-up

- If `SERF_MODEL` is missing, the adapter salvages rather than guessing.
- Any future `serf_exec` integration must remain behind the VM executor boundary.

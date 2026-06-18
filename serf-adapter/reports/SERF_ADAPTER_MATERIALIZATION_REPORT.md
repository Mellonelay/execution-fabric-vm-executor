# Serf Adapter Materialization Report

## Summary

The Serf adapter foundation was materialized locally under `serf-adapter/` only.
The wrapper now targets the real Serf CLI contract: stdin prompt, `--model`, `--dir`, and `--verbose`, with stdout reserved for final text and stderr reserved for NDJSON telemetry.
Safe env auto-loading is enabled with `SERF_ENV_FILE` plus fallback paths; the loader continues until it finds a usable Serf env source and logs only presence for `SERF_MODEL`, `GEMINI_API_KEY`, and `GOOGLE_API_KEY`.
Real runs are bounded with `--max-rounds` from `constraints.max_turns` or default `3`, and a dedicated `--state-dir "$out_dir/serf-state"` is used for session state.

## Confirmed boundaries

- Worker runtime routing was not changed.
- `/agent/create` was not edited.
- `/vm/jobs/*` behavior was not edited.
- No deploy was run.
- Serf execution remains behind the VM executor boundary.
- `--output-schema` is treated as inline JSON only.
- Deprecated wrapper assumptions are not treated as native Serf facts.
- Secret values are not printed during env loading.
- Bounded execution metadata is logged as `serf_max_rounds` and `serf_state_dir`.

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
- When `GEMINI_API_KEY` is present, `SERF_MODEL` may default to `google/gemini-2.5-pro` and `GOOGLE_API_KEY` is exported only if absent.

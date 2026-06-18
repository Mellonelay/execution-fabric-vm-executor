# Serf Adapter Materialization Report

## Summary

The Serf adapter foundation was materialized locally under `serf-adapter/` only.
The wrapper now targets the real Serf CLI contract: stdin prompt, `--model`, `--dir`, and `--verbose`, with stdout reserved for final text and stderr reserved for NDJSON telemetry.
Safe env auto-loading is enabled with `SERF_ENV_FILE` plus fallback paths; the loader continues until it finds a usable Serf env source and logs only presence for `SERF_MODEL`, `GEMINI_API_KEY`, and `GOOGLE_API_KEY`. The fallback list now includes `/root/.graphify.env` before the legacy action-env path.
Model resolution now probes `serf launch-check --json --models` and prefers a launchable Google model when Serf actually exposes a configured google provider; otherwise the adapter salvages instead of guessing.
The adapter also supports `--diagnose-env`, timeout classification, and an explicit opt-in `EF_SERF_ALLOW_GEMINI_DEFAULT=1` fallback for environments that have a Gemini key but no resolved model. Zero-exit runs now require non-empty final stdout or a recoverable `COMMUNICATE` result; empty stdout with `TURN_LIMIT` is classified as failure.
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
- `--diagnose-env` prints presence-only JSON and never emits secret values.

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

- If `SERF_MODEL` is missing and no google provider is launchable, the adapter salvages rather than guessing.
- Any future `serf_exec` integration must remain behind the VM executor boundary.
- When `GEMINI_API_KEY` is present, `SERF_MODEL` may resolve from launch-check if a google provider is available; `GOOGLE_API_KEY` is exported only if absent.

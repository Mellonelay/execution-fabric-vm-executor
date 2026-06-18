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
- The adapter bounds real runs with `--max-rounds` from `constraints.max_turns` when present, defaulting to `3`.
- The adapter uses a dedicated `--state-dir "$out_dir/serf-state"` for session state.
- stdout is final result text only.
- Sessions auto-save under `.serf/sessions/`.
- `SERF_MODEL` may supply the default `provider/model`.
- `--output-schema` accepts inline JSON only, not a file path.

## Safe env auto-loading

- Optional `SERF_ENV_FILE` is supported first.
- If `SERF_ENV_FILE` is not set, the adapter tries these readable paths in order and keeps going until it finds a usable Serf env source:
  - `/root/serf.env`
  - `/root/.serf/env`
  - `/root/.serf/launch.env`
  - `/root/.mellonelay-serf.env`
  - `/root/.graphify.env`
  - `/root/.mellonelay-gpt-action.env`
- If `SERF_MODEL` is still empty, the adapter probes `serf launch-check --json --models` and prefers the best launchable Google model when Serf has a configured google provider.
- If no launchable google provider is available, the adapter salvages instead of guessing a model that Serf cannot run.
- If `EF_SERF_ALLOW_GEMINI_DEFAULT=1` is set, the adapter may fall back to `google/gemini-2.5-pro` when a Gemini key is present and no explicit model is configured.
- If `GOOGLE_API_KEY` is missing but `GEMINI_API_KEY` is present, the adapter exports `GOOGLE_API_KEY` from it.
- The adapter logs presence only: `SERF_MODEL`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, whether an env file loaded, and whether the model came from env or launch-check.
- The adapter also logs `serf_max_rounds` and `serf_state_dir` as operational metadata.
- `--diagnose-env` prints presence-only JSON for local troubleshooting.
- A `TURN_LIMIT` event with empty stdout is treated as a failure class, not success.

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
- Do not print secret values during env loading.
- Do not assume a Gemini default without an explicit opt-in flag.

# Phase 2 Local Wrapper Report

## Summary

The local VM wrapper was added as a bounded path around the Serf adapter.
It supports `--job-envelope` plus `--mode dry-run|no-serf|real-smoke`, refuses real repo paths unless explicitly allowed, and keeps the Worker routing untouched.

## Verification evidence

- `bash -n serf-adapter/bin/ef-serf-local-wrapper.sh` passed.
- `bash serf-adapter/verification/integration-wrapper-test.sh` passed.
- Dry-run wrapper returned `ok=true` and produced a result envelope path.
- Real-smoke wrapper returned `blocked` when no Gemini/OpenAI model key was present in the environment.
- Worker hash and VM executor hash remained unchanged during the wrapper test.

## Notes

- The wrapper is local-only and does not deploy anything.
- `serf_exec` readiness is guarded behind the VM executor boundary.
- No Worker runtime routing was changed.

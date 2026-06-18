# Serf Adapter Materialization Report

## Summary

The Serf adapter foundation was materialized locally under `serf-adapter/` only.

## Confirmed boundaries

- Worker runtime routing was not changed.
- `/agent/create` was not edited.
- `/vm/jobs/*` behavior was not edited.
- No deploy was run.
- Serf execution remains behind the VM executor boundary.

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


# Serf Service Migration Spec

## Goal

Move Serf orchestration away from ephemeral `/tmp`-only state and toward a persistent local service model.

## Migration principles

- keep `vmRouter` as execution authority
- keep Serf as workflow coordinator only
- store workflow state outside `/tmp`
- record audit history separately from workflow recovery state
- do not let Serf replace VM execution

## Proposed storage split

- Job Ledger: current runtime job truth
- Serf State Store: workflow recovery truth
- Execution Audit Trail: immutable forensic history

## Proposed service shape

- local `serf-service` daemon or long-running loop
- persistent state directory under `/var/lib/serf/workflows`
- persistent audit directory under `/var/lib/serf/audit`
- recovery on startup
- replay-friendly state transitions

## Minimum data model

- `workflow_id`
- `step_id`
- `vm_job_id`
- `state`
- `result`
- `timestamps`
- `errors`

## Safety requirements

- no secrets in state or audit files
- no raw credentials
- no raw stdout/stderr by default
- no fake completion from HTTP 200 or job creation
- terminal VM evidence required before workflow completion

## Rollout posture

- implement locally first
- preserve the current regression script
- add shadow state/audit recording only when enabled
- do not install systemd units from the repository

## Next-phase boundary

The migration is acceptable only if it remains additive, local, and recoverable without changing execution authority.

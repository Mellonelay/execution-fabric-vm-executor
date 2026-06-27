# Serf Workflow State Schema

## Overview

Serf workflow state is the recovery truth for orchestration only.

It does not replace the Job Ledger and it does not replace `vmRouter`.

## Persistence model

- JSON files per workflow for MVP
- atomic writes using temp file then rename
- default root state directory: `/var/lib/serf/workflows` when writable
- fallback requires `SERF_STATE_DIR`
- test paths may use temporary directories
- audit writes follow the shared resolver order:
  1. explicit `audit_dir`
  2. `EXECUTION_AUDIT_DIR`
  3. `SERF_STATE_DIR/audit`
  4. `state_dir/audit` fallback for tests and explicit state-scoped calls

## Root object

```json
{
  "workflow_id": "uuid",
  "workflow_type": "regression",
  "status": "running",
  "vm_id": "primary",
  "created_at": "2026-06-27T00:00:00Z",
  "updated_at": "2026-06-27T00:00:00Z",
  "steps": []
}
```

## Step object

```json
{
  "step_id": "step-1",
  "name": "canary",
  "state": "pending",
  "required": true,
  "vm_id": "primary",
  "vm_job_id": null,
  "result": {}
}
```

## Safety rules

- `vm_id` must default to `primary`
- non-primary `vm_id` must be rejected
- pending job ids do not mark a step completed
- HTTP 200 alone does not mark a step completed
- job creation alone does not mark a step completed
- terminal `completed` with returncode `0` marks a step completed
- terminal `completed` with nonzero returncode marks a step failed unless explicitly configured otherwise
- terminal `failed` marks failed
- terminal `timeout` marks timeout
- terminal `cancelled` marks cancelled
- a completed workflow requires all required steps to be terminal completed

## Recovery truth

- workflow status is recovery state, not execution authority
- incomplete workflows are recoverable
- attached but missing job ids are orphans
- recovery should not invent success

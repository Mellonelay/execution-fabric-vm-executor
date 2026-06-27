# Execution Audit Trail v1

## Purpose

Execution Audit Trail v1 is an append-only forensic history for the Execution Fabric and Serf boundary.

It exists to:

- reconstruct any execution trace
- verify no fake completion happened
- preserve evidence across `vmRouter`, VM job lifecycle, `repoExecRouter`, Serf orchestration, CLI helpers, and adapter workflows
- support replay, recovery, and later debugging

## Truth layers

- Job Ledger = current VM job truth
- Serf State Store = workflow state and recovery truth
- Execution Audit Trail = immutable event history

## Core principle

- append-only
- no update
- no delete
- corrections are new events
- every event is immutable

## Storage MVP

- newline-delimited JSONL
- append-only writer
- configurable directory via `EXECUTION_AUDIT_DIR`
- resolution order is:
  1. explicit `audit_dir` argument
  2. `EXECUTION_AUDIT_DIR`
  3. `SERF_STATE_DIR/audit`
  4. `state_dir/audit` fallback for tests and explicit state-scoped calls
- test-only temp directory for unit tests
- do not require production `/var/lib` writes in unit tests

## Required event fields

- `event_id`
- `schema_version`
- `timestamp`
- `type`
- `source`
- `trace_id`
- `actor`
- `vm_id` fixed to `primary` when applicable
- `event_hash`
- `previous_event_hash` when available

## Recommended fields

- `job_id`
- `workflow_id`
- `step_id`
- `router`
- `action`
- `latency_ms`
- `idempotency_key`
- `parent_event_id`
- `payload_hash`
- `result_hash`
- `error`
- `redaction_level`
- `artifact_refs`

## Security rules

- do not store secrets
- do not store tokens
- do not store private keys
- do not store raw credentials
- do not store full environment values
- do not store raw stdout/stderr by default
- store `stdout_summary` / `stderr_summary`, `stdout_hash` / `stderr_hash`, and references instead
- raw canary stdout such as `SUCCESS` is acceptable only in tests and canaries

## Required event types

- `router.call`
- `router.response`
- `job.created`
- `job.state.changed`
- `vm.execution.requested`
- `vm.execution.started`
- `vm.execution.completed`
- `vm.execution.failed`
- `vm.execution.timeout`
- `vm.execution.cancelled`
- `serf.workflow.started`
- `serf.workflow.completed`
- `serf.workflow.failed`
- `serf.step.started`
- `serf.step.attached_job`
- `serf.step.completed`
- `serf.step.failed`
- `repo.write.requested`
- `repo.write.completed`
- `repo.write.failed`
- `evidence.verification.started`
- `evidence.verification.passed`
- `evidence.verification.failed`
- `security.redaction.applied`
- `system.recovery.started`
- `system.recovery.completed`
- `system.recovery.failed`

## Consistency rules

- if `vm.execution.started` exists, a terminal `vm.execution.completed` / `vm.execution.failed` / `vm.execution.timeout` / `vm.execution.cancelled` event must eventually exist
- if `job.created` exists, at least one `job.state.changed` event should follow unless the job is still pending
- Serf workflow success requires terminal VM job evidence for required VM-backed steps
- Serf events are observational and coordinating, not execution authority
- `vm.execution.completed` overrides intermediate assumptions
- `repo.write.completed` must include `diff_hash` or `commit_sha`
- high-risk or destructive events must include confirmation metadata hash when applicable

## Indexes recommended for future DB

- `trace_id`
- `job_id`
- `workflow_id`
- `step_id`
- `type`
- `timestamp`
- `source`
- `vm_id`

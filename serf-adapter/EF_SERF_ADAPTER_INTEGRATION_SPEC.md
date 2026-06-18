# EF Serf Adapter Integration Spec

## Purpose

The Serf adapter is a VM-side contract and orchestration layer that prepares a Serf/MPC execution locally on the VM executor side. It does not change Worker routing and it does not become part of `/agent/create`.

## Responsibilities

### Worker responsibilities

- Record durable jobs.
- Track job status.
- Store artifacts and references.
- Remain thin.
- Never parse raw LLM output.
- Never execute shell.

### VM executor responsibilities

- Receive the durable job reference.
- Validate the job envelope.
- Invoke the Serf adapter locally.
- Capture stdout, stderr, artifact manifests, and telemetry.
- Produce a nonce-bound result envelope.

### Serf adapter responsibilities

- Render the MPC prompt artifact.
- Validate envelopes and manifests.
- Select a safe Serf invocation only when locally proven.
- Fall back to a salvage path when no safe invocation is detected.

### MPC renderer responsibility

- Compile prompt artifacts from the job envelope and template.
- Avoid network calls.
- Avoid shell execution.
- Emit deterministic output into the job artifact directory.

## Contracts

### Job envelope contract

The job envelope is the input to the VM-side Serf adapter. It must include a schema identifier, job identity, step identity, nonce, task definition, constraints, artifact locations, and policy pointers.

### Result envelope contract

The result envelope is the source of truth for completion. It must include the job identity, step identity, nonce, status, exit code, validation summary, telemetry path, salvage report path, and optional error details.

### Artifact manifest contract

The artifact manifest records the deterministic file set produced during the adapter run, together with content hashes and git metadata for traceability.

## Failure states

- `failed`
- `timeout`
- `policy_blocked`
- `format_exhausted`
- `cost_exhausted`
- `forfeit`

## Salvage states

- `salvaged_partial`
- `forfeit` after irreversible policy or format exhaustion

## Telemetry rules

- Telemetry is append-only NDJSON.
- Telemetry records operational events only.
- Hidden reasoning is not required and must not be requested.

## Graphify retrieval policy

- Prefer Graphify or semantic retrieval for architecture discovery.
- Allow bounded grep/find fallback for exact lookup.
- Record why fallback was used, its scope, and its bounds.
- Do not hard-block raw grep/find in the MVP.

## TDAD and AWARE policy role

- TDAD defines the red/green verification loop before any future runtime integration.
- AWARE defines the guardrails, escalation conditions, and execution boundaries.

## Non-goals

- No Worker routing changes.
- No `serf_exec` runtime integration yet.
- No `/agent/create` expansion.
- No `/vm/jobs/*` behavior changes.
- No deployment from this package.


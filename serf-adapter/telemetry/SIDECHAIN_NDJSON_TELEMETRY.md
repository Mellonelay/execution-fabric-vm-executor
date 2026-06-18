# Sidechain NDJSON Telemetry

Telemetry in this package is append-only NDJSON. Each line is one event object.

## Event types

- `run_started`
- `envelope_loaded`
- `prompt_rendered`
- `serf_detected`
- `serf_invocation_selected`
- `tool_invoked`
- `file_read`
- `file_modified`
- `test_started`
- `test_finished`
- `policy_decision`
- `artifact_recorded`
- `salvage_recorded`
- `run_completed`

## Rules

- Telemetry is operational only.
- Hidden reasoning is not required and must not be requested.
- Each record should include timestamps, job identity, step identity, and a nonce when available.
- Append only; never rewrite prior telemetry lines.


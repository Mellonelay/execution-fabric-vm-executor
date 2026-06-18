# Salvage Resume Report

## Fields

- `job_id`
- `step_id`
- `run_nonce`
- `failure_class`
- `last_checkpoint`
- `modified_files`
- `artifact_manifest`
- `stdout_sha256`
- `stderr_sha256`
- `recommended_recovery_mode`
- `safe_resume_command`

## Recovery modes

- `retry_same_adapter`
- `rerender_prompt`
- `inspect_manually`
- `policy_escalation`
- `abandon_forfeit`

## Notes

- Salvage reports are written when Serf is unavailable, unsafe, or explicitly disabled.
- The report must preserve enough data to resume deterministically or forfeit safely.


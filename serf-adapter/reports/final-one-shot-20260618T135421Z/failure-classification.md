# Failure Classification

Classification: `timeout`

Reason:
- The corrected bounded temp-repo smoke completed with `exit_code=124` and `failure_class=timeout` in the result envelope.
- The adapter emitted a valid result envelope, artifact manifest, and telemetry bundle before timing out.
- The earlier interrupted smoke ended with `serf: context canceled`, which was caused by an external interruption rather than a model/provider contract error.

Conclusion:
- This is an external runtime blocker, not a Worker routing regression.
- The local wrapper and `serf_exec` readiness path are in place, but the real Serf turn did not complete within the bounded timeout window.

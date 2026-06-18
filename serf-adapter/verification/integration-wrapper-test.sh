#!/usr/bin/env bash
set -Eeuo pipefail

cd /root/execution-fabric-vm-executor

worker_index_hash_before="$(sha256sum /root/execution-fabric-worker/index.js | awk '{print $1}')"
vm_exec_hash_before="$(sha256sum /root/execution-fabric-vm-executor/ef-vm-executor.py | awk '{print $1}')"

example_job="serf-adapter/examples/example-job.envelope.json"

dry_run_output="$(bash serf-adapter/bin/ef-serf-local-wrapper.sh --job-envelope "$example_job" --mode dry-run)"
python3 - <<'PY' "$dry_run_output"
import json, sys
obj = json.loads(sys.argv[1])
assert obj["ok"] is True
assert obj["mode"] == "dry-run"
assert obj["result_envelope"].endswith("result.envelope.json")
print("dry_run_ok")
PY

real_status="blocked"
if [[ -n "${GEMINI_API_KEY:-}" || -n "${GOOGLE_API_KEY:-}" ]]; then
  real_output="$(bash serf-adapter/bin/ef-serf-local-wrapper.sh --job-envelope "$example_job" --mode real-smoke)"
  real_status="$(python3 - <<'PY' "$real_output"
import json, sys
obj = json.loads(sys.argv[1])
print(obj.get("status", "blocked"))
PY
)"
fi

worker_index_hash_after="$(sha256sum /root/execution-fabric-worker/index.js | awk '{print $1}')"
vm_exec_hash_after="$(sha256sum /root/execution-fabric-vm-executor/ef-vm-executor.py | awk '{print $1}')"

test "$worker_index_hash_before" = "$worker_index_hash_after"
test "$vm_exec_hash_before" = "$vm_exec_hash_after"

printf '%s\n' "{\"ok\":true,\"dry_run\":\"ok\",\"real_smoke_status\":\"$real_status\",\"worker_index_unchanged\":true,\"vm_executor_unchanged\":true}"

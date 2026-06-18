#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
job="$root_dir/examples/example-job.envelope.json"
result_success="$root_dir/examples/example-result.success.json"
result_salvaged="$root_dir/examples/example-result.salvaged-partial.json"

before_hash=""
if [[ -r /root/execution-fabric-worker/index.js ]]; then
  before_hash="$(sha256sum /root/execution-fabric-worker/index.js | awk '{print $1}')"
fi

python3 "$root_dir/bin/validate-envelope.py" --job "$job" --result "$result_success" >/tmp/serf-smoke-validate-1.json
python3 "$root_dir/bin/validate-envelope.py" --job "$job" --result "$result_salvaged" >/tmp/serf-smoke-validate-2.json

python3 "$root_dir/bin/mpc-renderer.py" --job-envelope "$job" >/tmp/serf-smoke-render.json

bash "$root_dir/bin/serf-adapter.sh" --job-envelope "$job" --dry-run >/tmp/serf-smoke-adapter.json

compiled_prompt_path="$(python3 -c 'import json; print(json.load(open("/tmp/serf-smoke-render.json"))["compiled_prompt_path"])')"
if [[ ! -s "$compiled_prompt_path" ]]; then
  echo '{"ok":false,"error":"compiled_prompt_missing"}'
  exit 1
fi

after_hash=""
if [[ -r /root/execution-fabric-worker/index.js ]]; then
  after_hash="$(sha256sum /root/execution-fabric-worker/index.js | awk '{print $1}')"
fi

if [[ -n "$before_hash" && -n "$after_hash" && "$before_hash" != "$after_hash" ]]; then
  echo '{"ok":false,"error":"worker_index_changed"}'
  exit 1
fi

if grep -Rni "wrangler deploy" "$root_dir/bin" | grep -v "prohibited/no-deploy" >/dev/null 2>&1; then
  echo '{"ok":false,"error":"unexpected_wrangler_deploy_reference"}'
  exit 1
fi

printf '%s\n' '{"ok": true, "validation": "passed", "worker_index_unchanged": true}'


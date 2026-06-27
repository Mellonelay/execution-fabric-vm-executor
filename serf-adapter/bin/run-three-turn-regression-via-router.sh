#!/usr/bin/env bash
set -Eeuo pipefail
set -a
. /root/.mellonelay-gpt-action.env
set +a
: "${EXECUTION_FABRIC_TOKEN:?EXECUTION_FABRIC_TOKEN missing}"
BASE_URL="https://worker.mloneslot99.com"
AUTH="Authorization: Bearer ${EXECUTION_FABRIC_TOKEN}"
RUNNER="/root/execution-fabric-vm-executor/serf-adapter/bin/run-three-turn-regression.sh"

post_router() {
  curl -fsS -H "$AUTH" -H 'content-type: application/json' -X POST "$BASE_URL/router/vm" --data "$1"
}
poll_job() {
  local job_id="$1"
  python3 /root/execution-fabric-vm-executor/vm_execution_fabric_v2.py poll \
    --base-url "$BASE_URL" \
    --token "$EXECUTION_FABRIC_TOKEN" \
    --job-id "$job_id" \
    --poll-seconds 1 \
    --timeout-seconds 120
}

create_runner="$(post_router "{\"action\":\"create\",\"input\":{\"command\":\"shell_exec\",\"args\":{\"cmd\":\"$RUNNER\",\"cwd\":\"/root\",\"timeout\":120},\"note\":\"Scheduled Serf regression workspace materialization\",\"timeout_ms\":120000}}")"
runner_job_id="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["job_id"])' <<<"$create_runner")"
runner_done="$(poll_job "$runner_job_id")"
runner_status="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["job"]["status"])' <<<"$runner_done")"
[[ "$runner_status" == "completed" ]] || { echo "$runner_done"; exit 1; }
runner_stdout="$(python3 -c 'import json,sys; d=json.loads(json.load(sys.stdin)["job"]["result_json"]); print(d.get("stdout", ""))' <<<"$runner_done")"
envelope="$(awk -F= '/^ENVELOPE=/{print $2}' <<<"$runner_stdout")"
result="$(awk -F= '/^RESULT=/{print $2}' <<<"$runner_stdout")"
base="$(awk -F= '/^BASE=/{print $2}' <<<"$runner_stdout")"
[[ "$envelope" == /tmp/ef-serf-* && -f "$envelope" ]] || { echo 'invalid generated envelope path'; exit 1; }

create_serf="$(post_router "{\"action\":\"create\",\"input\":{\"command\":\"serf_exec\",\"args\":{\"mode\":\"real-smoke\",\"job_envelope\":\"$envelope\",\"timeout\":120},\"note\":\"Scheduled bounded three-turn Serf regression\",\"timeout_ms\":120000}}")"
serf_job_id="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["job_id"])' <<<"$create_serf")"
serf_done="$(poll_job "$serf_job_id")"
serf_status="$(python3 -c 'import json,sys; print(json.load(sys.stdin)["job"]["status"])' <<<"$serf_done")"
[[ "$serf_status" == "completed" ]] || { echo "$serf_done"; exit 1; }

python3 - "$result" "$base/out/regression-report.json" <<'PY'
import json, os, sys
from pathlib import Path
result_path, report_path = sys.argv[1:]
baseline=Path('/root/execution-fabric-vm-executor/serf-adapter/examples/regression/three-turn-bounded-smoke-v1/BASELINE.json')
b=json.loads(baseline.read_text()); r=json.loads(Path(result_path).read_text())
required=['schema','job_id','step_id','run_nonce','status','exit_code','started_at','completed_at','artifact_manifest_sha256','stdout_sha256','stderr_sha256','validation','telemetry_path','salvage_report_path','error']
checks={
 'all_required_fields_present': all(k in r for k in required),
 'status_matches': r.get('status') == b['expected']['result_status'],
 'exit_code_matches': r.get('exit_code') == b['expected']['exit_code'],
 'envelope_valid': bool((r.get('validation') or {}).get('envelope_valid')),
 'stdout_non_empty': Path(Path(result_path).parent/'stdout.txt').stat().st_size > 0,
 'telemetry_exists': os.path.exists(r.get('telemetry_path','')),
 'manifest_exists': Path(Path(result_path).parent/'artifact-manifest.json').exists(),
}
report={'schema':'ef.serf.regression.report.v1','baseline_id':b['baseline_id'],'runner_job_id':os.environ.get('RUNNER_JOB_ID',''),'serf_job_id':os.environ.get('SERF_JOB_ID',''),'result_path':result_path,'checks':checks,'passed':all(checks.values())}
Path(report_path).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
if not report['passed']: raise SystemExit(1)
PY
printf 'runner_job_id=%s\nserf_job_id=%s\nresult=%s\nreport=%s\n' "$runner_job_id" "$serf_job_id" "$result" "$base/out/regression-report.json"


from serf_contract_guard import SerfContractGuard

#!/usr/bin/env python3
import json
import shlex
import os
import socket
import subprocess
import tempfile
import threading

# EF_SAFE_SUBPROCESS_RUN_PROCESS_GROUP_PATCH
# Ensures shell_exec timeouts kill the entire spawned process group, including
# child python/node/tee/curl processes. This prevents stale VM executor slots.
import signal as _ef_signal

_ef_original_subprocess_run = subprocess.run

def _ef_processgroup_subprocess_run(*popenargs, input=None, capture_output=False, timeout=None, check=False, **kwargs):
    if input is not None:
        if kwargs.get("stdin") is not None:
            raise ValueError("stdin and input arguments may not both be used.")
        kwargs["stdin"] = subprocess.PIPE

    if capture_output:
        if kwargs.get("stdout") is not None or kwargs.get("stderr") is not None:
            raise ValueError("stdout and stderr arguments may not be used with capture_output.")
        kwargs["stdout"] = subprocess.PIPE
        kwargs["stderr"] = subprocess.PIPE

    kwargs.setdefault("start_new_session", True)

    proc = subprocess.Popen(*popenargs, **kwargs)
    try:
        stdout, stderr = proc.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        try:
            os.killpg(proc.pid, _ef_signal.SIGKILL)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        stdout, stderr = proc.communicate()
        exc.output = stdout
        exc.stderr = stderr
        raise exc

    retcode = proc.poll()
    if check and retcode:
        raise subprocess.CalledProcessError(retcode, popenargs[0], output=stdout, stderr=stderr)
    return subprocess.CompletedProcess(popenargs[0], retcode, stdout, stderr)

subprocess.run = _ef_processgroup_subprocess_run

import time
import urllib.error
import urllib.request
from pathlib import Path

ROUTE_URL = os.environ.get("EXECUTION_FABRIC_ROUTE", "https://worker.mloneslot99.com").rstrip("/")
TOKEN = os.environ.get("EXECUTION_FABRIC_TOKEN", "")
WORKER_ID = os.environ.get("EF_VM_WORKER_ID", f"{socket.gethostname()}-vm-executor")
POLL_SECONDS = float(os.environ.get("EF_VM_POLL_SECONDS", "3"))

SHELL_EXEC_DEFAULT_TIMEOUT_SECONDS = int(os.environ.get("EF_VM_SHELL_TIMEOUT_SECONDS", "120"))
SHELL_EXEC_MAX_TIMEOUT_SECONDS = int(os.environ.get("EF_VM_MAX_SHELL_TIMEOUT_SECONDS", "600"))
GENERIC_MAX_TIMEOUT_SECONDS = int(os.environ.get("EF_VM_GENERIC_MAX_TIMEOUT_SECONDS", "120"))
SERF_EXEC_ALLOWED_ROOTS = ("/tmp", "/root/repos", "/root/ipbl-hunt/source-discovery")
SERF_EXEC_FORBIDDEN_ROOTS = ("/", "/root", "/etc", "/var", "/usr")

LOG_DIR = Path("/root/execution-fabric-vm-executor/logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "executor.log"

ALLOWED = {"status", "dry_run", "list_reports", "runtime_tree", "ef_final_status", "ipbl_source_audit", "shell_exec", "serf_exec"}
MAX_CAPTURE_BYTES = 12000
BACKGROUND_THREADS = {}
BACKGROUND_THREADS_LOCK = threading.Lock()

def log(msg):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {msg}"
    print(line, flush=True)
    with LOG_FILE.open("a") as f:
        f.write(line + "\n")

def post(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        ROUTE_URL + path,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {TOKEN}",
            "User-Agent": "ef-vm-executor-r1r2/1.0"
        },
    )
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode())

def _tail_text(value, limit=MAX_CAPTURE_BYTES):
    if isinstance(value, str):
        return value[-limit:]
    return ""

def normalize_shell_env(extra_env=None):
    env = os.environ.copy()
    if isinstance(extra_env, dict):
        for key, value in extra_env.items():
            if key is None:
                continue
            env[str(key)] = "" if value is None else str(value)
    return env

def run_shell(label, script, timeout=60, cwd="/root", stdin_text=None, env=None):
    proc = subprocess.run(
        ["bash", "-lc", script],
        text=True,
        capture_output=True,
        timeout=timeout,
        cwd=cwd,
        input=stdin_text,
        env=normalize_shell_env(env),
    )
    return {
        "label": label,
        "returncode": proc.returncode,
        "stdout": _tail_text(proc.stdout),
        "stderr": _tail_text(proc.stderr),
    }

def launch_background_shell(job_id, label, script, timeout=60, cwd="/root", stdin_text=None, env=None):
    def _worker():
        try:
            result = run_shell(
                label,
                script,
                timeout=timeout,
                cwd=cwd,
                stdin_text=stdin_text,
                env=env,
            )
            status = "completed" if result["returncode"] == 0 else "failed"
            error = None if result["returncode"] == 0 else f"{label} failed"
        except subprocess.TimeoutExpired as exc:
            result = {
                "label": label,
                "returncode": 124,
                "stdout": _tail_text(getattr(exc, "output", "")),
                "stderr": _tail_text(getattr(exc, "stderr", "")),
                "timeout_seconds": exc.timeout,
            }
            status = "failed"
            error = f"{label}_timeout_after_{exc.timeout}_seconds"
        except Exception as exc:
            result = {
                "label": label,
                "returncode": 1,
                "stdout": "",
                "stderr": "",
            }
            status = "failed"
            error = f"background_executor_exception:{type(exc).__name__}:{exc}"[:4000]

        try:
            complete = post("/vm/jobs/complete", {
                "job_id": job_id,
                "status": status,
                "result": result,
                "error": error
            })
            log(f"background_completed job_id={job_id} status={status} ok={complete.get('ok')}")
        except Exception as exc:
            log(f"background_complete_error job_id={job_id} error={type(exc).__name__}: {exc}")
        finally:
            with BACKGROUND_THREADS_LOCK:
                BACKGROUND_THREADS.pop(job_id, None)

    thread = threading.Thread(target=_worker, name=f"ef-bg-{job_id}", daemon=True)
    with BACKGROUND_THREADS_LOCK:
        BACKGROUND_THREADS[job_id] = thread
    thread.start()
    return {
        "label": label,
        "background": True,
        "job_id": job_id,
        "cwd": cwd,
        "started": True,
    }

def tail_text(value, limit=12000):
    if not isinstance(value, str):
        return ""
    return value[-limit:]

def load_json_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def is_approved_serf_root(repo_root):
    if not repo_root:
        return False
    root = os.path.realpath(repo_root)
    if root.startswith("/root/execution-fabric-worker"):
        return os.environ.get("EF_SERF_ALLOW_WORKER_REPO", "0") == "1"
    if root in SERF_EXEC_FORBIDDEN_ROOTS:
        return False
    for prefix in SERF_EXEC_ALLOWED_ROOTS:
        if root == prefix or root.startswith(prefix + os.sep):
            return True
    return False

def execute_job(job):

    try:
        from v4_hook import v4
        job = v4.execute(job, {
            "vmRouter": vmRouter,
            "opsRouter": opsRouter,
            "repoRouter": repoRouter,
            "graphRouter": graphRouter,
            "skillRouter": skillRouter
        })
    except Exception as e:
        log(f"V4 fallback to legacy: {e}")


    payload = json.loads(job.get("payload_json") or "{}")
    command = payload.get("command") or job.get("command")
    timeout_ms = int(payload.get("timeout_ms") or 30000)
    timeout = max(1, min(timeout_ms // 1000, GENERIC_MAX_TIMEOUT_SECONDS))

    if command not in ALLOWED:
        return "failed", {}, f"command_not_allowed: {command}"

    if command == "dry_run":
        return "completed", {
            "message": "dry_run completed",
            "worker_id": WORKER_ID,
            "allowed_commands": sorted(ALLOWED)
        }, None

    if command == "status":
        result = run_shell("status", """
set -o pipefail
echo "HOSTNAME=$(hostname)"
echo "PWD=$(pwd)"
echo "UPTIME=$(uptime)"
echo "NODE=$(node --version 2>/dev/null || true)"
echo "NPM=$(npm --version 2>/dev/null || true)"
echo "WRANGLER=$(wrangler --version 2>/dev/null || true)"
echo "DISK="
df -h /
echo "MEMORY="
free -h
""", timeout)
        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "status command failed"

    if command == "list_reports":
        result = run_shell("list_reports", """
set -o pipefail
ls -lh /root/EF_*_REPORT.md /root/EF_*_UPLOAD.tar.gz 2>/dev/null | tail -80 || true
""", timeout)
        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "list_reports failed"

    if command == "runtime_tree":
        result = run_shell("runtime_tree", """
set -o pipefail
cd /root/execution-fabric-worker
pwd
find . -maxdepth 2 -type f | sort | sed -n '1,200p'
""", timeout)
        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "runtime_tree failed"

    if command == "ef_final_status":
        result = run_shell("ef_final_status", """
set -o pipefail
set -a
. /root/.mellonelay-gpt-action.env
set +a
curl -sS -H "Authorization: Bearer ${EXECUTION_FABRIC_TOKEN}" https://worker.mloneslot99.com/ops/final-status-v3
""", timeout)
        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "ef_final_status failed"


    if command == "shell_exec":
        args = payload.get("args") or job.get("args") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {}

        cmd = args.get("cmd") or args.get("command_text") or args.get("shell") or args.get("shell_command")
        cwd = args.get("cwd") or "/root"
        timeout = int(args.get("timeout") or args.get("timeout_seconds") or SHELL_EXEC_DEFAULT_TIMEOUT_SECONDS)
        stdin_text = args.get("stdin")
        env = args.get("env") if isinstance(args.get("env"), dict) else {}
        script = args.get("script")
        background = bool(args.get("background", False))

        if script is not None and not isinstance(script, str):
            return "failed", {}, "shell_exec script must be a string when provided"
        if stdin_text is not None and not isinstance(stdin_text, str):
            return "failed", {}, "shell_exec stdin must be a string when provided"
        if not cmd and not script:
            return "failed", {}, "shell_exec requires args.cmd"

        if timeout < 1:
            timeout = 1
        if timeout > SHELL_EXEC_MAX_TIMEOUT_SECONDS:
            timeout = SHELL_EXEC_MAX_TIMEOUT_SECONDS

        if script:
            shell_script = script
        else:
            shell_script = f"""
set -Eeuo pipefail
cd {shlex.quote(cwd)}
{cmd}
"""

        if background:
            result = launch_background_shell(
                job.get("id", ""),
                "shell_exec",
                shell_script,
                timeout=timeout,
                cwd=cwd,
                stdin_text=stdin_text,
                env=env,
            )
            result["background"] = True
            result["timeout_seconds"] = timeout
            return "running", result, None

        result = run_shell(
            "shell_exec",
            shell_script,
            timeout=timeout,
            cwd=cwd,
            stdin_text=stdin_text,
            env=env,
        )

        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "shell_exec failed"

    if command == "ipbl_source_audit":
        result = run_shell("ipbl_source_audit", """
set -o pipefail
/root/execution-fabric-vm-executor/workloads/ipbl/ipbl-source-audit.sh
""", timeout)
        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "ipbl_source_audit failed"

    if command == "serf_exec":
        args = payload.get("args") or job.get("args") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except Exception:
                args = {}

        mode = args.get("mode") or "dry-run"
        job_envelope_path = args.get("job_envelope")
        tmp_job = None
        if not job_envelope_path and isinstance(args.get("job_envelope_json"), dict):
            tmp_job = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, dir="/tmp")
            json.dump(args["job_envelope_json"], tmp_job)
            tmp_job.flush()
            tmp_job.close()
            job_envelope_path = tmp_job.name

        if not job_envelope_path:
            return "failed", {}, "serf_exec requires args.job_envelope or args.job_envelope_json"

        if mode not in {"dry-run", "no-serf", "real-smoke", "approved-repo"}:
            return "failed", {}, f"invalid serf_exec mode: {mode}"

        if "SERF_ENV_FILE" not in os.environ:
            os.environ["SERF_ENV_FILE"] = "/root/.graphify.env"

        try:
            envelope = load_json_file(job_envelope_path)
        except Exception as exc:
            return "failed", {
                "label": "serf_exec",
                "returncode": 1,
                "stdout": "",
                "stderr": "",
                "result_envelope": "",
                "mode": mode,
                "policy": "blocked",
            }, f"invalid_job_envelope:{type(exc).__name__}:{exc}"

        repo_root = str((envelope.get("repo") or {}).get("root") or "")
        allow_deploy = bool((envelope.get("constraints") or {}).get("allow_deploy", False))

        if allow_deploy and os.environ.get("EF_SERF_ALLOW_DEPLOY", "0") != "1":
            return "failed", {
                "label": "serf_exec",
                "returncode": 1,
                "stdout": "",
                "stderr": "",
                "result_envelope": "",
                "mode": mode,
                "policy": "blocked",
            }, "policy_blocked:deploy_not_allowed"

        if mode == "approved-repo":
            if not is_approved_serf_root(repo_root):
                return "failed", {
                    "label": "serf_exec",
                    "returncode": 1,
                    "stdout": "",
                    "stderr": "",
                    "result_envelope": "",
                    "mode": mode,
                    "policy": "blocked",
                }, "policy_blocked:unapproved_repo_root"
            mode = "real-smoke"
        elif mode == "real-smoke" and not is_approved_serf_root(repo_root):
            return "failed", {
                "label": "serf_exec",
                "returncode": 1,
                "stdout": "",
                "stderr": "",
                "result_envelope": "",
                "mode": mode,
                "policy": "blocked",
            }, "policy_blocked:unapproved_repo_root"

        serf_timeout = int(args.get("timeout") or args.get("timeout_seconds") or timeout)
        if serf_timeout < 1:
            serf_timeout = 1
        if serf_timeout > 600:
            serf_timeout = 600

        job = SerfContractGuard.normalize(job)
        result = run_shell("serf_exec", f"""
set -Eeuo pipefail
cd /root/execution-fabric-vm-executor
bash serf-adapter/bin/ef-serf-local-wrapper.sh --job-envelope {shlex.quote(job_envelope_path)} --mode {shlex.quote(mode)}
""", serf_timeout)

        wrapper_json = {}
        try:
            last_line = result["stdout"].strip().splitlines()[-1]
            wrapper_json = json.loads(last_line)
        except Exception:
            wrapper_json = {}

        result["result_envelope"] = wrapper_json.get("result_envelope", "")
        result["wrapper_mode"] = wrapper_json.get("mode", mode)
        result["wrapper_status"] = wrapper_json.get("status", "")
        result["wrapper_failure_class"] = wrapper_json.get("failure_class", "")
        result["mode"] = mode
        result["policy"] = "allowed"
        if tmp_job is not None:
            try:
                os.unlink(tmp_job.name)
            except Exception:
                pass
        return ("completed" if result["returncode"] == 0 else "failed"), result, None if result["returncode"] == 0 else "serf_exec failed"

    return "failed", {}, "unreachable command branch"

def main():
    if not TOKEN:
        raise SystemExit("EXECUTION_FABRIC_TOKEN missing")

    log(f"executor started worker_id={WORKER_ID} route={ROUTE_URL}")

    while True:
        try:
            claim = post("/vm/jobs/claim", {"worker_id": WORKER_ID})
            job = claim.get("job")
            if not job:
                time.sleep(POLL_SECONDS)
                continue

            job_id = job.get("id")
            command = job.get("command")
            log(f"claimed job_id={job_id} command={command}")

            try:
                status, result, error = execute_job(job)
            except subprocess.TimeoutExpired as exc:
                status = "failed"
                result = {
                    "label": "shell_exec",
                    "returncode": 124,
                    "stdout": (exc.output or "")[-12000:] if isinstance(exc.output, str) else "",
                    "stderr": (exc.stderr or "")[-12000:] if isinstance(exc.stderr, str) else "",
                    "timeout_seconds": exc.timeout
                }
                error = f"command_timeout_after_{exc.timeout}_seconds"
                log(f"timeout job_id={job_id} seconds={exc.timeout}")
            except Exception as exc:
                status = "failed"
                result = {"label": command or "unknown", "returncode": 1, "stdout": "", "stderr": ""}
                error = f"executor_exception:{type(exc).__name__}:{exc}"[:4000]
                log(f"job_error job_id={job_id} error={error}")

            if status == "running" and isinstance(result, dict) and result.get("background") is True:
                log(f"background_job_started job_id={job_id} command={command}")
                continue

            complete = post("/vm/jobs/complete", {
                "job_id": job_id,
                "status": status,
                "result": result,
                "error": error
            })

            log(f"completed job_id={job_id} status={status} ok={complete.get('ok')}")

        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            log(f"http_error status={e.code} body={body[:500]}")
            time.sleep(POLL_SECONDS)
        except Exception as e:
            log(f"error={type(e).__name__}: {e}")
            time.sleep(POLL_SECONDS)

if __name__ == "__main__":
    main()

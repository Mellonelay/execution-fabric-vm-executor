from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any, Callable, Mapping
from urllib import error as urllib_error
from urllib import request as urllib_request


TerminalStates = {"completed", "failed", "timeout"}


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _nested_job(value: Any) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        return {}
    job = value.get("job")
    return job if isinstance(job, dict) else dict(value)


def _parse_result_json(job: Mapping[str, Any]) -> dict[str, Any]:
    raw = job.get("result_json")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        return parsed if isinstance(parsed, dict) else {}
    result = job.get("result")
    return result if isinstance(result, dict) else {}


def _job_status(payload: Any) -> str:
    job = _nested_job(payload)
    status = job.get("status")
    return str(status).strip().lower() if status is not None else ""


def _job_id(payload: Mapping[str, Any]) -> str:
    if "job_id" in payload and payload.get("job_id") is not None:
        return str(payload["job_id"])
    job = _nested_job(payload)
    return str(job.get("id") or job.get("job_id") or "")


class VMExecutionFabricV2:
    def dispatch(self, job: Mapping[str, Any], dispatch_fn: Callable[[Mapping[str, Any]], Mapping[str, Any]]) -> str:
        response = _as_dict(dispatch_fn(job))
        job_id = str(response.get("job_id") or response.get("job", {}).get("id") or "").strip()
        if not job_id:
            raise RuntimeError("dispatch_failed: missing job_id")
        return job_id

    def poll(self, job_id: str, get_fn: Callable[[str], Mapping[str, Any]]) -> dict[str, Any]:
        response = _as_dict(get_fn(job_id))
        if not response:
            raise RuntimeError("poll_failed: empty response")
        return response

    def wait_for_completion(
        self,
        job_id: str,
        get_fn: Callable[[str], Mapping[str, Any]],
        *,
        sleep_fn: Callable[[float], None] = time.sleep,
        poll_seconds: float = 2.0,
        timeout_seconds: float = 600.0,
    ) -> dict[str, Any]:
        deadline = time.monotonic() + timeout_seconds
        while True:
            response = self.poll(job_id, get_fn)
            status = _job_status(response)
            if status in TerminalStates:
                return response
            if time.monotonic() >= deadline:
                raise TimeoutError(f"job_timeout:{job_id}")
            sleep_fn(poll_seconds)

    def qa_validate(
        self,
        response: Mapping[str, Any],
        *,
        success_marker: str = "SUCCESS",
    ) -> bool:
        job = _nested_job(response)
        if _job_status(response) != "completed":
            return False

        result = _parse_result_json(job)
        returncode = result.get("returncode", job.get("returncode"))
        if not isinstance(returncode, int) or returncode != 0:
            return False

        if success_marker:
            text_parts = []
            for key in ("stdout", "stderr", "logs", "output", "message"):
                value = result.get(key)
                if isinstance(value, str) and value.strip():
                    text_parts.append(value)
            if text_parts and success_marker not in "\n".join(text_parts):
                return False

        return True

    def execute_vm(
        self,
        job: Mapping[str, Any],
        dispatch_fn: Callable[[Mapping[str, Any]], Mapping[str, Any]],
        get_fn: Callable[[str], Mapping[str, Any]],
        *,
        sleep_fn: Callable[[float], None] = time.sleep,
        poll_seconds: float = 2.0,
        timeout_seconds: float = 600.0,
        success_marker: str = "SUCCESS",
    ) -> dict[str, Any]:
        job_id = self.dispatch(job, dispatch_fn)
        response = self.wait_for_completion(
            job_id,
            get_fn,
            sleep_fn=sleep_fn,
            poll_seconds=poll_seconds,
            timeout_seconds=timeout_seconds,
        )
        if not self.qa_validate(response, success_marker=success_marker):
            raise RuntimeError("QA_FAILED")
        return response


def _post_json(url: str, token: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "vm-execution-fabric-v2/1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib_request.Request(url, data=data, method="POST", headers=headers)
    try:
        with urllib_request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib_error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"http_{exc.code}:{body}") from exc


def _remote_vm_request(base_url: str, token: str, payload: Mapping[str, Any]) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/router/vm"
    return _post_json(url, token, payload)


def _remote_get_fn(base_url: str, token: str) -> Callable[[str], Mapping[str, Any]]:
    def _get(job_id: str) -> Mapping[str, Any]:
        return _remote_vm_request(base_url, token, {"action": "get", "input": {"job_id": job_id}})

    return _get


def _remote_shell_canary(
    base_url: str,
    token: str,
    *,
    command: str = "printf SUCCESS",
    cwd: str = "/root",
    timeout_ms: int = 30000,
    poll_seconds: float = 2.0,
    timeout_seconds: float = 120.0,
) -> dict[str, Any]:
    fabric = VMExecutionFabricV2()
    dispatch_fn = lambda _job: _remote_vm_request(  # noqa: E731
        base_url,
        token,
        {
            "action": "shell_exec",
            "input": {
                "shell_command": command,
                "cwd": cwd,
                "stdin": "",
                "script": "",
                "background": False,
                "env": {},
                "timeout_ms": timeout_ms,
                "note": "vm-execution-fabric-v2 canary",
            },
        },
    )
    return fabric.execute_vm(
        {"command": "shell_exec"},
        dispatch_fn,
        _remote_get_fn(base_url, token),
        sleep_fn=time.sleep,
        poll_seconds=poll_seconds,
        timeout_seconds=timeout_seconds,
        success_marker="SUCCESS",
    )


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VM Execution Fabric v2 helper")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    poll = sub.add_parser("poll", help="Poll a remote vmRouter job until terminal state")
    poll.add_argument("--base-url", required=True)
    poll.add_argument("--token", default="")
    poll.add_argument("--job-id", required=True)
    poll.add_argument("--poll-seconds", type=float, default=2.0)
    poll.add_argument("--timeout-seconds", type=float, default=600.0)

    canary = sub.add_parser("canary", help="Run a harmless remote shell_exec canary")
    canary.add_argument("--base-url", required=True)
    canary.add_argument("--token", default="")
    canary.add_argument("--shell-command", default="printf SUCCESS")
    canary.add_argument("--cwd", default="/root")
    canary.add_argument("--timeout-ms", type=int, default=30000)
    canary.add_argument("--poll-seconds", type=float, default=2.0)
    canary.add_argument("--timeout-seconds", type=float, default=120.0)

    args = parser.parse_args(argv)
    if args.subcommand == "poll":
        fabric = VMExecutionFabricV2()
        response = fabric.wait_for_completion(
            args.job_id,
            _remote_get_fn(args.base_url, args.token),
            sleep_fn=time.sleep,
            poll_seconds=args.poll_seconds,
            timeout_seconds=args.timeout_seconds,
        )
        print(json.dumps(response, indent=2, sort_keys=True))
        return 0

    if args.subcommand == "canary":
        response = _remote_shell_canary(
            args.base_url,
            args.token,
            command=args.shell_command,
            cwd=args.cwd,
            timeout_ms=args.timeout_ms,
            poll_seconds=args.poll_seconds,
            timeout_seconds=args.timeout_seconds,
        )
        print(json.dumps(response, indent=2, sort_keys=True))
        return 0

    raise SystemExit(f"unknown command: {args.subcommand}")


if __name__ == "__main__":
    sys.exit(_cli())


__all__ = ["VMExecutionFabricV2"]

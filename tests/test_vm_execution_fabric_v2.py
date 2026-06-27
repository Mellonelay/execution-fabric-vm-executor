import importlib.util
import io
import pathlib
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "vm_execution_fabric_v2.py"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load_module():
    spec = importlib.util.spec_from_file_location("vm_execution_fabric_v2", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class VmExecutionFabricV2Tests(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_wait_for_completion_blocks_until_terminal_state(self):
        fabric = self.mod.VMExecutionFabricV2()
        calls = []

        def get_job(job_id):
            calls.append(job_id)
            states = [
                {"ok": True, "job": {"id": job_id, "status": "pending"}},
                {"ok": True, "job": {"id": job_id, "status": "running"}},
                {
                    "ok": True,
                    "job": {
                        "id": job_id,
                        "status": "completed",
                        "result_json": '{"returncode":0,"stdout":"SUCCESS"}',
                    },
                },
            ]
            return states[len(calls) - 1]

        result = fabric.wait_for_completion(
            "job-123",
            get_job,
            sleep_fn=lambda _seconds: None,
            poll_seconds=0,
            timeout_seconds=5,
        )

        self.assertEqual(result["job"]["status"], "completed")
        self.assertEqual(len(calls), 3)

    def test_execute_vm_rejects_unverified_terminal_result(self):
        fabric = self.mod.VMExecutionFabricV2()

        def dispatch_job(job):
            return {"ok": True, "job_id": "job-456"}

        def get_job(job_id):
            return {
                "ok": True,
                "job": {
                    "id": job_id,
                    "status": "completed",
                    "result_json": '{"returncode":0,"stdout":"done"}',
                },
            }

        with self.assertRaisesRegex(RuntimeError, "QA_FAILED"):
            fabric.execute_vm(
                {"command": "shell_exec"},
                dispatch_job,
                get_job,
                sleep_fn=lambda _seconds: None,
                poll_seconds=0,
                timeout_seconds=5,
            )

    def test_cli_canary_uses_shell_command_argument(self):
        captured = {}

        def fake_canary(base_url, token, **kwargs):
            captured["base_url"] = base_url
            captured["token"] = token
            captured.update(kwargs)
            return {"ok": True, "job_id": "job-789", "job": {"status": "completed"}}

        with mock.patch.object(self.mod, "_remote_shell_canary", side_effect=fake_canary):
            with redirect_stdout(io.StringIO()) as stdout:
                exit_code = self.mod._cli(
                    [
                        "canary",
                        "--base-url",
                        "https://worker.example",
                        "--token",
                        "token-123",
                        "--shell-command",
                        "printf TEST",
                        "--cwd",
                        "/tmp",
                        "--timeout-ms",
                        "12345",
                    ]
                )

        self.assertEqual(exit_code, 0)
        self.assertEqual(captured["base_url"], "https://worker.example")
        self.assertEqual(captured["token"], "token-123")
        self.assertEqual(captured["command"], "printf TEST")
        self.assertEqual(captured["cwd"], "/tmp")
        self.assertEqual(captured["timeout_ms"], 12345)
        self.assertIn('"job_id": "job-789"', stdout.getvalue())


if __name__ == "__main__":
    unittest.main()

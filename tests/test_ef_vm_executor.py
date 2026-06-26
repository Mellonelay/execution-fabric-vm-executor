import importlib.util
import json
import pathlib
import sys
import threading
import time
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "ef-vm-executor.py"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load_module():
    spec = importlib.util.spec_from_file_location("ef_vm_executor", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class VmExecutorShellExecTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()

    def test_run_shell_honors_env_and_stdin(self):
        result = self.mod.run_shell(
            "shell_exec",
            "read line; printf '%s|%s' \"$FOO\" \"$line\"",
            cwd="/root",
            stdin_text="hello\n",
            env={"FOO": "bar"},
            timeout=10,
        )
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(result["stdout"], "bar|hello")
        self.assertEqual(result["stderr"], "")

    def test_execute_job_uses_script_field(self):
        job = {
            "id": "job-script",
            "command": "shell_exec",
            "payload_json": json.dumps(
                {
                    "command": "shell_exec",
                    "args": {
                        "script": "printf '%s' \"$FOO\"",
                        "env": {"FOO": "script-ok"},
                        "timeout": 10,
                    },
                }
            ),
        }
        status, result, error = self.mod.execute_job(job)
        self.assertEqual(status, "completed")
        self.assertIsNone(error)
        self.assertEqual(result["stdout"], "script-ok")

    def test_background_shell_exec_completes_asynchronously(self):
        calls = []
        lock = threading.Lock()

        def fake_post(path, payload):
            with lock:
                calls.append((path, payload))
            return {"ok": True}

        original_post = self.mod.post
        self.mod.post = fake_post
        try:
            result = self.mod.launch_background_shell(
                "job-bg",
                "shell_exec",
                "sleep 0.1; printf done",
                timeout=5,
                cwd="/root",
            )
            self.assertTrue(result["background"])
            self.assertEqual(result["job_id"], "job-bg")

            deadline = time.time() + 10
            while time.time() < deadline:
                with lock:
                    if calls:
                        break
                time.sleep(0.05)

            with lock:
                self.assertTrue(calls, "background completion callback was not invoked")
                path, payload = calls[0]

            self.assertEqual(path, "/vm/jobs/complete")
            self.assertEqual(payload["job_id"], "job-bg")
            self.assertEqual(payload["status"], "completed")
            self.assertEqual(payload["result"]["stdout"], "done")
            self.assertEqual(payload["result"]["returncode"], 0)
        finally:
            self.mod.post = original_post

    def test_execute_job_background_returns_running(self):
        job = {
            "id": "job-background",
            "command": "shell_exec",
            "payload_json": json.dumps(
                {
                    "command": "shell_exec",
                    "args": {
                        "script": "sleep 0.1; printf background",
                        "background": True,
                        "timeout": 5,
                    },
                }
            ),
        }

        status, result, error = self.mod.execute_job(job)
        self.assertEqual(status, "running")
        self.assertIsNone(error)
        self.assertTrue(result["background"])
        self.assertEqual(result["job_id"], "job-background")


if __name__ == "__main__":
    unittest.main()

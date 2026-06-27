import pathlib
import subprocess
import sys
import tempfile
import json
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class ExecutionAuditCliTests(unittest.TestCase):
    def test_cli_help_runs(self):
        proc = subprocess.run(
            [sys.executable, "-m", "execution_audit.cli", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("append", proc.stdout)
        self.assertIn("validate", proc.stdout)

    def test_cli_append_list_trace_validate_round_trip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            append = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "execution_audit.cli",
                    "append",
                    "--type",
                    "router.call",
                    "--source",
                    "vmRouter",
                    "--trace-id",
                    "trace-123",
                    "--payload-json",
                    '{"stdout":"SUCCESS","token":"secret"}',
                    "--audit-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(append.returncode, 0)
            stored = json.loads(append.stdout)
            self.assertEqual(stored["trace_id"], "trace-123")
            self.assertEqual(stored["payload"]["stdout"], "SUCCESS")
            self.assertNotEqual(stored["payload"]["token"], "secret")

            listing = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "execution_audit.cli",
                    "list",
                    "--audit-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(listing.returncode, 0)
            self.assertIn("trace-123", listing.stdout)

            trace = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "execution_audit.cli",
                    "trace",
                    "--trace-id",
                    "trace-123",
                    "--audit-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(trace.returncode, 0)
            self.assertIn("router.call", trace.stdout)

            validate = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "execution_audit.cli",
                    "validate",
                    "--audit-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(validate.returncode, 0)
            self.assertIn('"ok": true', validate.stdout)


if __name__ == "__main__":
    unittest.main()

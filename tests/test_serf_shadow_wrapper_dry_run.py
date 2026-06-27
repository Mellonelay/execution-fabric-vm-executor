import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "serf-adapter" / "bin" / "run-three-turn-regression-with-state.sh"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class SerfShadowWrapperDryRunTests(unittest.TestCase):
    def test_dry_run_creates_state_and_audit_without_live_router(self):
        with tempfile.TemporaryDirectory() as state_dir, tempfile.TemporaryDirectory() as audit_dir:
            proc = subprocess.run(
                [
                    "bash",
                    str(SCRIPT),
                    "--dry-run",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                env={
                    "PATH": os.environ.get("PATH", ""),
                    "SERF_STATE_DIR": state_dir,
                    "EXECUTION_AUDIT_DIR": audit_dir,
                    "SERF_SHADOW_DRY_RUN": "1",
                },
            )

            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("runner_job_id=", proc.stdout)
            self.assertNotIn("serf_job_id=", proc.stdout)
            self.assertIn('"mode": "dry-run"', proc.stdout)

            report = json.loads(proc.stdout)
            self.assertEqual(report["state_dir"], state_dir)
            self.assertEqual(report["audit_dir"], audit_dir)
            self.assertEqual(report["validation_step_state"], "completed")
            self.assertEqual(report["vm_step_state"], "pending")
            self.assertTrue(report["checks"]["audit_written"])
            self.assertTrue(report["checks"]["vm_step_not_completed"])

            workflow_files = list((pathlib.Path(state_dir) / "workflows").glob("*.json"))
            audit_files = list((pathlib.Path(audit_dir)).glob("*.jsonl"))
            self.assertTrue(workflow_files)
            self.assertTrue(audit_files)

            workflow = json.loads(workflow_files[0].read_text())
            step_states = {step["step_id"]: step["state"] for step in workflow["steps"]}
            self.assertEqual(step_states["dry-run-validation"], "completed")
            self.assertEqual(step_states["vm-backed-execution"], "pending")


if __name__ == "__main__":
    unittest.main()

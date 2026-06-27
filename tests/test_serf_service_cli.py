import pathlib
import json
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class SerfServiceCliTests(unittest.TestCase):
    def test_cli_help_runs(self):
        proc = subprocess.run(
            [sys.executable, "-m", "serf_service.cli", "--help"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0)
        self.assertIn("create-workflow", proc.stdout)
        self.assertIn("recover", proc.stdout)

    def test_cli_create_status_list_recover_with_temp_state_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            create = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "serf_service.cli",
                    "create-workflow",
                    "--workflow-type",
                    "regression",
                    "--state-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(create.returncode, 0)
            workflow_id = json.loads(create.stdout)["workflow"]["workflow_id"]

            status = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "serf_service.cli",
                    "status",
                    "--workflow-id",
                    workflow_id,
                    "--state-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(status.returncode, 0)
            self.assertIn(workflow_id, status.stdout)

            listing = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "serf_service.cli",
                    "list",
                    "--state-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(listing.returncode, 0)
            self.assertIn(workflow_id, listing.stdout)

            recover = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "serf_service.cli",
                    "recover",
                    "--state-dir",
                    tmpdir,
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(recover.returncode, 0)
            self.assertIn(workflow_id, recover.stdout)


if __name__ == "__main__":
    unittest.main()

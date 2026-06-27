import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class SerfServiceStateStoreTests(unittest.TestCase):
    def test_workflow_lifecycle_and_primary_vm_guard(self):
        from serf_service.state_store import (
            add_step,
            attach_vm_job,
            create_workflow,
            load_workflow,
            mark_step_terminal,
            update_workflow_status,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            workflow = create_workflow(tmpdir, workflow_type="regression")
            add_step(tmpdir, workflow["workflow_id"], step_id="step-1", name="canary")
            attach_vm_job(tmpdir, workflow["workflow_id"], "step-1", "job-1")
            mark_step_terminal(
                tmpdir,
                workflow["workflow_id"],
                "step-1",
                vm_job_id="job-1",
                state="completed",
                returncode=0,
                stdout_summary="SUCCESS",
                stderr_summary="",
            )
            update_workflow_status(tmpdir, workflow["workflow_id"], "completed")
            loaded = load_workflow(tmpdir, workflow["workflow_id"])

        self.assertEqual(loaded["status"], "completed")
        self.assertEqual(loaded["steps"][0]["state"], "completed")
        self.assertEqual(loaded["steps"][0]["vm_id"], "primary")

    def test_rejects_non_primary_vm_id(self):
        from serf_service.state_store import create_workflow, add_step

        with tempfile.TemporaryDirectory() as tmpdir:
            workflow = create_workflow(tmpdir, workflow_type="regression")
            with self.assertRaisesRegex(ValueError, "primary"):
                add_step(
                    tmpdir,
                    workflow["workflow_id"],
                    step_id="step-1",
                    name="canary",
                    vm_id="secondary",
                )


if __name__ == "__main__":
    unittest.main()

import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class SerfNoFakeCompletionTests(unittest.TestCase):
    def test_pending_or_created_job_does_not_complete_step(self):
        from serf_service.state_store import create_workflow, add_step, attach_vm_job, load_workflow

        with tempfile.TemporaryDirectory() as tmpdir:
            workflow = create_workflow(tmpdir, workflow_type="regression")
            add_step(tmpdir, workflow["workflow_id"], step_id="step-1", name="canary")
            attach_vm_job(tmpdir, workflow["workflow_id"], "step-1", "job-1")
            loaded = load_workflow(tmpdir, workflow["workflow_id"])

        self.assertEqual(loaded["steps"][0]["state"], "attached")
        self.assertNotEqual(loaded["steps"][0]["state"], "completed")


if __name__ == "__main__":
    unittest.main()

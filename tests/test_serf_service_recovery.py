import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class SerfServiceRecoveryTests(unittest.TestCase):
    def test_recovery_finds_incomplete_workflows(self):
        from serf_service.state_store import create_workflow, add_step, attach_vm_job
        from serf_service.recovery import find_orphans, recover_incomplete_workflows

        with tempfile.TemporaryDirectory() as tmpdir:
            workflow = create_workflow(tmpdir, workflow_type="regression")
            add_step(tmpdir, workflow["workflow_id"], step_id="step-1", name="canary")
            attach_vm_job(tmpdir, workflow["workflow_id"], "step-1", "job-missing")
            orphans = find_orphans(tmpdir, vm_ledger_jobs=[])
            recovered = recover_incomplete_workflows(tmpdir)

        self.assertTrue(orphans)
        self.assertTrue(recovered)


if __name__ == "__main__":
    unittest.main()

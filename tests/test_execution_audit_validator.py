import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class ExecutionAuditValidatorTests(unittest.TestCase):
    def test_validate_trace_consistency_passes_valid_trace(self):
        from execution_audit.events import create_event
        from execution_audit.writer import append_event, read_events
        from execution_audit.validator import validate_trace_consistency

        with tempfile.TemporaryDirectory() as tmpdir:
            append_event(
                create_event(
                    type="vm.execution.started",
                    source="vmRouter",
                    trace_id="trace-123",
                    actor="codex",
                    payload={"job_id": "job-1"},
                ),
                audit_dir=tmpdir,
            )
            append_event(
                create_event(
                    type="vm.execution.completed",
                    source="vmRouter",
                    trace_id="trace-123",
                    actor="codex",
                    payload={"job_id": "job-1", "returncode": 0},
                ),
                audit_dir=tmpdir,
            )
            events = read_events(audit_dir=tmpdir)

        result = validate_trace_consistency(events)
        self.assertTrue(result["ok"])

    def test_validate_trace_consistency_rejects_missing_terminal_event(self):
        from execution_audit.events import create_event
        from execution_audit.validator import validate_trace_consistency

        events = [
            create_event(
                type="vm.execution.started",
                source="vmRouter",
                trace_id="trace-123",
                actor="codex",
                payload={"job_id": "job-1"},
            )
        ]

        result = validate_trace_consistency(events, strict=True)
        self.assertFalse(result["ok"])
        self.assertIn("terminal", result["error"])


if __name__ == "__main__":
    unittest.main()

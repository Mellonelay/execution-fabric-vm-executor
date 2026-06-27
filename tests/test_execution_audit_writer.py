import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class ExecutionAuditWriterTests(unittest.TestCase):
    def test_append_event_links_previous_event_hash(self):
        from execution_audit.events import create_event
        from execution_audit.writer import append_event, read_events

        with tempfile.TemporaryDirectory() as tmpdir:
            first = create_event(
                type="router.call",
                source="vmRouter",
                trace_id="trace-123",
                actor="codex",
                payload={"action": "executor_status"},
            )
            second = create_event(
                type="router.response",
                source="vmRouter",
                trace_id="trace-123",
                actor="codex",
                payload={"ok": True},
            )
            first_written = append_event(first, audit_dir=tmpdir)
            second_written = append_event(second, audit_dir=tmpdir)
            events = read_events(audit_dir=tmpdir)

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["event_hash"], first_written["event_hash"])
        self.assertEqual(events[1]["previous_event_hash"], first_written["event_hash"])
        self.assertEqual(events[1]["event_hash"], second_written["event_hash"])


if __name__ == "__main__":
    unittest.main()

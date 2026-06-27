import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class ExecutionAuditEventsTests(unittest.TestCase):
    def test_create_event_has_required_fields_and_hash(self):
        from execution_audit.events import create_event

        event = create_event(
            type="router.call",
            source="vmRouter",
            trace_id="trace-123",
            actor="codex",
            payload={"message": "hello"},
        )

        self.assertEqual(event["type"], "router.call")
        self.assertEqual(event["source"], "vmRouter")
        self.assertEqual(event["trace_id"], "trace-123")
        self.assertEqual(event["actor"], "codex")
        self.assertIn("event_id", event)
        self.assertIn("timestamp", event)
        self.assertIn("schema_version", event)
        self.assertIn("event_hash", event)
        self.assertEqual(event["vm_id"], "primary")

    def test_create_event_redacts_secret_like_payload_values(self):
        from execution_audit.events import create_event

        event = create_event(
            type="router.response",
            source="vmRouter",
            trace_id="trace-123",
            actor="codex",
            payload={"token": "super-secret-token", "stdout": "SUCCESS"},
        )

        payload = event["payload"]
        self.assertNotEqual(payload["token"], "super-secret-token")
        self.assertEqual(payload["stdout"], "SUCCESS")


if __name__ == "__main__":
    unittest.main()

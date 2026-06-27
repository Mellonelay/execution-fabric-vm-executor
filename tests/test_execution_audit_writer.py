import pathlib
import os
import sys
import tempfile
import unittest
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class ExecutionAuditWriterTests(unittest.TestCase):
    def test_resolve_audit_dir_prefers_explicit_argument(self):
        from execution_audit.writer import resolve_audit_dir

        with tempfile.TemporaryDirectory() as state_dir, tempfile.TemporaryDirectory() as explicit_audit, tempfile.TemporaryDirectory() as env_state_dir, tempfile.TemporaryDirectory() as env_audit_dir:
            with mock.patch.dict(
                os.environ,
                {"SERF_STATE_DIR": env_state_dir, "EXECUTION_AUDIT_DIR": env_audit_dir},
                clear=True,
            ):
                resolved = resolve_audit_dir(state_dir=state_dir, audit_dir=explicit_audit)

        self.assertEqual(resolved, pathlib.Path(explicit_audit))

    def test_resolve_audit_dir_prefers_execution_audit_dir_over_serf_state_dir(self):
        from execution_audit.writer import resolve_audit_dir

        with tempfile.TemporaryDirectory() as state_dir, tempfile.TemporaryDirectory() as env_state_dir, tempfile.TemporaryDirectory() as env_audit_dir:
            with mock.patch.dict(
                os.environ,
                {"SERF_STATE_DIR": env_state_dir, "EXECUTION_AUDIT_DIR": env_audit_dir},
                clear=True,
            ):
                resolved = resolve_audit_dir(state_dir=state_dir)

        self.assertEqual(resolved, pathlib.Path(env_audit_dir))

    def test_resolve_audit_dir_uses_serf_state_dir_audit_when_execution_audit_dir_absent(self):
        from execution_audit.writer import resolve_audit_dir

        with tempfile.TemporaryDirectory() as state_dir, tempfile.TemporaryDirectory() as env_state_dir:
            with mock.patch.dict(os.environ, {"SERF_STATE_DIR": env_state_dir}, clear=True):
                resolved = resolve_audit_dir(state_dir=state_dir)

        self.assertEqual(resolved, pathlib.Path(env_state_dir) / "audit")

    def test_append_event_uses_state_dir_audit_fallback_in_tests(self):
        from execution_audit.events import create_event
        from execution_audit.writer import append_event, read_events

        with tempfile.TemporaryDirectory() as state_dir:
            with mock.patch.dict(os.environ, {}, clear=True):
                stored = append_event(
                    create_event(
                        type="router.call",
                        source="vmRouter",
                        trace_id="trace-state-fallback",
                        actor="codex",
                        payload={"action": "executor_status"},
                    ),
                    state_dir=state_dir,
                )
                events = read_events(state_dir=state_dir)
                audit_file = pathlib.Path(state_dir) / "audit" / "events.jsonl"
                self.assertTrue(audit_file.exists())
                self.assertEqual(events[0]["event_hash"], stored["event_hash"])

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

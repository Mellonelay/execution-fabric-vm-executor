import pathlib
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class ExecutionAuditRedactionTests(unittest.TestCase):
    def test_redact_payload_masks_token_like_values(self):
        from execution_audit.redaction import redact_payload

        redacted = redact_payload(
            {
                "token": "abc123secret",
                "api_key": "sk-test-123",
                "nested": {"password": "hunter2"},
                "stdout": "SUCCESS",
            }
        )

        self.assertNotEqual(redacted["token"], "abc123secret")
        self.assertNotEqual(redacted["api_key"], "sk-test-123")
        self.assertNotEqual(redacted["nested"]["password"], "hunter2")
        self.assertEqual(redacted["stdout"], "SUCCESS")


if __name__ == "__main__":
    unittest.main()

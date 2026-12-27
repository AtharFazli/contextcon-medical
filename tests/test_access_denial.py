import json
import tempfile
import unittest
from pathlib import Path

from app.agents import FakeClient, Runner
from app.config import Config, ConfigError


class AccessDenialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "records.jsonl")
        self.config = Config(api_key="test", packs={"clinical": "c", "pharmacy": "p", "billing": "b"})

    def test_denied_attempt_never_reaches_client(self):
        client = FakeClient({"billing"})
        runner = Runner(self.config, client, self.path)
        runner.start("deny-1")
        record = runner.billing_request_clinical("PAT-002", "clinical")
        self.assertEqual(record["status"], "denied")
        self.assertEqual(record["blocked_level"], "clinical")
        self.assertEqual(record["decision"], "refusal")
        self.assertEqual(record["unknown"]["kind"], None)
        self.assertEqual(client.calls, [])

    def test_unknown_journey_is_rejected(self):
        with self.assertRaises(ConfigError):
            self.config.packs_for_journey("surgery")

    def test_allowed_pack_calls_once(self):
        client = FakeClient({"clinical", "pharmacy", "billing"})
        runner = Runner(self.config, client, self.path)
        runner.start("allow-1")
        runner.reconcile("PAT-002")
        self.assertEqual(len(client.calls), 2)

    def test_denied_attempt_is_recorded_with_attempt_id(self):
        client = FakeClient({"billing"})
        runner = Runner(self.config, client, self.path)
        runner.start("deny-2")
        record = runner.billing_request_clinical("PAT-002", "clinical")
        lines = Path(self.path).read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["attempt_id"], record["attempt_id"])


if __name__ == "__main__":
    unittest.main()
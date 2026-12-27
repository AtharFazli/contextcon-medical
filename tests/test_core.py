import json
import tempfile
import unittest
from pathlib import Path

from app.agents import FakeClient, Runner
from app.config import Config
from app.explain import render


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = str(Path(self.tmp.name) / "records.jsonl")
        self.config = Config(api_key="test", packs={"clinical": "c", "pharmacy": "p", "billing": "b"})

    def test_billing_clinical_denied_without_client_call(self):
        client = FakeClient({"billing"})
        runner = Runner(self.config, client, self.path)
        runner.start("r1")
        record = runner.billing_request_clinical("PAT-002", "clinical")
        self.assertEqual(record["status"], "denied")
        self.assertEqual(record["blocked_level"], "clinical")
        self.assertEqual(record["decision"], "refusal")
        self.assertEqual(record["correlation_id"], record["attempt_id"])
        self.assertIsNone(record["unknown"]["kind"])
        self.assertEqual(client.calls, [], "denied attempt must not reach the client")

    def test_reconciliation_two_packs_in_order(self):
        client = FakeClient({"clinical", "pharmacy"})
        runner = Runner(self.config, client, self.path)
        runner.start("r2")
        records = runner.reconcile("PAT-002")
        self.assertEqual([r["packs"][0] for r in records], ["clinical", "pharmacy"])
        self.assertEqual([r["agent"] for r in records], ["reconciliation", "reconciliation"])

    def test_denial_is_not_an_unknown(self):
        client = FakeClient({"billing"})
        runner = Runner(self.config, client, self.path)
        runner.start("r3")
        runner.billing_request_clinical("PAT-002", "clinical")
        text = render(runner.records)
        self.assertIn("not permitted", text)
        self.assertIn("none", text)

    def test_not_found_is_unknown(self):
        client = FakeClient(
            {"clinical"},
            {("clinical", "summarize PAT-001 encounter notes and labs"): {"evidence_ids": []}},
        )
        runner = Runner(self.config, client, self.path)
        runner.start("r4")
        runner.summarize("PAT-001")
        record = runner.records[-1]
        self.assertEqual(record["status"], "ok")
        self.assertEqual(record["unknown"]["kind"], "not_found")
        self.assertIn("no evidence", render(runner.records))

    def test_records_persist_per_attempt(self):
        client = FakeClient({"clinical", "pharmacy", "billing"})
        runner = Runner(self.config, client, self.path)
        runner.start("r5")
        runner.summarize("PAT-001")
        runner.reconcile("PAT-001")
        runner.billing_lookup("PAT-001")
        self.assertEqual(len(Path(self.path).read_text().splitlines()), 4)
        self.assertTrue(all("schema_version" in json.loads(line) for line in Path(self.path).read_text().splitlines()))


if __name__ == "__main__":
    unittest.main()
import json
import os
import tempfile
import unittest
from pathlib import Path

from app.agents import Runner
from app.config import Config
from app.meko_client import MekoClient, load_api_key

ROOT = Path(__file__).resolve().parent.parent


def packs_from_env() -> dict[str, str]:
    packs = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("MEKO_DATAPACK_"):
            key, value = line.split("=", 1)
            packs[key.split("_", 2)[2].lower()] = value.strip()
    return packs


@unittest.skipUnless(load_api_key(), "no MEKO_API_KEY")
class LiveDenialTests(unittest.TestCase):
    def test_billing_clinical_denied_before_any_live_call(self):
        class Counting(MekoClient):
            def __init__(self):
                super().__init__(load_api_key())
                self.calls = 0

            def lookup(self, pack, query):
                self.calls += 1
                return {"status": "ok", "evidence_ids": ["x"]}

        with tempfile.TemporaryDirectory() as tmp:
            client = Counting()
            runner = Runner(Config(api_key="test", packs=packs_from_env()), client,
                            str(Path(tmp) / "records.jsonl"))
            runner.start("live-deny")
            record = runner.billing_request_clinical("PAT-002", "clinical")
        self.assertEqual(record["status"], "denied")
        self.assertEqual(record["blocked_level"], "clinical")
        self.assertEqual(client.calls, 0, "denied attempt must not reach Meko")


if __name__ == "__main__":
    unittest.main()
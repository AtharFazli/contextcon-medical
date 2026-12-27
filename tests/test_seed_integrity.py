import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.generate_seed import clinical_terms, verify  # noqa: E402


class SeedIntegrityTests(unittest.TestCase):
    def test_check_passes(self):
        result = subprocess.run(
            [sys.executable, "scripts/generate_seed.py", "--check"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("CHECK OK", result.stdout)

    def test_counts_and_statuses(self):
        records = json.loads((ROOT / "data/seed/records.json").read_text(encoding="utf-8"))
        self.assertEqual(len(records["patients"]), 3)
        self.assertEqual(len(records["notes"]), 12)
        self.assertEqual(len(records["labs"]), 8)
        self.assertEqual(len(records["prescriptions"]), 10)
        self.assertEqual(len(records["encounters"]), 12)
        statuses = {p["allergy_status"] for p in records["patients"]}
        self.assertEqual(statuses, {"recorded", "recorded_none", "not_recorded"})

    def test_billing_has_no_clinical_data(self):
        terms = clinical_terms(json.loads((ROOT / "data/seed/records.json").read_text(encoding="utf-8")))
        for path in (ROOT / "data/seed/knowledge/billing").glob("*"):
            text = path.read_text(encoding="utf-8").lower()
            hits = [term for term in terms if term in text]
            self.assertEqual(hits, [], f"{path.name} contains clinical data: {hits}")

    def test_billing_leak_with_drug_name_is_rejected(self):
        records = json.loads((ROOT / "data/seed/records.json").read_text(encoding="utf-8"))
        docs = [(Path("billing/leak.md"), "[SYNTHETIC DATA] patient takes metformin daily")]
        problems = verify(records, docs)
        self.assertTrue(any("metformin" in problem for problem in problems), problems)

    def test_service_descriptions_allowed(self):
        # "Lab panel review" and "Medication review" are service descriptions, not clinical data.
        codes = (ROOT / "data/seed/knowledge/billing/charge-codes.csv").read_text(encoding="utf-8")
        self.assertIn("Lab panel review", codes)
        self.assertIn("Medication review", codes)


if __name__ == "__main__":
    unittest.main()
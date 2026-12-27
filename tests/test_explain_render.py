import unittest

from app.explain import render


def record(status, packs=("clinical",), blocked=None, evidence=None, unknown_kind=None):
    return {
        "agent": "reconciliation",
        "tool": "knowledge_search",
        "packs": list(packs),
        "status": status,
        "blocked_level": blocked,
        "evidence_ids": evidence or [],
        "unknown": {"kind": unknown_kind, "detail": ""},
    }


class ExplainTests(unittest.TestCase):
    def test_denied_is_not_permitted(self):
        text = render([record("denied", blocked="clinical")])
        self.assertIn("not permitted: clinical", text)
        self.assertIn("stopped before that call", text)
        self.assertIn("no clinical data was returned", text)
        self.assertIn("none", text)

    def test_ok_with_evidence_has_no_unknown(self):
        text = render([record("ok", evidence=["lab-1"])])
        self.assertIn("retrieved", text)
        self.assertIn("none", text)

    def test_ok_without_evidence_is_unknown(self):
        text = render([record("ok", evidence=[], unknown_kind="not_found")])
        self.assertIn("no evidence", text)

    def test_error_is_could_not_complete(self):
        text = render([record("error")])
        self.assertIn("could not complete", text)


if __name__ == "__main__":
    unittest.main()
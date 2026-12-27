import hashlib
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def snapshot() -> str:
    digest = hashlib.sha256()
    for path in sorted([ROOT / "data/seed/records.json", *ROOT.glob("data/seed/knowledge/**/*")]):
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()


class DeterminismTests(unittest.TestCase):
    def test_generate_is_deterministic(self):
        before = snapshot()
        result = subprocess.run([sys.executable, "scripts/generate_seed.py"], cwd=ROOT,
                               capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        after = snapshot()
        self.assertEqual(before, after, "regeneration changed committed seed output")

    def test_check_is_stable(self):
        first = subprocess.run([sys.executable, "scripts/generate_seed.py", "--check"],
                              cwd=ROOT, capture_output=True, text=True)
        second = subprocess.run([sys.executable, "scripts/generate_seed.py", "--check"],
                               cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)


if __name__ == "__main__":
    unittest.main()
"""The committed English A2 JSON must equal what the builders produce
(edit the builder, run build_all.py, commit both). Stdlib unittest, no Django:
    python3 -m unittest discover -s tools/langcourse/en_a2 -p 'test_*.py'"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_all  # noqa: E402

REAL = os.path.join(HERE, "..", "..", "..", "backend", "core", "data", "courses", "en", "A2")


class BuildersMatchCommittedJson(unittest.TestCase):
    def test_committed_json_equals_builder_output(self):
        with tempfile.TemporaryDirectory() as out:
            build_all.build(out)
            built = sorted(f for f in os.listdir(out) if f.endswith(".json"))
            real = sorted(f for f in os.listdir(REAL) if f.endswith(".json"))
            self.assertEqual(built, real)
            for f in built:
                with open(os.path.join(out, f), encoding="utf-8") as a, open(os.path.join(REAL, f), encoding="utf-8") as b:
                    self.assertEqual(json.load(a), json.load(b), f + " differs: run tools/langcourse/en_a2/build_all.py")


if __name__ == "__main__":
    unittest.main()

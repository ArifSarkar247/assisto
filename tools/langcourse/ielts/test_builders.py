"""The committed IELTS-style preparation (P1) JSON must equal what the builders produce
(edit the builder, run build_all.py, commit both). Stdlib unittest, no Django:
    python3 -m unittest discover -s tools/langcourse/ielts -p 'test_*.py'
build_all is loaded from this folder by path (the A1 drift test has its own
build_all module, and both run in the same Django test process)."""
import importlib.util
import json
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("ielts_build_all", os.path.join(HERE, "build_all.py"))
build_all = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_all)

REAL = os.path.join(HERE, "..", "..", "..", "backend", "core", "data", "courses", "iel", "P1")


class BuildersMatchCommittedJson(unittest.TestCase):
    def test_committed_json_equals_builder_output(self):
        with tempfile.TemporaryDirectory() as out:
            build_all.build(out)
            built = sorted(f for f in os.listdir(out) if f.endswith(".json"))
            real = sorted(f for f in os.listdir(REAL) if f.endswith(".json"))
            self.assertEqual(built, real)
            for f in built:
                with open(os.path.join(out, f), encoding="utf-8") as a, open(os.path.join(REAL, f), encoding="utf-8") as b:
                    self.assertEqual(json.load(a), json.load(b), f + " differs: run tools/langcourse/ielts/build_all.py")


if __name__ == "__main__":
    unittest.main()

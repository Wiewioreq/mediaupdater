import json
from pathlib import Path
import tempfile
import unittest
from media_deploy import load_plan, run, apply_transfer


class MediaTests(unittest.TestCase):
    def test_preview_apply_and_repeat(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "source").mkdir()
            (root / "source" / "demo.txt").write_text("test")
            plan = root / "plan.json"
            plan.write_text(json.dumps({"source": "source", "endpoints": [{"directory": "dest"}]}))
            self.assertEqual(run(plan)[0]["status"], "planned")
            self.assertFalse((root / "dest").exists())
            self.assertEqual(run(plan, apply=True)[0]["status"], "copied")
            self.assertEqual((root / "dest" / "demo.txt").read_text(), "test")
            self.assertEqual(run(plan), [])
            (root / "source" / "demo.txt").write_text("updated")
            item = load_plan(plan)[0]
            (root / "dest" / "demo.txt").write_text("changed externally")
            with self.assertRaises(ValueError):
                apply_transfer(item)

    def test_overlapping_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "source").mkdir()
            plan = root / "plan.json"
            plan.write_text(json.dumps({"source": "source", "endpoints": [{"directory": "source/dest"}]}))
            with self.assertRaises(ValueError):
                load_plan(plan)


if __name__ == "__main__":
    unittest.main()

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from handout import Handout
from handout_import import describe, update


class ImportTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir=".")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch("handout.PROFILES", self.root / "handouts"))
        self.source = self.root / "lesson.pptx"
        self.source.write_bytes(b"lesson")
        self.delta = {
            "version": 1, "sha256": describe(self.source)["sha256"], "title": "論理学",
            "terms": [{"ja": "同一律", "zh": "同一律", "aliases": ["同一率"]}],
            "cards": [{"topic": "同一律", "page": 2, "text": "A + 0 = A", "triggers": ["同一律"]}],
        }

    def test_preview_and_repeat(self):
        self.assertFalse(update(self.source, self.delta)["written"])
        self.assertFalse((self.root / "handouts").exists())
        result = update(self.source, self.delta, apply=True)
        self.assertTrue(result["verified"])
        target = Path(result["profile"])
        original = target.read_bytes()
        self.assertFalse(update(self.source, self.delta, apply=True)["changed"])
        self.assertEqual(target.read_bytes(), original)
        self.delta["terms"][0]["aliases"].append("同一りつ")
        self.delta["cards"][0]["triggers"].append("A+0")
        change = update(self.source, self.delta, apply=True)
        self.assertEqual(change["added"], dict(terms=0, aliases=1, cards=0, triggers=1))
        self.assertIn("第 2 页", Handout.load(self.source).reference("同一りつ"))
        self.assertEqual(next((target.parent / "history").rglob("*.json")).read_bytes(), original)

    def test_conflicts_and_source_changes_are_atomic(self):
        target = Path(update(self.source, self.delta, apply=True)["profile"])
        original = target.read_bytes()
        for term in [{"ja": "同一律", "zh": "另一种译法"},
                     {"ja": "同一率", "zh": "其他"},
                     {"ja": "交換律", "zh": "交换律", "aliases": ["同一率"]}]:
            conflict = dict(self.delta, terms=[{"ja": "変数", "zh": "变量"}, term])
            with self.assertRaises(ValueError):
                update(self.source, conflict, apply=True)
        self.delta["cards"][0]["text"] = "A + 0 = 0"
        with self.assertRaises(ValueError):
            update(self.source, self.delta, apply=True)
        self.assertEqual(target.read_bytes(), original)
        self.source.write_bytes(b"new lecture")
        with self.assertRaises(ValueError):
            update(self.source, self.delta, apply=True)
        self.assertIsNone(describe(self.source)["existing"])

    def test_base_does_not_copy_page_references(self):
        update(self.source, self.delta, apply=True)
        second = self.root / "second.ppt"
        second.write_bytes(b"second")
        delta = dict(self.delta, title="第二讲", sha256=describe(second)["sha256"],
                     terms=[{"ja": "論理和", "zh": "逻辑或"}], cards=[])
        update(second, delta, base=self.source, apply=True)
        result = Handout.load(second)
        self.assertEqual(result.correct("同一率"), "同一律")
        self.assertIn("論理和", result.terms)
        self.assertEqual(result.cards, [])
        self.assertNotIn("論理和", Handout.load(self.source).terms)

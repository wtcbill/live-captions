import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from caption_buffer import Caption
from captions import SubtitleWindow
from handout import Handout


class HandoutTests(unittest.TestCase):
    def setUp(self):
        self.data = {
            "title": "逻辑",
            "terms": {
                "論理積": ["逻辑与"],
                "論理和": ["逻辑或", "ロンギア"],
                "補元": ["补元", "保限"],
                "同一律": ["同一律", "同一率"],
            },
            "cards": [
                ["補元", "补元律 · A × ¬A = 0", "A×Aの否定"],
                ["同一律", "同一律 · A + 0 = A", "同一律", "A+0"],
            ],
        }
        self.handout = Handout(self.data)

    def test_pdf_must_match_reviewed_profile(self):
        with TemporaryDirectory(dir=".") as tmp, patch("handout.PROFILES", Path(tmp)):
            path = Path(tmp) / "lecture.pdf"
            path.write_bytes(b"sample")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            profile = path.with_name(digest + ".json")
            profile.write_text(json.dumps(self.data), encoding="utf8")
            self.assertEqual(Handout.load(path).title, "逻辑")
            path.write_bytes(b"revised")
            with self.assertRaises(ValueError):
                Handout.load(path)

    def test_preserve_ordinary_adjective_and_unrelated_names(self):
        for text in ["論理的な考え方", "論理的に考える", "保限", "ロンギアさん"]:
            self.assertEqual(self.handout.correct(text), text)
        self.assertEqual(self.handout.correct("1と1の論理的は"), "1と1の論理積は")
        self.assertEqual(self.handout.correct("1と0のロンギアは"), "1と0の論理和は")

    def test_operators_negation_and_numeric_boundaries(self):
        self.assertIn("¬A", self.handout.reference("aかけるAの否定"))
        self.assertIn("同一律", self.handout.reference("Ａ プラス ゼロ"))
        for value in ["A + 01", "BA+0", "A×A", "A×Aの値"]:
            self.assertEqual(self.handout.reference(value), "")

    def test_context_and_raw_record_stay_separate(self):
        window = SubtitleWindow.__new__(SubtitleWindow)
        window.handout = self.handout
        window.source_records = {}
        window.waiting = []
        window.translator = Mock()
        window.reference_label = Mock()
        window.handout_start = 0
        window.paused = True
        item = Caption("同一率について")
        window.record_finished([item], 1)
        window.update_reference()
        window.reference_label.configure.assert_not_called()
        window.paused = False
        window.update_reference()
        self.assertIn("同一律", window.reference_label.configure.call_args.kwargs["text"])
        window.translate(item.text, "前文")
        self.assertEqual(window.source_records[item]["ja"], item.text)
        self.assertEqual(window.source_records[item]["corrected"], "同一律について")
        window.translator.translate.assert_called_once_with("同一律について", "前文\n术语：同一律＝同一律")
        window.source_records[item]["revised"] = True
        window.update_reference()
        window.reference_label.configure.assert_called_with(text="")

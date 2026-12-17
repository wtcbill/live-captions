import json
import queue
import tkinter as tk
import unittest
from collections import deque
from concurrent.futures import Future
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from caption_buffer import Caption, CaptionBuffer
from captions import SubtitleWindow
from handout import Handout


class LabelValue:
    def __init__(self, text=""):
        self.text = text

    def get(self):
        return self.text

    def set(self, text):
        self.text = text


class CaptionDisplayTests(unittest.TestCase):
    def setUp(self):
        window = self.window = SubtitleWindow.__new__(SubtitleWindow)
        window.root = Mock()
        window.caption_buffer = CaptionBuffer()
        window.events = queue.SimpleQueue()
        window.history = deque()
        window.waiting = deque(maxlen=4)
        window.minute_segments = {}
        window.source_records = {}
        window.source_dirty = False
        window.next_save = 0.0
        window.save_sources = Mock()
        window.refresh_history = Mock()
        window.update_summary = Mock()
        window.executor = Mock()
        window.local_input = False
        window.local_translation = False
        window.transcription_name = "Windows"
        window.source_state = "connected"
        window.source_error = ""
        window.context = ""
        window.generation = 0
        window.retry_after = 0
        window.last_error = ""
        window.warmup = None
        window.job = None
        window.preview_visible = True
        window.source = LabelValue("会場では撮影できます")
        window.translation = LabelValue("会场内可以拍摄")
        window.status = LabelValue()
        window.status_dot = Mock()
        window.caption_buffer.update(window.source.get(), 0)
        self.new_result = Future()
        window.executor.submit.return_value = self.new_result

    def receive(self, text, now, *, final=False):
        self.window.events.put({"state": "connected", "text": text, "final": final})
        with patch("captions.time.monotonic", return_value=now):
            self.window.tick()

    def test_revised_preview_is_hidden_while_replacement_is_translated(self):
        self.receive("会場では撮影できません。", 1)

        self.assertEqual(self.window.source.get(), "会場では撮影できません。")
        self.assertEqual(self.window.translation.get(), "")
        self.assertEqual(self.window.status.get(), "正在更新译文…")
        self.assertFalse(self.window.minute_segments)
        self.window.executor.submit.assert_called_once_with(
            self.window.translate, "会場では撮影できません。", "", None,
        )

        self.new_result.set_result("会场内不可拍摄")
        self.window.update_translation(2)
        self.assertEqual(self.window.translation.get(), "会场内不可拍摄")
        self.assertEqual(list(self.window.minute_segments.values()), ["会场内不可拍摄"])

    def test_additional_words_keep_the_existing_preview(self):
        self.receive("会場では撮影できますが、申請が必要です。", 1)

        self.assertEqual(self.window.translation.get(), "会场内可以拍摄")
        self.window.executor.submit.assert_called_once_with(
            self.window.translate, "会場では撮影できますが、申請が必要です。", "", None,
        )

    def test_handout_switch_invalidates_preview_and_preserves_queued_final(self):
        w = self.window
        w.models = {"transcription": "parakeet"}
        w.handout_button = Mock()
        w.reference_label = Mock()
        w.job = (Future(), w.source.get(), None, w.generation)
        w.set_handout(Handout(dict(title="ブール代数", terms={}, cards=[])))
        self.assertIn("公式纠错", w.handout_button.configure.call_args.kwargs["text"])
        self.assertEqual(w.translation.get(), "")
        self.assertNotEqual(w.generation, w.job[3])
        piece = Caption("a×aの飛定は0")
        w.record_finished([piece], 1)
        self.assertEqual(w.source_records[piece]["ja"], piece.text)
        self.assertEqual(w.source_records[piece]["corrected"], "a×¬aは0")
        selected = w.handout
        w.set_handout(None)
        self.assertIsNone(w.handout)
        w.job[0].set_result("旧译文")
        w.update_translation(2)
        self.assertEqual(w.translation.get(), "")
        w.executor.submit.assert_called_once_with(w.translate, piece.text, "", selected)

    def test_other_recognizers_keep_the_original_handout(self):
        w = self.window
        w.handout_button = Mock()
        w.reference_label = Mock()
        original = Handout(dict(title="ブール代数", terms={}, cards=[]))
        for engine in ("windows", "nemotron"):
            w.models = {"transcription": engine}
            w.set_handout(original)
            self.assertIs(w.handout, original)

    def test_exact_final_still_reuses_the_preview(self):
        self.receive("会場では撮影できます", 1, final=True)

        self.window.executor.submit.assert_not_called()
        self.assertEqual(list(self.window.minute_segments.values()), ["会场内可以拍摄"])

    def test_old_translation_cannot_return_after_a_rewrite(self):
        old_result = Future()
        text = self.window.source.get()
        self.window.job = (old_result, text, None, self.window.generation)

        self.receive("会場では撮影できません", 1)
        self.receive("会場では撮影できます", 2)
        old_result.set_result("旧译文")
        self.window.update_translation(2.1)

        self.assertEqual(self.window.translation.get(), "")

    def test_local_punctuation_and_rewritten_name_stay_provisional(self):
        window = self.window
        window.local_input = True
        window.caption_buffer = CaptionBuffer()
        window.preview_visible = False
        self.receive("田中さんです。", 1)
        window.executor.submit.assert_not_called()
        self.receive("山田さんです。", 2, final=True)
        self.receive("山田さんです。\n山田さんです。", 3, final=True)
        self.assertEqual([p.text for p in window.source_records],
                         ["山田さんです。", "山田さんです。"])

    def test_local_previews_require_agreement_and_limit_refreshes(self):
        buffer = CaptionBuffer()
        phrase = "この授業の課題について"
        buffer.update_local(phrase + "明日", False, 0)
        self.assertEqual(buffer.stable_preview(1), "")
        buffer.update_local(phrase + "金曜日に提出してください", False, 2)
        self.assertEqual(buffer.stable_preview(2), phrase)
        buffer.update_local(phrase + "金曜日に提出してくださいね", False, 3)
        self.assertEqual(buffer.stable_preview(3), "")
        self.assertEqual(buffer.stable_preview(4), phrase + "金曜日に提出してください")

    def test_sources_survive_queue_overflow_timeout_and_close(self):
        window = self.window
        window.local_input = True
        window.preview_visible = False
        window.reader = Mock()
        window.reader_thread = Mock()
        window.summary_executor = Mock()
        window.archive_minute = Mock()
        window.save_sources = SubtitleWindow.save_sources.__get__(window)
        with TemporaryDirectory(dir=".") as folder:
            window.archive_dir = Path(folder)
            for i in range(6):
                window.events.put(dict(state="connected", text=str(i), final=True))
            window.tick()
            self.new_result.set_exception(OSError("timeout"))
            window.tick()
            window.events.put(dict(state="connected", text="6", final=True))
            window.close()
            path = window.archive_dir / "source" / "recognized.json"
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual([r["ja"] for r in saved], list("0123456"))
            self.assertFalse(window.minute_segments)

    def test_disconnect_preserves_partial_without_committing_it(self):
        window = self.window
        window.events.put(dict(state="stopped", text=""))
        window.tick()
        self.assertFalse(window.preview_visible)
        self.assertEqual(len(window.source_records), 1)
        saved = next(iter(window.source_records.values()))
        self.assertTrue(saved["partial"])
        self.assertEqual(saved["ja"], "会場では撮影できます")
        self.assertFalse(window.minute_segments)
        window.save_sources.assert_called_once()

    def test_windows_revision_marks_original_in_source_log(self):
        self.receive("会場では撮影できます。", 1)
        self.receive("会場では撮影できません。", 2)
        original, replacement = self.window.source_records.values()
        self.assertTrue(original["revised"])
        self.assertNotIn("revised", replacement)
        self.assertEqual(replacement["ja"], "会場では撮影できません。")

    def test_pause_preserves_text_then_catches_up_without_joining_rows(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        root.withdraw()
        self.addCleanup(root.destroy)
        window = self.window
        window.paused = False
        window.rendered = []
        window.follow_button = Mock()
        window.history_text = tk.Text(root)
        window.refresh_history = SubtitleWindow.refresh_history.__get__(window)
        window.history.append((Caption("前文"), "第一句"))
        window.refresh_history()
        window.toggle_follow()
        window.finish_translation(Caption("撮影禁止"), "禁止拍摄")
        window.refresh_history()
        self.assertIn("可以拍摄", window.history_text.get("1.0", "end"))
        window.toggle_follow()
        self.assertEqual(window.history_text.get("1.0", "end-1c"),
                         "第一句\n前文\n禁止拍摄\n撮影禁止\n")


if __name__ == "__main__":
    unittest.main()

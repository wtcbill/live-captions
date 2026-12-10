import queue
import unittest
from collections import deque
from concurrent.futures import Future
from unittest.mock import Mock, patch

from caption_buffer import CaptionBuffer
from captions import SubtitleWindow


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
            self.window.translate, "会場では撮影できません。", "",
        )

        self.new_result.set_result("会场内不可拍摄")
        self.window.update_translation(2)
        self.assertEqual(self.window.translation.get(), "会场内不可拍摄")
        self.assertEqual(list(self.window.minute_segments.values()), ["会场内不可拍摄"])

    def test_additional_words_keep_the_existing_preview(self):
        self.receive("会場では撮影できますが、申請が必要です。", 1)

        self.assertEqual(self.window.translation.get(), "会场内可以拍摄")
        self.window.executor.submit.assert_called_once_with(
            self.window.translate, "会場では撮影できますが、申請が必要です。", "",
        )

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


if __name__ == "__main__":
    unittest.main()

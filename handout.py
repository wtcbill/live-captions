"""Local, opt-in lecture glossary and page references."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

PROFILES = Path(__file__).resolve().parent / ".runtime" / "handouts"
DOCUMENT_TYPES = {".pdf", ".ppt", ".pptx"}


def document_digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


class Handout:
    def __init__(self, data):
        self.title = data["title"]
        self.terms = data["terms"]
        self.cards = data["cards"]
        if not isinstance(self.title, str) or not isinstance(self.terms, dict):
            raise ValueError("讲义名称或词表格式错误")
        if not isinstance(self.cards, list):
            raise ValueError("公式格式错误")
        for row in [*self.terms.values(), *self.cards]:
            if not isinstance(row, list) or not row or not all(
                isinstance(s, str) and s.strip() for s in row
            ):
                raise ValueError("讲义内容格式错误")
        if any(len(card) < 3 for card in self.cards):
            raise ValueError("公式缺少匹配词")
        self.aliases = {
            alias: term for term, entries in self.terms.items() for alias in entries[1:]
        }

    @classmethod
    def load(cls, path):
        path = Path(path)
        if path.suffix.lower() in DOCUMENT_TYPES:
            digest = document_digest(path)
            path = PROFILES / (digest + ".json")
            if not path.is_file():
                raise ValueError("此讲义尚未配对，请先让 Agent 生成字幕词表，或选择讲义 JSON。")
        return cls(json.loads(path.read_text(encoding="utf-8-sig")))

    def correct(self, text):
        for alias, term in self.aliases.items():
            if term == "補元" and not re.search(r"否定|補元|プラス|[+×]", text):
                continue
            if term == "論理和" and not re.search(r"[01０１]|のところ|記号", text):
                continue
            text = text.replace(alias, term)
        if "論理積" in self.terms:
            # 論理的 is also an ordinary adjective. Only correct operand contexts.
            text = re.sub(r"(?<=[01０１]の)論理的(?=[はをが])", "論理積", text)
        if "同一律" in self.terms:
            text = re.sub(r"(?<=[a-cA-C])×る(?=1(?!\d))", "×", text)
        return text

    def translation_input(self, text, previous):
        corrected = self.correct(text)
        hints = [f"{term}＝{entries[0]}" for term, entries in self.terms.items()
                 if term in corrected]
        context = self.correct(previous)
        if hints:
            context = (context + "\n术语：" + "、".join(hints)).strip()
        return corrected, context

    def reference(self, text):
        compact = re.sub(r"\s+", "", unicodedata.normalize("NFKC", self.correct(text))).upper()
        compact = re.sub(r"プラス|足す|たす", "+", compact)
        compact = re.sub(r"(?<=[A-Z01])(?:掛ける|かける)|[⋅・*]", "×", compact)
        compact = compact.replace("ゼロ", "0")
        for _, label, *triggers in self.cards:
            for token in triggers:
                pattern = r"(?<![0-9A-Z])" + re.escape(token.upper()) + r"(?![0-9A-Z])"
                if re.search(pattern, compact):
                    return label
        return ""

"""Versioned, additive lecture profile writes for the caption client."""
import argparse
import hashlib
import json
import os
from contextlib import contextmanager, nullcontext
from copy import deepcopy
from pathlib import Path
from tempfile import NamedTemporaryFile

import handout


def describe(source):
    if source.suffix.lower() not in handout.DOCUMENT_TYPES:
        raise ValueError("请选择 PDF、PPT 或 PPTX 讲义")
    digest = handout.document_digest(source)
    target = handout.PROFILES / (digest + ".json")
    profile = None
    if target.exists():
        profile = json.loads(target.read_text(encoding="utf-8-sig"))
        handout.Handout(profile)
    return {"version": 1, "sha256": digest, "profile": str(target), "existing": profile}


def clean(value):
    if not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1 or "\x00" in value:
        raise ValueError("词条、译名、标题和提示必须是非空单行文字")
    return value.strip()


def strings(values):
    if not isinstance(values, list):
        raise ValueError("别名和触发词需使用数组")
    return list(dict.fromkeys(clean(value) for value in values))


def merge(existing, patch, inherited=None):
    if set(patch) != {"version", "sha256", "title", "terms", "cards"} or type(patch["version"]) is not int or patch["version"] != 1:
        raise ValueError("请使用版本 1 的讲义增量格式")
    title = clean(patch["title"])
    if not isinstance(patch["terms"], list) or not isinstance(patch["cards"], list):
        raise ValueError("terms 和 cards 必须是数组")
    result = deepcopy(existing) if existing is not None else {"title": title, "terms": {}, "cards": []}
    terms, cards = result["terms"], result["cards"]
    if title != result["title"]:
        raise ValueError("请保留原讲义标题：" + result["title"])
    owners = {word: ja for ja, row in terms.items() for word in [ja, *row[1:]]}

    def add_term(ja, zh, aliases):
        ja, zh = clean(ja), clean(zh)
        row = terms.setdefault(ja, [zh])
        if row[0] != zh:
            raise ValueError(f"{ja} 已校订为 {row[0]}，本次译名为 {zh}")
        for word in [ja, *strings(aliases)]:
            if owners.setdefault(word, ja) != ja:
                raise ValueError(f"{word} 已归属 {owners[word]}，不能再归属 {ja}")
            if word != ja and word not in row[1:]:
                row.append(word)

    if inherited:
        for ja, row in inherited.terms.items():
            add_term(ja, row[0], row[1:])
    for item in patch["terms"]:
        if not {"ja", "zh"} <= item.keys() <= {"ja", "zh", "aliases"}:
            raise ValueError("术语需要 ja、zh，aliases 可选")
        add_term(item["ja"], item["zh"], item.get("aliases", []))

    for item in patch["cards"]:
        if set(item) != {"topic", "page", "text", "triggers"}:
            raise ValueError("讲义提示需要 topic、page、text、triggers")
        page = item["page"]
        triggers = strings(item["triggers"])
        if type(page) is not int or page < 1 or not triggers:
            raise ValueError("页码应从 1 开始，至少需要一个触发词")
        topic = clean(item["topic"])
        label = f"第 {page} 页 · " + clean(item["text"])
        match = None
        for card in cards:
            if card[:2] == [topic, label]:
                match = card
            elif set(card[2:]).intersection(triggers):
                raise ValueError(f"触发词与已有讲义提示冲突：{card[1]}")
        if match is None:
            cards.append([topic, label, *triggers])
        else:
            match.extend(word for word in triggers if word not in match[2:])
    if not terms and not cards:
        raise ValueError("没有可导入的术语或提示")
    handout.Handout(result)
    return result


@contextmanager
def writer_lock():
    handout.PROFILES.mkdir(parents=True, exist_ok=True)
    with (handout.PROFILES / ".writer.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def publish(target, profile):
    with NamedTemporaryFile("w", dir=target.parent, encoding="utf-8", delete=False) as temp:
        pending = Path(temp.name)
        json.dump(profile, temp, ensure_ascii=False, indent=2)
        temp.flush()
        os.fsync(temp.fileno())
    try:
        handout.Handout.load(pending)
        if target.exists():
            original = target.read_bytes()
            backup = target.parent / "history" / target.stem / (hashlib.sha256(original).hexdigest() + ".json")
            backup.parent.mkdir(parents=True, exist_ok=True)
            if not backup.exists():
                backup.write_bytes(original)
            if backup.read_bytes() != original:
                raise ValueError("原词表备份校验失败")
        pending.replace(target)
    finally:
        pending.unlink(missing_ok=True)


def update(source, patch, *, base=None, apply=False):
    with writer_lock() if apply else nullcontext():
        info = describe(source)
        if info["sha256"] != patch.get("sha256"):
            raise ValueError("讲义摘要不匹配，请重新检查原件")
        old = info["existing"]
        profile = merge(old, patch, handout.Handout.load(base) if base else None)
        before = old or {"terms": {}, "cards": []}
        counts = {}
        for name, count in {
            "terms": lambda p: len(p["terms"]),
            "aliases": lambda p: sum(len(row)-1 for row in p["terms"].values()),
            "cards": lambda p: len(p["cards"]),
            "triggers": lambda p: sum(len(row)-2 for row in p["cards"]),
        }.items():
            counts[name] = count(profile) - count(before)
        changed = profile != old
        if apply and changed:
            publish(Path(info["profile"]), profile)
        if apply:
            loaded = handout.Handout.load(source)
            if (loaded.title != profile["title"] or loaded.terms != profile["terms"]
                    or loaded.cards != profile["cards"]):
                raise ValueError("字幕程序回读不一致")
        return {"profile": info["profile"], "added": counts, "changed": changed,
                "written": apply and changed, "verified": apply}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inspect", "preview", "apply"])
    parser.add_argument("source", type=Path)
    parser.add_argument("--patch", type=Path)
    parser.add_argument("--base", type=Path, help="仅继承同课术语与别名")
    args = parser.parse_args()
    try:
        if args.action == "inspect":
            result = describe(args.source)
        else:
            if not args.patch:
                parser.error("需要 --patch")
            patch = json.loads(args.patch.read_text(encoding="utf-8-sig"))
            result = update(args.source, patch, base=args.base, apply=args.action == "apply")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.exit(1, json.dumps({"error": str(error)}, ensure_ascii=False) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Parakeet corrections for the translation input of Boolean algebra handouts."""
import re

from handout import Handout


TERMS = {
    "公理": "公理", "証明": "证明", "交換律": "交换律", "補元律": "补元律",
    "有界律": "有界律", "結合律": "结合律", "二重否定律": "双重否定律",
    "べき等律": "幂等律", "吸収律": "吸收律", "ド・モルガンの法則": "德摩根律",
}

# Reuse reviewed page labels when possible. Never infer page numbers.
FORMULAS = (
    ("補元", "补元律　A + ¬A = 1　A × ¬A = 0", "A+¬A", "A×¬A", "補元律"),
    ("べき等律", "幂等律　A + A = A　A × A = A", "べき等律", "A+AはA", "A×AはA", "A+A=A", "A×A=A"),
    ("有界律", "有界律　A + 1 = 1　A × 0 = 0", "有界律", "A+1は1", "Aに0をかけたら"),
    ("結合律", "结合律　A + (B + C) = (A + B) + C", "結合法則", "結合律", "A+B+C"),
    ("結合律", "结合律　A × (B × C) = (A × B) × C", "A×B×C"),
    ("二重否定律", "双重否定　¬¬A = A", "二重否定律", "否定の否定"),
    ("ド・モルガンの法則", "德摩根律　¬(A×B) = ¬A+¬B　¬(A+B) = ¬A×¬B",
     "ド・モルガン", "¬A+¬B", "¬A×¬B"),
    ("分配律", "分配律　(A×B)+C = (A+C)×(B+C)", "(A×B)+C"),
)


def for_parakeet(handout: Handout) -> Handout:
    topics = set(handout.terms) | {card[0] for card in handout.cards}
    if not (
        "ブール代数" in topics or "ブール代数" in handout.title or "布尔代数" in handout.title
        or {"論理積", "論理和"} <= topics or {"補元", "同一律"} <= topics
    ):
        return handout

    terms = dict(handout.terms)
    for term, translation in TERMS.items():
        if term not in handout.aliases:
            terms.setdefault(term, [translation])
    equivalent = {"A×Aの否定": "A×¬A", "A+Aの否定": "A+¬A", "A×B+C": "(A×B)+C"}
    cards = []
    for topic, label, *triggers in handout.cards:
        aliases = [equivalent[t] for t in triggers if t in equivalent]
        cards.append([topic, label, *triggers, *aliases])
    for topic, formula, *triggers in FORMULAS:
        cards.append([topic, "公式提示 · " + formula, *triggers])
    return ParakeetLogicHandout(dict(title=handout.title, terms=terms, cards=cards))


def correct_laws(text):
    text = re.sub(r"(?:抗議|講義|公義|合理|脳理|口利|公利)(?=から導)", "公理", text)
    text = re.sub(r"(?:透明|照明)(?=できる|することができ)", "証明", text)
    text = re.sub(r"(?<=ことを)表明(?=できる|することができ)", "証明", text)
    if "数学" in text:
        text = text.replace("照明って", "証明って")
    if re.search("同一律|分配律|基本法則|交換律", text):
        text = re.sub("交[還換]率", "交換律", text).replace("分配率", "分配律")
        text = re.sub("保[源元原]率|補[元原]率", "補元律", text)
    text = re.sub(r"^(?:結合率|合結率)(?=[。、「]|使えば|を使|$)", "結合律", text)
    text = re.sub(r"(?<=っていうのが)分配率(?=なんで|です)", "分配律", text)
    text = re.sub(r"(?:2|二)重否定[率時ジ](?=、|って|という|。|$)", "二重否定律", text)
    return re.sub("ド[・ー]?モルガンの法則", "ド・モルガンの法則", text)


LEFT = r"(?i)(?<![a-z0-9])"
RIGHT = r"(?![a-z0-9])"


def correct_operators(text):
    # Look ahead to allow chained operators. Do not split identifiers or numbers.
    for spoken, symbol in ((r"プラス|\+ラス|\+ス|たす|足す", "+"), (r"掛ける|かける|×る|[x×]", "×")):
        text = re.sub(LEFT + r"([abc01])\s*(?:" + spoken + r")\s*(?=[abc01]" + RIGHT + ")",
                      r"\1" + symbol, text)
    text = re.sub(LEFT + r"([abc])0(?=は\1と(?:同じ|一緒))", r"\1+0", text)
    text = re.sub(LEFT + r"([abc])1(?=は\1と(?:同じ|一緒))", r"\1×1", text)
    if re.search(LEFT + r"[abc]\+1は1" + RIGHT, text):
        text = re.sub("誘[解拐回]率|有界率", "有界律", text)
    if re.search(LEFT + r"([abc])[+×]\1(?:は|が)\1" + RIGHT, text):
        text = re.sub("適当率|別当率|べき等率|べきとう率|冪等率", "べき等律", text)
        text = text.replace("一しょ", "一緒")
    if re.search("順序|順番|入れ替え", text) and re.search(LEFT + r"[abc][+×][abc]" + RIGHT, text):
        text = text.replace("交換率", "交換律")
        if "交換律" in text:
            text = re.sub(LEFT + r"([ac])([+×])bというのはp\2\1(?=と一緒)",
                          r"\1\2bというのはb\2\1", text)
    # Group only the repeated operands of the complete distributive identity.
    return re.sub(LEFT + r"([abc])×([abc])\+([abc])は\1\+\3×ることの\2\+\3" + RIGHT,
                  r"(\1×\2)+\3 = (\1+\3)×(\2+\3)", text)


def correct_negation(text):
    text = re.sub(LEFT + r"([abc])翔ることの\1の否定", r"\1×¬\1", text)
    text = re.sub(LEFT + r"([abc01])([×+])\1の(?:飛定|規定|否定)(?=という|と書|は|で|なので|[。、]|$)",
                  r"\1\2¬\1", text)
    text = re.sub(LEFT + r"([abc])の規定(?=を加えたら)", r"\1の否定", text)
    if "否定" in text or re.search(LEFT + r"([abc])[×+]¬\1", text):
        text = re.sub("補言器|保[源元原][律率]|補元率", "補元律", text)
    text = re.sub(LEFT + r"([abc])の否定(?:×ることの|掛けることの|かけることの)([abc])の否定",
                  r"¬\1×¬\2", text)
    text = re.sub(LEFT + r"([abc])の否定プ(?:ラス)?([abc])の(?:規定|否定)", r"¬\1+¬\2", text)
    if re.search(LEFT + r"([abc])×([abc])の否定.*¬\1\+¬\2", text):
        text = text.replace("どうも額、", "ド・モルガンの法則、")
    return text


class ParakeetLogicHandout(Handout):
    def correct(self, text):
        text = super().correct(text)
        return correct_negation(correct_operators(correct_laws(text)))

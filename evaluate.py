"""Local excerpt alignment and page-level ordered anchor tests."""

import difflib
import html
import re
import unicodedata

import edlib
from rapidfuzz.distance import Levenshtein


def clean(s):
    s = html.unescape(s)

    def script(m):
        chars = "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻" if m[1] == "sup" else "₀₁₂₃₄₅₆₇₈₉₊₋"
        return m[2].translate(str.maketrans("0123456789+-", chars))

    s = re.sub(r"<(sup|sub)>(.*?)</\1>", script, s)
    s = re.sub(r"</?(?:mark|b|i|strong|em|span)>|^#+ |\*\*", "", s, flags=re.M)
    return " ".join(unicodedata.normalize("NFC", s).split())


def score(ref, md, anchors, full=False):
    ref, body = clean(ref), clean(md)
    if full:
        excerpt = body
    else:
        a, b = edlib.align(ref, body, mode="HW", task="locations")["locations"][0]
        excerpt = body[a : b + 1] if a is not None and b >= 0 else ""
    edits = Levenshtein.editops(ref.split(), excerpt.split())
    pos = [body.casefold().find(x.casefold()) for x in anchors]
    diff = [
        [tag, " ".join(ref.split()[i:j]), " ".join(excerpt.split()[k:l])]
        for tag, i, j, k, l in difflib.SequenceMatcher(
            None, ref.split(), excerpt.split(), autojunk=False
        ).get_opcodes()
    ]
    return dict(
        words=len(ref.split()),
        chars=len(ref),
        we=len(edits),
        ce=Levenshtein.distance(ref, excerpt),
        full=full,
        deleted=sum(e.tag == "delete" for e in edits),
        inserted=sum(e.tag == "insert" for e in edits),
        order=sum(0 <= i < j for i, j in zip(pos, pos[1:])),
        pairs=max(0, len(pos) - 1),
        anchors=list(zip(anchors, pos)),
        diff=diff,
    )

"""Taken unchanged from the public improvement of census row 1248 (Squicciarini and Nachtigall 2021), code/clean.py.

Cleaning of skill names and keywords (pages of the companion: 21-22 and 26, Annex page 61).

The layout of reading the vendor's files follows the public build of row 349 of the census
("The demand for AI skills in the labor market", repository improve-349-demand-ai-skills-code); the cleaning is new.
"""
import re
import unicodedata
from collections import Counter

ABBR_IN_PARENS = re.compile(r"^(.*?\S)\s*\(\s*([A-Z]{2,})\s*\)\s*$")  # "Full Expression (ABBR)" (Annex page 61)
ABBR_TOKEN = re.compile(r"(?<![A-Za-z0-9])([A-Z]{2,})(?![A-Za-z0-9])")
PARENS = re.compile(r"\([^)]*\)")
NON_WORD = re.compile(r"[^a-z0-9+#]+")


def nfkc(s):
    """Unicode normal form, then accents dropped: Table C.1 prints "naïve", skill names may write "naive" (second check, 28 Dec)."""
    s = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", str(s)))
    return "".join(ch for ch in s if not unicodedata.combining(ch)).strip()


def abbreviation_map(names, user_pairs=None):
    """ABBR -> full expression, from names of the form 'Full Expression (ABBR)'. The most frequent full form wins a conflict."""
    seen = {}
    for name, n in names.items():
        m = ABBR_IN_PARENS.match(nfkc(name))
        if m:
            seen.setdefault(m.group(2), Counter())[m.group(1)] += n
    amap = {a: c.most_common(1)[0][0] for a, c in seen.items()}
    conflicts = sum(1 for c in seen.values() if len(c) > 1)
    for a, full in (user_pairs or {}).items():
        amap[a] = full
    return amap, conflicts


def _spell(w):
    w = re.sub(r"iz(ation|ations|e|es|ed|ing|er|ers)$", r"is\1", w)
    w = re.sub(r"yz(e|es|ed|ing|er|ers)$", r"ys\1", w)
    w = re.sub(r"ell(ing|ed|er|ers)$", r"el\1", w)
    if len(w) > 4:
        w = re.sub(r"our$", "or", w)
        w = re.sub(r"tre$", "ter", w)
    return w


def _lemma(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if w.endswith("sses"):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def clean(name, st, amap=None):
    """One cleaned form for a skill name or a keyword. Same rules on both sides."""
    s = nfkc(name)
    if st["drop_parentheses"]:
        s = PARENS.sub(" ", s)
    if amap:
        s = ABBR_TOKEN.sub(lambda m: amap.get(m.group(1), m.group(1)), s)
    s = NON_WORD.sub(" ", s.lower()).strip()
    words = s.split()
    if st["lemma_plural"]:  # plural first, so that "modellings" becomes "modelling" before the spelling rule
        words = [_lemma(w) for w in words]
    if st["spelling"]:
        words = [_spell(w) for w in words]
    return " ".join(words)

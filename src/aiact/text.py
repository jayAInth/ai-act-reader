"""Tokenising for keyword search.

The website runs the same steps in TypeScript (web/lib/search.ts), so this stays
small and free of libraries. tests/test_parity.py and web/lib/search.test.ts check
that both give the same ranking.
"""

from __future__ import annotations

import re
from collections.abc import Container, Iterable

Lang = str  # "en" or "de"

TOKEN = re.compile(r"[^\W_]+")
FOLD = str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss", "é": "e"})

STOPWORDS: dict[Lang, frozenset[str]] = {
    "en": frozenset(
        "a an and any are as at be been being but by can could did do does for from had has "
        "have how i if in into is it its may me my no not of on or our shall she should so "
        "some that the their them then there these they this those to under us was we were "
        "what when where which who whom whose why will with would you your say says mean "
        "means act regulation please".split()
    ),
    "de": frozenset(
        "aber als am an auch auf aus bei bin bis bitte da damit das dass dem den der des die "
        "dies diese dieser dieses doch du durch ein eine einem einen einer eines er es fur "
        "gibt habe haben hat ich ihr ihre im in ist ja jede jeder jedes kann kein keine man "
        "mein mit mochte muss mussen nach nicht noch nur ob oder sein sich sie sind so soll "
        "uber um und uns unser unsere unter vom von vor was welche welcher welches wenn wer "
        "werden wie will wir wird wo zu zum zur laut gesetz verordnung sinne".split()
    ),
}

# Words people use that the Act itself uses at most once, and its own words for them.
ALIASES: dict[Lang, dict[str, str]] = {
    "en": {
        "gpai": "general-purpose AI model",
        "llm": "general-purpose AI model",
        "llms": "general-purpose AI models",
        "fria": "fundamental rights impact assessment",
        "gdpr": "2016/679 protection of personal data",
    },
    "de": {
        "gpai": "KI-Modell mit allgemeinem Verwendungszweck",
        "llm": "KI-Modell mit allgemeinem Verwendungszweck",
        "llms": "KI-Modelle mit allgemeinem Verwendungszweck",
        "bussgeld": "Geldbuße",
        "bussgelder": "Geldbußen",
        "dsgvo": "2016/679 Schutz personenbezogener Daten",
    },
}

_DE_1 = ("ern", "em", "en", "er", "es", "e", "s", "n")
_DE_2 = ("est", "en", "er", "st")


def fold(text: str) -> str:
    return text.lower().translate(FOLD)


def stem(token: str, lang: Lang) -> str:
    """Remove common endings. Light on purpose: over-stemming hurts legal terms."""
    if token.isdigit() or len(token) < 4:
        return token
    if lang == "de":
        for suffixes in (_DE_1, _DE_2):
            for suffix in suffixes:
                if token.endswith(suffix) and len(token) - len(suffix) >= 4:
                    token = token[: -len(suffix)]
                    break
        return token
    if token.endswith("ies") and len(token) > 4:
        token = token[:-3] + "y"
    elif token.endswith("s") and not token.endswith(("ss", "us", "is")):
        token = token[:-1]
    for suffix in ("ing", "ed", "ly"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 4:
            token = token[: -len(suffix)]
            break
    if token.endswith("e") and len(token) > 4:
        token = token[:-1]
    return token


def tokens(text: str, lang: Lang) -> list[str]:
    stop = STOPWORDS[lang]
    return [stem(t, lang) for t in TOKEN.findall(fold(text)) if t not in stop]


def query_tokens(text: str, lang: Lang) -> list[str]:
    aliases = ALIASES[lang]
    words = TOKEN.findall(fold(text))
    return tokens(" ".join(aliases.get(w, w) for w in words), lang)


def split_compound(token: str, vocabulary: Container[str]) -> tuple[str, ...]:
    """Split a German compound into two words that both occur in the law.

    "geldbuss" -> ("geld", "buss"). A linking "s" may stand between the parts.
    Returns an empty tuple if there is no such split. The most even split wins.
    """
    best: tuple[str, ...] = ()
    best_size = 0
    for i in range(4, len(token) - 3):
        head, tail = token[:i], token[i:]
        if tail not in vocabulary:
            continue
        if head not in vocabulary:
            head = head[:-1] if head.endswith("s") and len(head) > 4 else ""
            if head not in vocabulary:
                continue
        size = min(len(head), len(tail))
        if size > best_size:
            best, best_size = (head, tail), size
    return best


def expand(terms: Iterable[str], lang: Lang, vocabulary: Container[str]) -> list[str]:
    out: list[str] = []
    for term in terms:
        out.append(term)
        if lang == "de" and len(term) >= 8:
            out.extend(split_compound(term, vocabulary))
    return out

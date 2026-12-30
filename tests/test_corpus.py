"""The shipped corpus: complete, without repeats, and the same shape in both languages."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from aiact.corpus import NotFound, cite, detect_language, load, references
from aiact.service import get_provision, parse_reference


@pytest.mark.parametrize("lang", ["en", "de"])
def test_every_provision_is_there_once(lang: str) -> None:
    corpus = load(lang)
    kinds = Counter(p["kind"] for p in corpus.provisions.values())
    # 113 original articles, plus 4a, 60a and 75a to 75d added in 2026.
    assert kinds == {"article": 119, "recital": 180, "annex": 14}
    originals = [p for p in corpus.provisions if p.startswith("art-") and p[4:].isdigit()]
    assert originals == [f"art-{n}" for n in range(1, 114)]
    # Annexes VIII and XI do list the same item in two sections, so look at articles.
    articles = [p for p in corpus.passages if p.provision_id.startswith("art-")]
    repeats = Counter((p.provision_id, p.full_text) for p in articles)
    assert [key for key, n in repeats.items() if n > 1] == []


def test_ids_are_the_same_in_both_languages() -> None:
    assert [p.id for p in load("en").passages] == [p.id for p in load("de").passages]


def test_amended_text_is_in_force_version() -> None:
    assert "2 December 2027" in load("en").by_id["art-113-0"].text
    assert "2. August 2028" in load("de").by_id["art-113-0"].text
    assert load("en").provision("art-4a")["amended"]


def test_exponent_survived_the_build() -> None:
    assert "10²⁵" in load("en").by_id["art-51-2"].text
    assert "10²⁵" in load("de").by_id["art-51-2"].text


def test_unknown_provision() -> None:
    with pytest.raises(NotFound, match="art-200 does not exist"):
        load("en").provision("art-200")


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        ("See Article 6(2) and Annex III.", ["art-6", "anx-III"]),
        ("Artikel 4a, Anhang I, Erwägungsgrund 53", ["art-4a", "anx-I", "rec-53"]),
        ("an article about art", []),
    ],
)
def test_references(text: str, ids: list[str]) -> None:
    assert references(text) == ids


@pytest.mark.parametrize("text", ["art-6", "Article 6(2)", "ART-6", "Artikel 6"])
def test_reference_spellings(text: str) -> None:
    assert parse_reference(text) == "art-6"


def test_provision_names_its_source() -> None:
    assert get_provision("rec-1").text_version == "2024-07-12"
    assert get_provision("art-1").text_version == "2026-07-27"
    assert "CELEX:02024R1689-20260727" in get_provision("art-1", "de").source


def test_citations_read_naturally() -> None:
    assert load("en").by_id["art-5-1-f"].citation == "Article 5(1), point (f)"
    assert load("de").by_id["art-5-1-f"].citation == "Artikel 5 Absatz 1 Buchstabe f"
    assert cite(load("de").provision("anx-III"), "", "de") == "Anhang III"


def test_language_guess_on_the_question_set() -> None:
    from pathlib import Path

    path = Path(__file__).parents[1] / "evals" / "questions.jsonl"
    rows = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    assert [q["id"] for q in rows if detect_language(q["question"]) != q["lang"]] == []

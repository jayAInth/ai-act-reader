from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from aiact.corpus import load
from aiact.search import IndexMissing, Searcher, build_index, searcher
from aiact.text import ALIASES, TOKEN, fold, split_compound, stem, tokens


def ids(lang: str, query: str, limit: int = 5) -> list[str]:
    return [h.provision_id for h in searcher(lang).search(query, limit, "keyword")]


def test_high_risk_question_finds_article_6() -> None:
    """The old search missed Article 6 in its first five results."""
    assert "art-6" in ids("en", "What is a high-risk AI system?")


def test_german_fines_lead_to_article_99() -> None:
    """The old search returned Article 100, which is about EU institutions."""
    assert "art-99" in ids("de", "Bußgeld für verbotene Praktiken", 3)


def test_results_never_repeat() -> None:
    found = ids("en", "high-risk AI system provider obligations", 20)
    assert len(found) == len(set(found)) == 20


def test_named_provision_comes_first() -> None:
    assert ids("en", "What does Article 72 require?")[0] == "art-72"
    assert ids("de", "Was steht in Anhang IV?")[0] == "anx-IV"


def test_named_provision_that_does_not_exist_is_ignored() -> None:
    assert "art-200" not in ids("en", "What does Article 200 say about providers?")


@pytest.mark.parametrize("query", ["", "   ", "???", "zzzzqqq"])
def test_nothing_to_search_for(query: str) -> None:
    assert ids("en", query) == []


def test_unknown_language() -> None:
    with pytest.raises(ValueError, match="language must be one of"):
        load("fr")


def test_german_forms_meet() -> None:
    assert tokens("Geldbußen", "de") == tokens("Geldbuße", "de")
    assert stem("anbieters", "de") == stem("anbieter", "de")


def test_compounds_split_only_into_known_words() -> None:
    assert split_compound("risikomanagement", {"risiko", "management"}) == ("risiko", "management")
    assert split_compound("arbeitsplatz", {"arbeit", "platz"}) == ("arbeit", "platz")
    assert split_compound("risikomanagement", {"risiko"}) == ()


def test_aliases_are_words_the_act_hardly_uses() -> None:
    for lang, aliases in ALIASES.items():
        words = Counter(w for p in load(lang).passages for w in TOKEN.findall(fold(p.full_text)))
        assert {a: words[a] for a in aliases if words[a] > 1} == {}


class ToyEmbedder:
    """Two dimensions: does the text mention emotions or not."""

    name = "toy"

    def _vector(self, text: str) -> list[float]:
        return [1.0, 0.0] if "emotion" in text.lower() or "feeling" in text.lower() else [0.0, 1.0]

    def passages(self, texts: list[str]) -> Any:
        return np.array([self._vector(t) for t in texts], dtype=np.float32)

    def query(self, text: str) -> Any:
        return np.array(self._vector(text), dtype=np.float32)


def test_semantic_search_needs_an_index_and_then_works() -> None:
    engine = Searcher("en", ToyEmbedder())
    assert not engine.semantic_ready
    with pytest.raises(IndexMissing, match="aiact index"):
        engine.search("feelings", mode="semantic")
    # Without an index the default falls back to keyword search.
    assert engine.search("emotion recognition")

    path: Path = build_index("en", ToyEmbedder())
    assert path.exists()
    hit = engine.search("feelings", 1, "semantic")[0]
    assert "emotion" in hit.passages[0].full_text.lower()

"""Plain results shared by the command line, the HTTP API and the MCP server."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from importlib import resources
from typing import Any, Literal

from pydantic import BaseModel

from .agent import Answer
from .corpus import NotFound, cite, detect_language, load, references
from .search import Mode, searcher

Language = Literal["en", "de"]
EURLEX = "https://eur-lex.europa.eu/legal-content/{lang}/TXT/?uri=CELEX:{celex}"


class FoundPassage(BaseModel):
    id: str
    citation: str
    text: str
    amended: bool


class SearchResult(BaseModel):
    provision_id: str
    citation: str
    title: str
    passages: list[FoundPassage]


class SearchResults(BaseModel):
    query: str
    language: Language
    mode: Mode
    text_version: str
    results: list[SearchResult]


class Provision(BaseModel):
    id: str
    citation: str
    title: str
    chapter: str
    section: str
    language: Language
    amended: bool
    text_version: str
    source: str
    text: str


def source_of(provision: dict[str, Any], lang: str) -> tuple[str, str]:
    """Return the version date and link of the text a provision was taken from."""
    sources = load(lang).sources
    part = sources["recitals" if provision["kind"] == "recital" else "enacting_terms"]
    return part["version_date"], EURLEX.format(lang=lang.upper(), celex=part["celex"])


def run_search(
    query: str, language: Language | None = None, limit: int = 5, mode: Mode | None = None
) -> SearchResults:
    lang = language or ("de" if detect_language(query) == "de" else "en")
    engine = searcher(lang)
    mode = mode or ("hybrid" if engine.semantic_ready else "keyword")
    corpus = engine.corpus
    results = []
    for hit in engine.search(query, limit, mode):
        provision = corpus.provision(hit.provision_id)
        passages = [
            FoundPassage(id=p.id, citation=p.citation, text=p.full_text, amended=p.amended)
            for p in hit.passages
        ]
        results.append(
            SearchResult(
                provision_id=hit.provision_id,
                citation=cite(provision, "", lang),
                title=provision["title"],
                passages=passages,
            )
        )
    return SearchResults(
        query=query,
        language=lang,
        mode=mode,
        text_version=corpus.sources["enacting_terms"]["version_date"],
        results=results,
    )


def parse_reference(text: str) -> str:
    """Accept "art-6", "Article 6(2)", "Anhang III" or "Recital 53"."""
    text = text.strip()
    if match := re.fullmatch(r"(art|rec)-(\d+[a-z]?)", text, re.I):
        return f"{match[1].lower()}-{match[2].lower()}"
    if match := re.fullmatch(r"anx-([ivx]+)", text, re.I):
        return f"anx-{match[1].upper()}"
    found = references(text)
    if not found:
        raise NotFound(f"{text!r} is not a reference. Try art-6, anx-III, rec-53 or 'Article 6'.")
    return found[0]


def get_provision(reference: str, language: Language = "en") -> Provision:
    corpus = load(language)
    provision = corpus.provision(parse_reference(reference))
    version, link = source_of(provision, language)
    return Provision(
        id=provision["id"],
        citation=cite(provision, "", language),
        title=provision["title"],
        chapter=provision["chapter"],
        section=provision["section"],
        language=language,
        amended=provision["amended"],
        text_version=version,
        source=link,
        text=corpus.provision_text(provision["id"]),
    )


class Recording(BaseModel):
    """Real answers from an earlier run, shown when no model is configured."""

    date: str
    model: str
    answers: list[Answer]


@lru_cache(maxsize=1)
def recordings() -> Recording:
    path = resources.files("aiact") / "data" / "recorded_answers.json"
    return Recording.model_validate(json.loads(path.read_text("utf-8")))

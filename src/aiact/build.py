"""Download the official texts and build data/corpus/{en,de}.json."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import httpx

from .parse import parse_enacting_terms, parse_recitals

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "data" / "sources.json"
RAW = ROOT / "data" / "raw"
CORPUS = ROOT / "src" / "aiact" / "data"
SPLIT_WORDS = 180
LANGS = {"en": "eng", "de": "deu"}
CELLAR = "http://publications.europa.eu/resource/celex/{celex}"


class SourceChanged(RuntimeError):
    """The downloaded file is not the one this corpus was built from."""


def raw_path(celex: str, lang: str) -> Path:
    return RAW / f"{celex}.{lang}.html"


def fetch(update_hashes: bool = False) -> None:
    """Download the four source files from the EU Publications Office."""
    sources = json.loads(SOURCES.read_text("utf-8"))
    RAW.mkdir(parents=True, exist_ok=True)
    for part in ("enacting_terms", "recitals"):
        celex = sources[part]["celex"]
        for lang, accept in LANGS.items():
            path = raw_path(celex, lang)
            headers = {"Accept": "application/xhtml+xml", "Accept-Language": accept}
            url = CELLAR.format(celex=celex)
            response = httpx.get(url, headers=headers, follow_redirects=True, timeout=120)
            response.raise_for_status()
            digest = hashlib.sha256(response.content).hexdigest()
            known = sources["files"].get(path.name)
            if update_hashes or known is None:
                sources["files"][path.name] = digest
            elif known != digest:
                raise SourceChanged(
                    f"{path.name} differs from the version this corpus was built from. "
                    "The Publications Office may have corrected it. Review the change, then "
                    "run `aiact fetch --update-hashes`."
                )
            path.write_bytes(response.content)
            print(f"{path.name}: {len(response.content):,} bytes, sha256 {digest[:12]}")
    SOURCES.write_text(json.dumps(sources, indent=2, ensure_ascii=False) + "\n", "utf-8")


def mark_long_units(parsed: dict[str, list[dict[str, Any]]]) -> None:
    """Flag units to be cut into points for search.

    The flag is set when the unit is long in either language, so that passage ids
    stay the same in English and German.
    """
    long_ids = {
        unit["id"]
        for provisions in parsed.values()
        for provision in provisions
        for unit in provision["units"]
        if sum(len(x["text"].split()) for x in unit["lines"]) > SPLIT_WORDS
    }
    for provisions in parsed.values():
        for provision in provisions:
            for unit in provision["units"]:
                if unit["id"] in long_ids:
                    unit["split"] = True


def build() -> dict[str, Any]:
    """Parse the downloaded files and write one corpus file per language."""
    sources = json.loads(SOURCES.read_text("utf-8"))
    CORPUS.mkdir(parents=True, exist_ok=True)
    counts: dict[str, Any] = {}
    parsed: dict[str, list[dict[str, Any]]] = {}
    for lang in LANGS:
        main = raw_path(sources["enacting_terms"]["celex"], lang).read_text("utf-8")
        first = raw_path(sources["recitals"]["celex"], lang).read_text("utf-8")
        parsed[lang] = parse_enacting_terms(main) + parse_recitals(first)
    mark_long_units(parsed)
    for lang, provisions in parsed.items():
        meta = {k: sources[k] for k in ("enacting_terms", "recitals", "amending_act")}
        corpus = {"language": lang, "sources": meta, "provisions": provisions}
        text = json.dumps(corpus, ensure_ascii=False, indent=1)
        (CORPUS / f"{lang}.json").write_text(text + "\n", "utf-8")
        kinds = [p["kind"] for p in provisions]
        counts[lang] = {k: kinds.count(k) for k in ("article", "annex", "recital")}
    return counts

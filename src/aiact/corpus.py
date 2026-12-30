"""Load the law and cut it into passages for search."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Any

LANGS = ("en", "de")
KIND_NAMES = {
    "en": {"article": "Article", "annex": "Annex", "recital": "Recital"},
    "de": {"article": "Artikel", "annex": "Anhang", "recital": "Erwägungsgrund"},
}


class NotFound(KeyError):
    """There is no such provision in this version of the Act."""

    def __str__(self) -> str:
        return str(self.args[0]) if self.args else "not found"


@dataclass(frozen=True)
class Passage:
    """A piece of law small enough to rank and to quote."""

    id: str
    provision_id: str
    citation: str
    title: str
    context: str
    text: str
    amended: bool

    @property
    def full_text(self) -> str:
        return f"{self.context}\n{self.text}" if self.context else self.text


def _line(line: dict[str, Any], lang: str) -> str:
    if line.get("deleted"):
        return {"en": "[deleted]", "de": "[gestrichen]"}[lang]
    return f"{line['marker']} {line['text']}".strip()


def _slug(marker: str) -> str:
    return re.sub(r"[^0-9a-zA-Z.]", "", marker).rstrip(".")


def cite(provision: dict[str, Any], label: str, lang: str) -> str:
    name = f"{KIND_NAMES[lang][provision['kind']]} {provision['number']}"
    if not label:
        return name
    if provision["kind"] == "article" and provision["number"] != "3":
        return f"{name}({label})" if lang == "en" else f"{name} Absatz {label}"
    word = {"en": "point", "de": "Nummer"}[lang]
    section, _, point = label.rpartition(" ")
    where = {"en": "Section", "de": "Abschnitt"}[lang]
    if section:
        return f"{name}, {where} {section}, {word} {point}"
    if re.fullmatch(r"[A-Z]", label):
        return f"{name}, {where} {label}"
    return f"{name}, {word} {label}"


def _split(unit: dict[str, Any]) -> list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]]:
    """Return (id suffix, lead-in lines, own lines) for each part of a unit."""
    lines = unit["lines"]
    base = min(x["depth"] for x in lines)
    if not unit.get("split") or not any(x["marker"] and x["depth"] > base for x in lines):
        return [("", [], lines)]
    parts: list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]] = []
    lead: list[dict[str, Any]] = []
    para = 0
    seen: set[str] = set()
    for line in lines:
        if line["depth"] == base:
            para += 1
            suffix = "" if para == 1 else f"-s{para}"
            lead = [line]
            parts.append((suffix, [], [line]))
        elif line["depth"] == base + 1 and line["marker"]:
            suffix = f"-{_slug(line['marker'])}"
            if suffix in seen:
                suffix = f"-s{para}{suffix}"
            seen.add(suffix)
            parts.append((suffix, lead, [line]))
        else:
            parts[-1][2].append(line)
    return parts


class Corpus:
    def __init__(self, data: dict[str, Any]) -> None:
        self.lang: str = data["language"]
        self.sources: dict[str, Any] = data["sources"]
        self.provisions: dict[str, dict[str, Any]] = {p["id"]: p for p in data["provisions"]}
        if len(self.provisions) != len(data["provisions"]):
            raise ValueError("duplicate provision ids in the corpus")
        self.passages: list[Passage] = [
            passage for p in data["provisions"] for passage in self._passages(p)
        ]
        self.by_id = {p.id: p for p in self.passages}
        if len(self.by_id) != len(self.passages):
            raise ValueError("duplicate passage ids in the corpus")

    def _passages(self, provision: dict[str, Any]) -> list[Passage]:
        out = []
        for unit in provision["units"]:
            for suffix, lead, own in _split(unit):
                if all(x.get("deleted") for x in own):
                    continue
                citation = cite(provision, unit["label"], self.lang)
                if suffix and not re.match(r"-s\d+$", suffix):
                    point = {"en": "point", "de": "Buchstabe"}[self.lang]
                    letter = suffix.rsplit("-", 1)[1]
                    citation += (
                        f", {point} ({letter})" if self.lang == "en" else f" {point} {letter}"
                    )
                out.append(
                    Passage(
                        id=unit["id"] + suffix,
                        provision_id=provision["id"],
                        citation=citation,
                        title=provision["title"],
                        context="\n".join(_line(x, self.lang) for x in lead),
                        text="\n".join(_line(x, self.lang) for x in own),
                        amended=any(x.get("amended") for x in own),
                    )
                )
        return out

    def provision(self, provision_id: str) -> dict[str, Any]:
        try:
            return self.provisions[provision_id]
        except KeyError:
            raise NotFound(f"{provision_id} does not exist in this version of the Act") from None

    def provision_text(self, provision_id: str) -> str:
        provision = self.provision(provision_id)
        head = cite(provision, "", self.lang)
        if provision["title"]:
            head += f" - {provision['title']}"
        body = [
            "  " * x["depth"] + _line(x, self.lang) for u in provision["units"] for x in u["lines"]
        ]
        return "\n".join([head, *body])


@lru_cache(maxsize=2)
def load(lang: str) -> Corpus:
    if lang not in LANGS:
        raise ValueError(f"language must be one of {', '.join(LANGS)}, not {lang!r}")
    path = resources.files("aiact") / "data" / f"{lang}.json"
    return Corpus(json.loads(path.read_text("utf-8")))


_REFERENCE = re.compile(
    r"\b(article|artikel|art\.?|annex|anhang|recital|erwägungsgrund)\s*"
    r"(\d+[a-z]?|[IVX]+)\b",
    re.IGNORECASE,
)


def references(text: str) -> list[str]:
    """Provision ids named in a text: "Article 6(2) and Annex III" -> art-6, anx-III."""
    out: list[str] = []
    for word, number in _REFERENCE.findall(text):
        word = word.lower()
        if word.startswith("art"):
            pid = f"art-{number.lower()}" if number[0].isdigit() else ""
        elif word in ("annex", "anhang"):
            pid = f"anx-{number.upper()}" if not number[0].isdigit() else ""
        else:
            pid = f"rec-{number}" if number.isdigit() else ""
        if pid and pid not in out:
            out.append(pid)
    return out


def detect_language(text: str) -> str:
    """Guess English or German from common short words. English on a tie."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    german = set(
        "der die das und ist ein eine einen einer wie was welche welcher wann wer muss müssen "
        "darf dürfen für von zu bei nicht wir ich gilt gibt nach im auf mit werden wird ab "
        "den dem des sind kann ki".split()
    )
    english = set(
        "the and is a an how what which when who must may for of to at not we i does do from "
        "in on with will be are can our my have has ai".split()
    )
    score = sum(w in german for w in words) - sum(w in english for w in words)
    score += 2 * any(c in text.lower() for c in "äöüß")
    return "de" if score > 0 else "en"

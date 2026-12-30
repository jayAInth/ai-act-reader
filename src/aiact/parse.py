"""Turn the EUR-Lex HTML into provisions, units and lines with stable ids.

A provision is an article, a recital or an annex. A unit is a numbered paragraph
(or a definition, or an annex point). A line is one visible line of text with its
own marker such as "(a)". Ids are the same in English and German:

    art-6        Article 6
    art-6-1a     Article 6, paragraph 1a
    anx-III-1    Annex III, point 1
    rec-53       Recital 53
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Iterator
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, Tag, XMLParsedAsHTMLWarning

# EUR-Lex serves XHTML; the HTML parser reads it correctly and is more forgiving.
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

AMENDING_ACT = "32026R1744"
LEADING_MARKER = re.compile(r"^(\(?\d+[a-z]*[.)]|\(?[a-z]\)|\d+(?:\.\d+)+\.?|—)\s+(.*)$", re.S)


class ParseError(ValueError):
    """The HTML does not have the structure this parser was written for."""


@dataclass
class Line:
    depth: int
    marker: str
    text: str
    amended: bool = False
    deleted: bool = False
    heading: bool = False

    def as_dict(self) -> dict[str, object]:
        out: dict[str, object] = {"depth": self.depth, "marker": self.marker, "text": self.text}
        out |= {k: True for k in ("amended", "deleted", "heading") if getattr(self, k)}
        return out


@dataclass
class Unit:
    id: str
    label: str
    lines: list[Line] = field(default_factory=list)


def clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text.replace("\xa0", " ").replace("\u00ad", "")).strip()
    return re.sub(r"\s+([,;:.])(?=\s|$)", r"\1", text)


def _superscripts(soup: BeautifulSoup) -> None:
    """Keep exponents readable: without this, 10 to the power 25 becomes "1025"."""
    table = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
    for tag in soup.select("span.superscript, span.oj-super"):
        text = clean(tag.get_text())
        if re.fullmatch(r"-?\d+", text):
            tag.string = text.translate(table)


def _text(tag: Tag) -> str:
    return clean(tag.get_text(" " if tag.name in ("td", "tr") else ""))


class _Walker:
    """Walks a provision in document order and yields lines.

    EUR-Lex marks changed text with a small arrow paragraph ("modref") that applies
    to everything after it until the next arrow, also across articles. The walker
    therefore keeps that state for the whole document.
    """

    def __init__(self) -> None:
        self.amended = False

    def modref(self, tag: Tag) -> bool:
        """Update the state; return True if this arrow stands for deleted text."""
        link = tag.find("a")
        title = str(link.get("title", "")) if isinstance(link, Tag) else ""
        self.amended = title.startswith(AMENDING_ACT)
        return title.endswith("DELETED")

    def lines(self, tag: Tag, depth: int = 0) -> Iterator[Line]:
        marker = ""
        for child in tag.find_all(recursive=False):
            classes: list[str] = list(child.get("class") or [])
            if "eli-title" in classes or "title-article-norm" in classes:
                continue
            if any(c in classes for c in ("title-annex-1", "title-annex-2", "oj-doc-ti")):
                continue
            if "modref" in classes:
                if self.modref(child):
                    yield Line(depth, "", "", amended=True, deleted=True)
                continue
            if child.name == "span" and "no-parag" in classes:
                marker = clean(child.get_text())
                continue
            if "grid-container" in classes:
                yield from self._grid(child, depth + 1)
                continue
            if any(c.startswith("title-gr-seq") for c in classes):
                yield Line(depth, "", _text(child), self.amended, heading=True)
                continue
            if child.name == "table":
                yield from self._table(child, depth + 1)
                continue
            if child.name == "div":
                nested = child.find(["div", "table", "p"])
                if nested is None:
                    text = _text(child)
                    if text:
                        yield Line(depth, marker, text, self.amended)
                        marker = ""
                else:
                    for line in self.lines(child, depth):
                        if marker and not line.marker and not line.deleted:
                            line.marker, marker = marker, ""
                        yield line
                continue
            if child.name == "p":
                text = _text(child)
                if text:
                    found = LEADING_MARKER.match(text) if not marker else None
                    if found:
                        yield Line(depth, found[1], found[2], self.amended)
                    else:
                        yield Line(depth, marker, text, self.amended)
                    marker = ""

    def _grid(self, grid: Tag, depth: int) -> Iterator[Line]:
        cells = grid.find_all("div", recursive=False)
        if len(cells) != 2:
            raise ParseError(f"list item with {len(cells)} cells: {_text(grid)[:80]}")
        marker = clean(cells[0].get_text())
        body = cells[1]
        if body.find(["p", "div"]) is None:
            yield Line(depth, marker, _text(body), self.amended)
            return
        first = True
        for line in self.lines(body, depth):
            if first and not line.deleted:
                if line.marker:
                    # "2. August 2028" looks like a numbered item but is a German date.
                    line.text = f"{line.marker} {line.text}"
                line.marker, line.depth, first = marker, depth, False
            yield line

    def _table(self, table: Tag, depth: int) -> Iterator[Line]:
        for row in table.find_all("tr"):
            cells = [_text(c) for c in row.find_all("td")]
            cells = [c for c in cells if c]
            if len(cells) >= 2:
                yield Line(depth, cells[0], " ".join(cells[1:]), self.amended)
            elif cells:
                yield Line(depth, "", cells[0], self.amended)


def slug(marker: str) -> str:
    return re.sub(r"[^0-9a-zA-Z.]", "", marker).rstrip(".")


def _units(provision_id: str, lines: list[Line], split_depth: int) -> list[Unit]:
    """Group lines into citable units.

    split_depth is the depth at which numbered items count as units of their own:
    0 for normal numbered paragraphs, 1 for lists such as the definitions.
    """
    units: list[Unit] = []
    section = ""
    seen: set[str] = set()
    numbered = False
    for line in lines:
        letter = number = None
        if line.heading:
            numbered = False
            letter = re.match(r"^(?:Section|Abschnitt)\s+([A-Z0-9]+)", line.text)
            number = re.match(r"^(\d+(?:\.\d+)*)\.?\s", line.text)
        opens_section = letter or number
        if opens_section:
            section = opens_section[1]
        starts = bool(line.marker) and line.depth == split_depth and slug(line.marker) != ""
        if starts and numbered and not re.match(r"\(?\d", line.marker):
            # "(a)" at the same level as "3.1." is a point of 3.1, not a unit of its own.
            line.depth += 1
            starts = False
        numbered = numbered or (starts and bool(re.match(r"\(?\d", line.marker)))
        if starts or not units or opens_section:
            own = slug(line.marker) if starts else ""
            parts = [provision_id, "" if own.startswith(f"{section}.") else section, own]
            uid = "-".join(p for p in parts if p)
            if uid == provision_id:
                uid += "-0"
            base, n = uid, 2
            while uid in seen:
                uid, n = f"{base}.{n}", n + 1
            seen.add(uid)
            units.append(Unit(uid, " ".join(p for p in parts[1:] if p)))
        units[-1].lines.append(line)
    for unit in units:
        base_depth = min(line.depth for line in unit.lines)
        for line in unit.lines:
            line.depth -= base_depth
    return units


def _join_stray_punctuation(lines: list[Line]) -> list[Line]:
    out: list[Line] = []
    for line in lines:
        if out and not line.marker and re.fullmatch(r"[;,.]", line.text):
            out[-1].text += line.text
        else:
            out.append(line)
    return out


def _split_depth(lines: list[Line]) -> int:
    if any(line.marker and line.depth == 0 for line in lines):
        return 0
    numbered = [x for x in lines if x.depth == 1 and re.match(r"^\(?\d", x.marker)]
    return 1 if len(numbered) >= 2 else 0


def _provision(
    kind: str, number: str, title: str, lines: list[Line], where: dict[str, str]
) -> dict[str, object]:
    pid = f"{ {'article': 'art', 'annex': 'anx', 'recital': 'rec'}[kind] }-{number}"
    if not lines:
        raise ParseError(f"{pid} has no text")
    lines = _join_stray_punctuation(lines)
    amended = any(line.amended for line in lines)
    units = _units(pid, lines, _split_depth(lines))
    return {
        "id": pid,
        "kind": kind,
        "number": number,
        "title": title,
        **where,
        "amended": amended,
        "units": [
            {"id": u.id, "label": u.label, "lines": [x.as_dict() for x in u.lines]} for u in units
        ],
    }


def _where(tag: Tag) -> dict[str, str]:
    where = {"chapter": "", "section": ""}
    for parent in tag.parents:
        pid = str(parent.get("id") or "")
        key = "section" if ".sct_" in pid else "chapter" if pid.startswith("cpt_") else ""
        if key and not where[key]:
            titles = parent.find_all("p", class_=re.compile("title-division"), recursive=False)
            where[key] = ": ".join(_text(t) for t in titles[:2])
    return where


def parse_enacting_terms(html: str) -> list[dict[str, object]]:
    """Articles and annexes from a consolidated version."""
    soup = BeautifulSoup(html, "lxml")
    for ref in soup.select("a[id^='src.E'], a[id^='src.N']"):
        ref.decompose()
    for note in soup.select("p.footnote"):
        note.decompose()
    _superscripts(soup)
    walker = _Walker()
    out: list[dict[str, object]] = []
    wanted = re.compile(r"^(art_\d+[a-z]*|anx_[IVX]+)$")
    # Arrows can also stand between articles, so read them in document order too.
    for tag in soup.find_all(["div", "p"]):
        tid = str(tag.get("id") or "")
        if "modref" in (tag.get("class") or []) and not tag.find_parent(id=wanted):
            walker.modref(tag)
        elif wanted.match(tid):
            kind, number = ("article", tid[4:]) if tid.startswith("art_") else ("annex", tid[4:])
            title_tag = tag.select_one(
                ".eli-title .stitle-article-norm" if kind == "article" else ".title-annex-2"
            )
            if title_tag is None and kind == "annex":
                titles = tag.select(".title-annex-1")
                title_tag = titles[1] if len(titles) > 1 else None
            lines = list(walker.lines(tag))
            # Annex XIV was added without a heading; its first sentence serves as one.
            title = _text(title_tag).rstrip("'") if title_tag else lines[0].text.rstrip(".:")
            out.append(_provision(kind, number, title, lines, _where(tag)))
    if not out:
        raise ParseError("no articles found: is this a consolidated EUR-Lex HTML file?")
    return out


def parse_recitals(html: str) -> list[dict[str, object]]:
    """Recitals from the Official Journal version."""
    soup = BeautifulSoup(html, "lxml")
    out: list[dict[str, object]] = []
    for ref in soup.select("a[id^='ntc']"):
        ref.decompose()
    _superscripts(soup)
    for tag in soup.select("div.eli-subdivision[id^=rct_]"):
        number = str(tag["id"])[4:]
        text = clean(" ".join(_text(p) for p in tag.select("p")))
        text = re.sub(rf"^\({number}\)\s*", "", text)
        text = re.sub(r"\s*\(\s*\)", "", text)
        lines = [Line(0, f"({number})", text)]
        item = _provision("recital", number, "", lines, {"chapter": "", "section": ""})
        item["units"] = [{"id": f"rec-{number}", "label": "", "lines": [lines[0].as_dict()]}]
        out.append(item)
    if not out:
        raise ParseError("no recitals found: is this an Official Journal HTML file?")
    return out

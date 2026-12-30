"""The parser on small pieces of EUR-Lex markup, including the ones that went wrong."""

from __future__ import annotations

import pytest

from aiact.parse import ParseError, parse_enacting_terms, parse_recitals

ARROW = '<p class="modref"><a title="{title}">▼M1</a>{rest}</p>'


def point(marker: str, text: str) -> str:
    return (
        '<div class="grid-container grid-list"><div class="list grid-list-column-1">'
        f'<span>{marker} </span></div><div class="grid-list-column-2">{text}</div></div>'
    )


def paragraph(number: str, body: str) -> str:
    return (
        f'<div class="norm"><span class="no-parag">{number}  </span>'
        f'<div class="norm inline-element">{body}</div></div>'
    )


def article(number: str, body: str) -> str:
    return (
        f'<div class="eli-subdivision" id="art_{number}">'
        f'<p class="title-article-norm">Article {number}</p>'
        f'<div class="eli-title"><p class="stitle-article-norm">Title {number}</p></div>'
        f"{body}</div>"
    )


def test_paragraphs_and_points_get_stable_ids() -> None:
    body = paragraph("1.", '<p class="norm">Both apply:</p>' + point("(a)", "<p>one;</p>"))
    [found] = parse_enacting_terms(article("6", body + paragraph("1a.", "Second.")))
    assert [u["id"] for u in found["units"]] == ["art-6-1", "art-6-1a"]  # type: ignore[index]
    lines = found["units"][0]["lines"]  # type: ignore[index]
    assert [(x["depth"], x["marker"], x["text"]) for x in lines] == [
        (0, "1.", "Both apply:"),
        (1, "(a)", "one;"),
    ]


def test_date_at_the_start_of_a_point_keeps_its_day() -> None:
    """ "ii) 2. August 2028" lost the "2." because it looks like a list number."""
    body = paragraph("1.", '<p class="norm">Ab:</p>' + point("ii)", "<p>2. August 2028 für X</p>"))
    [found] = parse_enacting_terms(article("113", body))
    line = found["units"][0]["lines"][1]  # type: ignore[index]
    assert (line["marker"], line["text"]) == ("ii)", "2. August 2028 für X")


def test_exponent_is_not_flattened() -> None:
    """10 to the power 25 must not turn into the number 1025."""
    text = '<p class="norm">greater than 10<span class="superscript">25</span>.</p>'
    [found] = parse_enacting_terms(article("51", text))
    assert found["units"][0]["lines"][0]["text"] == "greater than 10²⁵."  # type: ignore[index]


def test_amended_state_carries_on_until_the_next_arrow() -> None:
    new = ARROW.format(title="32026R1744: INSERTED", rest="")
    old = ARROW.format(title="32024R1689", rest="")
    html = article("1", paragraph("1.", "Old.") + new + paragraph("2.", "New."))
    html += article("2", paragraph("1.", "Still new.") + old + paragraph("2.", "Old again."))
    first, second = parse_enacting_terms(html)
    flags = [
        bool(line.get("amended"))
        for item in (first, second)
        for unit in item["units"]  # type: ignore[attr-defined]
        for line in unit["lines"]
    ]
    assert flags == [False, True, True, False]


def test_deleted_text_is_kept_as_a_gap() -> None:
    gone = ARROW.format(title="32026R1744: DELETED", rest=" —————")
    [found] = parse_enacting_terms(article("10", paragraph("4.", "Four.") + gone))
    assert found["units"][0]["lines"][1]["deleted"] is True  # type: ignore[index]


@pytest.mark.parametrize("parse", [parse_enacting_terms, parse_recitals])
def test_other_html_is_refused(parse: object) -> None:
    with pytest.raises(ParseError):
        parse("<html><body><p>Hello</p></body></html>")  # type: ignore[operator]

"""Command line, HTTP API and MCP server without a model or a vector index."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from mcp import Client

from aiact.api import app
from aiact.cli import main
from aiact.mcp_server import server
from aiact.service import recordings

sys.path.insert(0, str(Path(__file__).parents[1] / "evals"))
api = TestClient(app)


def test_cli_search_says_which_mode_it_used(capsys: pytest.CaptureFixture[str]) -> None:
    main(["search", "Article 6", "-n", "1"])
    out = capsys.readouterr().out
    assert "keyword search, text as of 2026-07-27" in out
    assert "[art-6]" in out


def test_cli_show(capsys: pytest.CaptureFixture[str]) -> None:
    main(["show", "Artikel 99", "--lang", "de"])
    assert "35 000 000 EUR" in capsys.readouterr().out


def test_cli_ask_without_a_model_shows_passages_not_an_answer(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["ask", "What is a deployer?"])
    assert stop.value.code == 2
    captured = capsys.readouterr()
    assert "LLM_BASE_URL" in captured.err
    assert "No answer was generated" in captured.err


@pytest.mark.parametrize(
    "arguments",
    [["show", "art-200"], ["show", "nonsense"], ["search", "x", "--mode", "semantic"]],
)
def test_cli_errors_are_one_line(arguments: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(arguments)
    assert stop.value.code == 1
    assert capsys.readouterr().err.startswith("Error: ")


def test_cli_demo_is_labelled_as_recorded(capsys: pytest.CaptureFixture[str]) -> None:
    main(["demo", "1"])
    assert capsys.readouterr().out.startswith("RECORDED on ")


def test_recorded_quotes_are_still_in_the_law() -> None:
    from aiact.agent import quote_in
    from aiact.corpus import load

    for answer in recordings().answers:
        for claim in answer.claims:
            for source in claim.sources:
                assert quote_in(source.quote, load(answer.language).by_id[source.passage_id])


def test_api_search_and_provision() -> None:
    found = api.get("/api/search", params={"q": "Welche Strafen gibt es?", "limit": 3}).json()
    assert (found["language"], found["mode"], len(found["results"])) == ("de", "keyword", 3)
    assert api.get("/api/provisions/anx-III").json()["citation"] == "Annex III"


@pytest.mark.parametrize(
    ("method", "path", "json", "status"),
    [
        ("GET", "/api/provisions/art-200", None, 404),
        ("GET", "/api/search?q=", None, 422),
        ("GET", "/api/search?q=x&limit=99", None, 422),
        ("GET", "/api/search?q=x&language=fr", None, 422),
        ("GET", "/api/search?q=x&mode=semantic", None, 409),
        ("POST", "/api/ask", {"question": ""}, 422),
        ("POST", "/api/ask", {"question": "What is a deployer?"}, 503),
    ],
)
def test_api_errors(method: str, path: str, json: dict[str, str] | None, status: int) -> None:
    assert api.request(method, path, json=json).status_code == status


@pytest.mark.anyio
async def test_mcp_tools() -> None:
    async with Client(server) as client:
        tools = {t.name for t in (await client.list_tools()).tools}
        assert tools == {"search_ai_act", "get_provision"}
        found = await client.call_tool("search_ai_act", {"query": "Article 6", "limit": 1})
        assert found.structured_content is not None
        assert found.structured_content["results"][0]["provision_id"] == "art-6"
        missing = await client.call_tool("get_provision", {"reference": "art-200"})
        assert missing.is_error


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def test_scoring() -> None:
    from common import old_provisions, recall_at, reciprocal_rank  # type: ignore[import-not-found]

    found = [{"art-1"}, {"rec-1", "rec-2"}, {"art-6"}]
    assert recall_at(found, {"art-6", "art-9"}, 5) == 0.5
    assert recall_at(found, {"art-6"}, 2) == 0.0
    assert reciprocal_rank(found, {"art-6"}) == pytest.approx(1 / 3)
    assert reciprocal_rank(found, {"art-7"}) == 0.0
    assert old_provisions({"chunk_id": "article_Artikel 5_para_1"}) == {"art-5"}
    assert old_provisions({"chunk_id": "annex_anx_III_part_2"}) == {"anx-III"}


def test_gold_quotes_are_in_the_cited_provision() -> None:
    from aiact.corpus import load
    from common import questions  # type: ignore[import-not-found]

    for q in questions():
        assert q["answerable"] == bool(q["gold"])
        for gold in q["gold"]:
            units = load(q["lang"]).provision(gold["id"])["units"]
            text = " ".join(line["text"] for unit in units for line in unit["lines"])
            assert gold["quote"] in text, q["id"]

"""MCP server, so that other assistants can look things up in the Act.

It only offers reading. Answering is left to the assistant that calls it, which already
has a model; it gets exact text and citations to work from.
"""

from __future__ import annotations

from typing import Annotated

from mcp.server import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

from . import service

server = MCPServer(
    "eu-ai-act",
    instructions=(
        "The EU AI Act (Regulation (EU) 2024/1689) in English and German, articles and annexes "
        "as amended up to 27 July 2026. Search first, then read the provision before quoting it. "
        "Cite the provision you used. If nothing fits, say the Act does not cover it."
    ),
)
READ_ONLY = ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False)


@server.tool(annotations=READ_ONLY)
def search_ai_act(
    query: Annotated[str, Field(min_length=1, max_length=1000)],
    language: service.Language | None = None,
    limit: Annotated[int, Field(ge=1, le=10)] = 5,
) -> service.SearchResults:
    """Find articles, recitals and annexes of the EU AI Act that match a question or term."""
    return service.run_search(query, language, limit)


@server.tool(annotations=READ_ONLY)
def get_provision(
    reference: Annotated[str, Field(description="art-6, 'Article 6', anx-III or rec-53")],
    language: service.Language = "en",
) -> service.Provision:
    """Read one article, recital or annex of the EU AI Act in full."""
    return service.get_provision(reference, language)

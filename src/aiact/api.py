"""HTTP API. Search and reading need no model; /api/ask does."""

from __future__ import annotations

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from . import service
from .agent import MAX_QUESTION_CHARS, Agent, Answer
from .corpus import NotFound
from .llm import ChatModel, LLMError, NotConfigured
from .search import IndexMissing, Mode

app = FastAPI(
    title="EU AI Act assistant",
    description="Search and cited answers over Regulation (EU) 2024/1689. Not legal advice.",
)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_CHARS)
    language: service.Language | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/search")
def search(
    q: Annotated[str, Query(min_length=1, max_length=MAX_QUESTION_CHARS)],
    language: service.Language | None = None,
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
    mode: Mode | None = None,
) -> service.SearchResults:
    try:
        return service.run_search(q, language, limit, mode)
    except IndexMissing as error:
        raise HTTPException(409, str(error)) from None


@app.get("/api/provisions/{reference}")
def provision(reference: str, language: service.Language = "en") -> service.Provision:
    try:
        return service.get_provision(reference, language)
    except NotFound as error:
        raise HTTPException(404, str(error)) from None


@app.post("/api/ask")
def ask(body: Question) -> Answer:
    try:
        return Agent(ChatModel.from_env()).answer(body.question, body.language)
    except NotConfigured as error:
        raise HTTPException(503, str(error)) from None
    except LLMError as error:
        raise HTTPException(502, str(error)) from None
    except ValueError as error:
        raise HTTPException(422, str(error)) from None

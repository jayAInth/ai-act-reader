from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
from pydantic import BaseModel

from aiact.agent import Draft
from aiact.llm import ChatModel, LLMError, NotConfigured, strict_schema


class Reply(BaseModel):
    ok: bool


def body(content: str) -> dict[str, Any]:
    return {
        "model": "real-model-1",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 2},
    }


def model(handler: Callable[[httpx.Request], httpx.Response], **kwargs: Any) -> ChatModel:
    return ChatModel("http://test/v1", "key", "m", transport=httpx.MockTransport(handler), **kwargs)


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("aiact.llm.time.sleep", lambda _: None)


def test_missing_settings_are_named(monkeypatch: pytest.MonkeyPatch) -> None:
    """The old version crashed at start-up when its key was not set."""
    monkeypatch.setenv("LLM_BASE_URL", "http://test/v1")
    with pytest.raises(NotConfigured, match="LLM_API_KEY, LLM_MODEL not set"):
        ChatModel.from_env()


def test_request_and_usage() -> None:
    seen: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer key"
        seen.append(json.loads(request.content))
        return httpx.Response(200, json=body('```json\n{"ok": true}\n```'))

    client = model(handler)
    assert client.ask("s", "u", Reply).ok
    assert client.ask("s", "u", Reply).ok
    assert seen[1]["model"] == "m"
    assert seen[0]["response_format"]["json_schema"]["strict"] is True
    assert client.name == "real-model-1"
    assert (client.usage.calls, client.usage.input_tokens) == (2, 20)


def test_retries_when_busy_but_not_on_a_bad_key() -> None:
    calls: list[int] = []

    def busy(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(503)
        return httpx.Response(200, json=body('{"ok": true}'))

    assert model(busy).ask("s", "u", Reply).ok
    calls.clear()

    def refused(_: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, text="bad key")

    with pytest.raises(LLMError, match="401"):
        model(refused).ask("s", "u", Reply)
    assert len(calls) == 1


def test_unreachable_endpoint() -> None:
    def down(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="ConnectError for http://test/v1"):
        model(down).ask("s", "u", Reply)


def test_broken_output_is_asked_for_once_more(tmp_path: Path) -> None:
    replies = ["not json", '{"ok": true}']
    client = model(lambda _: httpx.Response(200, json=body(replies.pop(0))), cache=tmp_path)
    assert client.ask("s", "u", Reply).ok
    # The good reply replaced the broken one in the cache.
    assert client.ask("s", "u", Reply).ok
    with pytest.raises(LLMError, match="did not return valid Reply JSON"):
        model(lambda _: httpx.Response(200, json=body("no"))).ask("s", "u", Reply)


def test_strict_schema_closes_every_object() -> None:
    schema = strict_schema(Draft)
    objects = [schema, *schema["$defs"].values()]
    assert all(x["additionalProperties"] is False for x in objects)
    assert all(set(x["required"]) == set(x["properties"]) for x in objects)

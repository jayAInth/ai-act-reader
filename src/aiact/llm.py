"""A small client for any OpenAI-compatible endpoint with JSON-schema output."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import httpx
from opentelemetry import trace
from pydantic import BaseModel, ValidationError

tracer = trace.get_tracer("aiact")
RETRY_STATUS = {429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """The model could not be reached or did not return usable output."""


class NotConfigured(LLMError):
    def __init__(self, missing: list[str]) -> None:
        super().__init__(
            f"No language model configured: {', '.join(missing)} not set. "
            "Set LLM_BASE_URL, LLM_API_KEY and LLM_MODEL (see .env.example). "
            "Search, the article reader and the recorded answers work without a model."
        )


@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


class Model(Protocol):
    name: str
    usage: Usage

    def ask[T: BaseModel](self, system: str, user: str, schema: type[T]) -> T: ...


def strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Pydantic schema in the strict form: every field required, nothing extra."""

    def tighten(node: Any) -> Any:
        if isinstance(node, list):
            return [tighten(x) for x in node]
        if not isinstance(node, dict):
            return node
        node = {k: tighten(v) for k, v in node.items() if k not in ("title", "default")}
        if node.get("type") == "object":
            node["additionalProperties"] = False
            node["required"] = list(node.get("properties", {}))
        return node

    result: dict[str, Any] = tighten(model.model_json_schema())
    return result


@dataclass
class ChatModel:
    base_url: str
    api_key: str
    name: str
    cache: Path | None = None
    timeout: float = 120.0
    usage: Usage = field(default_factory=Usage)
    transport: httpx.BaseTransport | None = None

    def __post_init__(self) -> None:
        # `name` becomes the model the endpoint reports; requests keep the name asked for.
        self.requested = self.name

    @classmethod
    def from_env(cls) -> ChatModel:
        names = ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")
        missing = [n for n in names if not os.environ.get(n)]
        if missing:
            raise NotConfigured(missing)
        cache = os.environ.get("LLM_CACHE_DIR")
        base, key, model = (os.environ[n] for n in names)
        return cls(base.rstrip("/"), key, model, Path(cache) if cache else None)

    def ask[T: BaseModel](self, system: str, user: str, schema: type[T]) -> T:
        payload = {
            "model": self.requested,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__.lower(),
                    "strict": True,
                    "schema": strict_schema(schema),
                },
            },
        }
        problem = ""
        for attempt in range(2):
            body = self._complete(payload, fresh=attempt > 0)
            try:
                text = body["choices"][0]["message"]["content"] or ""
                return schema.model_validate_json(_strip_fence(text))
            except (KeyError, IndexError, TypeError, ValidationError) as error:
                problem = str(error).splitlines()[0]
        raise LLMError(f"{self.name} did not return valid {schema.__name__} JSON: {problem}")

    def _complete(self, payload: dict[str, Any], fresh: bool) -> dict[str, Any]:
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        stored = self.cache / f"{digest[:32]}.json" if self.cache else None
        with tracer.start_as_current_span(f"chat {self.requested}") as span:
            span.set_attribute("gen_ai.operation.name", "chat")
            span.set_attribute("gen_ai.request.model", self.requested)
            span.set_attribute("gen_ai.output.type", "json")
            if stored and stored.exists() and not fresh:
                body: dict[str, Any] = json.loads(stored.read_text("utf-8"))
                span.set_attribute("aiact.cached", True)
            else:
                body = self._post(payload)
                if stored:
                    stored.parent.mkdir(parents=True, exist_ok=True)
                    stored.write_text(json.dumps(body, ensure_ascii=False), "utf-8")
            usage = body.get("usage") or {}
            tokens_in = int(usage.get("prompt_tokens") or 0)
            tokens_out = int(usage.get("completion_tokens") or 0)
            span.set_attribute("gen_ai.usage.input_tokens", tokens_in)
            span.set_attribute("gen_ai.usage.output_tokens", tokens_out)
        self.name = str(body.get("model") or self.name)
        self.usage.calls += 1
        self.usage.input_tokens += tokens_in
        self.usage.output_tokens += tokens_out
        return body

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        last = ""
        with httpx.Client(timeout=self.timeout, transport=self.transport) as client:
            for attempt in range(3):
                if attempt:
                    time.sleep(2**attempt)
                try:
                    response = client.post(
                        f"{self.base_url}/chat/completions", json=payload, headers=headers
                    )
                except httpx.HTTPError as error:
                    last = f"{type(error).__name__} for {self.base_url}"
                    continue
                if response.status_code == 200:
                    try:
                        body: dict[str, Any] = response.json()
                    except ValueError:
                        raise LLMError("the model endpoint did not return JSON") from None
                    return body
                last = f"HTTP {response.status_code}: {response.text[:200]}"
                if response.status_code not in RETRY_STATUS:
                    break
        raise LLMError(f"model request failed ({last})")


def _strip_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0]
    return text.strip()

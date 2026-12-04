from collections.abc import AsyncIterator
from typing import Any

from providers.base import Delta


class OpenAICompatibleLLM:
    """Streaming LLM adapter with tool calling."""

    def __init__(self, model: str):
        self.model = model

    async def chat(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None
    ) -> AsyncIterator[Delta]:
        _ = (messages, tools)
        yield Delta(text="", finish_reason="stop")


class FakeLLM:
    """Fake LLM adapter for deterministic tests."""

    def __init__(self, responses: list[list[Delta]] | None = None):
        self.responses = list(responses or [[Delta(text="How can I help you today?", finish_reason="stop")]])
        self.calls: list[dict[str, Any]] = []

    async def chat(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None
    ) -> AsyncIterator[Delta]:
        self.calls.append({"messages": messages, "tools": tools})
        deltas = self.responses.pop(0) if self.responses else [Delta(text="Okay.", finish_reason="stop")]
        for d in deltas:
            yield d

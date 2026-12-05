import json
from typing import Any, AsyncIterator

import httpx

from config import agent_settings
from providers.base import Delta


class OpenAICompatibleLLM:
    """Streaming OpenAI-compatible chat completions client with tool-calling support."""

    def __init__(
        self,
        model: str,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = 15.0,
    ):
        self.model = model
        self.base_url = (base_url or agent_settings.LLM_BASE_URL).rstrip("/")
        self.api_key = api_key if api_key is not None else agent_settings.LLM_API_KEY
        self.timeout = timeout
        self.last_usage: dict[str, int] = {}

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[Delta]:
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": True,
        }
        if tools:
            payload["tools"] = [{"type": "function", "function": t} for t in tools]

        tool_buf: dict[int, dict[str, str]] = {}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as resp:
                if resp.is_error:
                    body = (await resp.aread()).decode("utf-8", errors="replace")
                    raise httpx.HTTPStatusError(
                        f"{resp.status_code} {resp.reason_phrase}: {body}",
                        request=resp.request,
                        response=resp,
                    )
                async for line in resp.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data_str = line[6:].strip()
                    if data_str == "[DONE]":
                        break
                    chunk = json.loads(data_str)
                    if "usage" in chunk and chunk["usage"]:
                        u = chunk["usage"]
                        self.last_usage = {
                            "tokens_in": int(u.get("prompt_tokens", 0)),
                            "tokens_cached": int(
                                u.get("prompt_tokens_details", {}).get("cached_tokens", 0)
                            ),
                            "tokens_out": int(u.get("completion_tokens", 0)),
                        }
                    choices = chunk.get("choices", [])
                    if not choices:
                        continue
                    choice = choices[0]
                    delta = choice.get("delta", {})
                    text = delta.get("content") or ""
                    for tc in delta.get("tool_calls", []) or []:
                        idx = int(tc.get("index", 0))
                        entry = tool_buf.setdefault(idx, {"name": "", "arguments": ""})
                        fn = tc.get("function", {})
                        if fn.get("name"):
                            entry["name"] += fn["name"]
                        if fn.get("arguments"):
                            entry["arguments"] += fn["arguments"]

                    finish = choice.get("finish_reason")
                    if finish:
                        parsed_calls = []
                        for idx in sorted(tool_buf):
                            raw_args = tool_buf[idx]["arguments"] or "{}"
                            parsed_calls.append(
                                {
                                    "name": tool_buf[idx]["name"],
                                    "args": json.loads(raw_args),
                                }
                            )
                        yield Delta(text=text, tool_calls=parsed_calls, finish_reason=finish)
                    elif text:
                        yield Delta(text=text)


class FakeLLM:
    def __init__(self, responses: list[list[Delta]] | None = None):
        self._responses = list(responses) if responses else []
        self.calls: list[dict[str, Any]] = []

    async def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[Delta]:
        self.calls.append({"messages": messages, "tools": tools})
        if self._responses:
            for d in self._responses.pop(0):
                yield d
            return
        yield Delta(text="How can I help you today?", finish_reason="stop")

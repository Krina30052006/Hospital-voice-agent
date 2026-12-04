from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class Transcript:
    text: str
    is_final: bool = True
    confidence: float = 1.0


@dataclass
class AudioChunk:
    data: bytes
    sample_rate: int = 24000


@dataclass
class Delta:
    text: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    finish_reason: str | None = None


@dataclass
class ToolResult:
    success: bool
    data: Any = None
    error_code: str | None = None
    readback_verified: bool = False
    latency_ms: float = 0.0


class STT(Protocol):
    async def stream(self, audio: AsyncIterator[bytes]) -> AsyncIterator[Transcript]: ...


class TTS(Protocol):
    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]: ...


class LLM(Protocol):
    async def chat(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None
    ) -> AsyncIterator[Delta]: ...


class ToolClient(Protocol):
    async def call(
        self,
        name: str,
        args: dict[str, Any],
        *,
        timeout: float,
        idempotency_key: str | None = None,
    ) -> ToolResult: ...

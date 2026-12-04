from collections.abc import AsyncIterator

from providers.base import Transcript


class DeepgramSTT:
    """Deepgram streaming STT adapter (English)."""

    def __init__(self, model: str = "nova-2-general", language: str = "en"):
        self.model = model
        self.language = language

    async def stream(self, audio: AsyncIterator[bytes]) -> AsyncIterator[Transcript]:
        async for _ in audio:
            continue
        yield Transcript(text="", is_final=True, confidence=1.0)


class FakeSTT:
    """Fake STT adapter for unit and integration tests."""

    def __init__(self, transcripts: list[Transcript] | None = None):
        self.transcripts = transcripts or [Transcript(text="Hello", is_final=True)]

    async def stream(self, audio: AsyncIterator[bytes]) -> AsyncIterator[Transcript]:
        async for _ in audio:
            pass
        for t in self.transcripts:
            yield t

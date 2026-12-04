from collections.abc import AsyncIterator

from providers.base import AudioChunk


class CartesiaTTS:
    """Cartesia streaming TTS adapter (English)."""

    def __init__(self, voice_id: str = "en-calm-frontdesk"):
        self.voice_id = voice_id

    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]:
        async for text in text_stream:
            if text:
                yield AudioChunk(data=text.encode("utf-8"), sample_rate=24000)


class FakeTTS:
    """Fake TTS adapter for tests."""

    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]:
        async for text in text_stream:
            if text:
                yield AudioChunk(data=text.encode("utf-8"), sample_rate=24000)

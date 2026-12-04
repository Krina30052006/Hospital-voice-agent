import asyncio
import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from config import agent_settings
from events import handoff_event, state_event
from providers.base import TTS
from providers.registry import get_tts

logger = logging.getLogger(__name__)

DISCLOSURE_TEXT = (
    "Hello, you are talking to an AI assistant at Sunrise Multispeciality Hospital. "
    "This call may be logged. How can I help you today?"
)


class VoiceLoop:
    """Browser WebRTC voice loop with streaming TTS, barge-in, silence, and unclear speech handling."""

    def __init__(
        self,
        tts: TTS | None = None,
        turn_handler: Callable[[str], Awaitable[AsyncIterator[str] | str]] | None = None,
        publish_event: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        filler_delay_seconds: float = 1.2,
    ):
        self.tts = tts or get_tts("fake")
        self.turn_handler = turn_handler
        self.publish_event = publish_event
        self.filler_delay_seconds = filler_delay_seconds
        self._current_tts_task: asyncio.Task | None = None
        self._speaking = False
        self._unclear_count = 0
        self._silence_count = 0
        self.spoken_chunks: list[bytes] = []

    async def _emit(self, event: dict[str, Any]) -> None:
        if self.publish_event:
            await self.publish_event(event)

    async def speak_text(self, text: str) -> None:
        async def _single():
            yield text

        await self._speak_stream(_single())

    async def _speak_stream(self, text_stream: AsyncIterator[str]) -> None:
        self._speaking = True
        try:
            async for chunk in self.tts.synth(text_stream):
                self.spoken_chunks.append(chunk.data)
        except asyncio.CancelledError:
            logger.info("TTS interrupted by barge-in")
            raise
        finally:
            self._speaking = False

    async def start_call(self) -> None:
        await self._emit(state_event("GREETING"))
        await self.speak_text(DISCLOSURE_TEXT)

    async def on_user_speech_started(self) -> None:
        """Barge-in: cancel in-flight TTS immediately (<300ms)."""
        if self._current_tts_task and not self._current_tts_task.done():
            self._current_tts_task.cancel()
            try:
                await self._current_tts_task
            except asyncio.CancelledError:
                pass

    async def handle_transcript(self, text: str, confidence: float = 1.0) -> None:
        clean = text.strip()
        if not clean or confidence < 0.35:
            self._unclear_count += 1
            if self._unclear_count == 1:
                await self.speak_text("Sorry, I didn't catch that. Could you please repeat?")
            else:
                await self._emit(state_event("HANDOFF"))
                await self._emit(handoff_event("connecting", "Repeated unclear speech."))
                await self.speak_text("I'm having trouble hearing clearly. Let me connect you to our staff.")
            return

        self._unclear_count = 0
        self._silence_count = 0

        if not self.turn_handler:
            await self.speak_text(f"I heard: {clean}")
            return

        async def _run_response():
            result = await self.turn_handler(clean)
            if isinstance(result, str):
                await self.speak_text(result)
            else:
                await self._speak_stream(result)

        self._current_tts_task = asyncio.create_task(_run_response())
        try:
            await self._current_tts_task
        except asyncio.CancelledError:
            pass

    async def on_silence_timeout(self) -> bool:
        """Returns True if call should close after repeated silence."""
        self._silence_count += 1
        if self._silence_count == 1:
            await self.speak_text("Are you still there? How can I help you?")
            return False
        await self._emit(state_event("CLOSE"))
        await self.speak_text("Thank you for calling Sunrise Multispeciality Hospital. Goodbye.")
        return True


async def main() -> None:
    logger.info("VoiceLoop worker ready (LiveKit URL=%s)", agent_settings.LIVEKIT_URL)


if __name__ == "__main__":
    asyncio.run(main())

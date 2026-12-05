import asyncio
import json
import logging
import os
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

from config import agent_settings
from events import handoff_event, state_event
from metrics import CallMetricsTracker, TurnMetrics
from orchestrator import Orchestrator, SessionState
from providers.base import TTS
from providers.registry import get_llm, get_stt, get_tts
from tools import HospitalToolClient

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
        on_audio_chunk: Callable[[bytes, int], Awaitable[None]] | None = None,
    ):
        self.tts = tts or get_tts("fake")
        self.turn_handler = turn_handler
        self.publish_event = publish_event
        self.filler_delay_seconds = filler_delay_seconds
        self.on_audio_chunk = on_audio_chunk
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
                if self.on_audio_chunk:
                    await self.on_audio_chunk(chunk.data, chunk.sample_rate)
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


async def handle_ui_action(
    payload: dict[str, Any],
    orchestrator: Orchestrator,
    loop: VoiceLoop,
) -> None:
    """Route incoming UI data-channel actions into Orchestrator/VoiceLoop."""
    action = payload.get("action")
    if action == "select_slot":
        slot_id = payload.get("slot_id", "")
        await loop.handle_transcript(f"I select slot {slot_id}")
    elif action == "confirm":
        await loop.handle_transcript("yes")
    elif action == "decline":
        await loop.handle_transcript("no")
    elif action == "request_human":
        await loop.handle_transcript("Please connect me to a human")
    elif action == "mute":
        logger.info("Caller mute state: %s", payload.get("muted"))


async def run_livekit_session(ctx: Any) -> None:
    """LiveKit worker entrypoint for a single call room."""
    await ctx.connect()
    call_id = getattr(ctx.room, "name", None) or str(uuid.uuid4())
    tools = HospitalToolClient(call_id=call_id)
    session = SessionState(call_id=call_id)
    # Validate login-issued call token from participant metadata if present
    meta_raw = getattr(getattr(ctx.room, "local_participant", None), "metadata", "") or ""
    if meta_raw:
        try:
            meta = json.loads(meta_raw)
            if meta.get("call_token"):
                import httpx
                async with httpx.AsyncClient(timeout=4.0) as client:
                    resp = await client.post(
                        f"{agent_settings.BACKEND_URL}/calls/validate-token",
                        headers={"X-Agent-Key": agent_settings.AGENT_API_KEY},
                        json={"token": meta["call_token"]},
                    )
                    if resp.status_code == 200:
                        data = resp.json().get("data", {})
                        session.verified_patient_id = data.get("patient_id")
                        session.verified_via = "login"
        except Exception as exc:
            logger.warning("Call token validation failed: %s", exc)
    orchestrator = Orchestrator(
        session,
        tools,
        fast_llm=get_llm("fast"),
        strong_llm=get_llm("strong"),
    )
    metrics = CallMetricsTracker(call_id=call_id)
    turn_idx = 0

    async def _publish(ev: dict[str, Any]) -> None:
        data = json.dumps(ev).encode("utf-8")
        await ctx.room.local_participant.publish_data(data, reliable=True)

    async def _turn_handler(text: str) -> str:
        nonlocal turn_idx
        turn_idx += 1
        t0 = time.perf_counter()
        reply = await orchestrator.handle_turn(text)
        logger.info("Agent reply: %s", reply)
        for ev in orchestrator.events:
            await _publish(ev)
        orchestrator.events.clear()
        await _publish({"type": "transcript", "speaker": "agent", "text": reply, "is_final": True})
        latency_ms = (time.perf_counter() - t0) * 1000
        metrics.record_turn(
            TurnMetrics(
                turn=turn_idx,
                transcript=text,
                intent=session.intent or "unknown",
                route="fast",
                tools=[],
                turn_latency_ms=latency_ms,
                tts_chars=len(reply),
            )
        )
        return reply

    from livekit import rtc

    audio_source = rtc.AudioSource(sample_rate=agent_settings.AUDIO_SAMPLE_RATE, num_channels=1)
    agent_track = rtc.LocalAudioTrack.create_audio_track("agent-voice", audio_source)
    await ctx.room.local_participant.publish_track(agent_track)

    tts = get_tts()

    async def _on_audio_chunk(pcm_bytes: bytes, sample_rate: int) -> None:
        if not pcm_bytes or len(pcm_bytes) % 2 != 0:
            return
        frame = rtc.AudioFrame(
            data=pcm_bytes,
            sample_rate=sample_rate,
            num_channels=1,
            samples_per_channel=len(pcm_bytes) // 2,
        )
        try:
            await audio_source.capture_frame(frame)
        except Exception:
            pass

    loop = VoiceLoop(
        tts=tts,
        turn_handler=_turn_handler,
        publish_event=_publish,
        on_audio_chunk=_on_audio_chunk,
    )
    stt = get_stt()

    async def _consume_mic_track(track: rtc.Track) -> None:
        try:
            logger.info("Subscribed to caller audio track, starting STT stream")
            audio_stream = rtc.AudioStream(track, sample_rate=16000, num_channels=1)

            async def _pcm_iter():
                async for ev in audio_stream:
                    yield bytes(ev.frame.data)

            async for t in stt.stream(_pcm_iter()):
                logger.info("STT transcript (final=%s): %s", t.is_final, t.text)
                await _publish(
                    {"type": "transcript", "speaker": "caller", "text": t.text, "is_final": t.is_final}
                )
                if t.is_final and t.text.strip():
                    await loop.on_user_speech_started()
                    await loop.handle_transcript(t.text, t.confidence)
        except Exception as exc:
            logger.exception("Mic track / STT error: %s", exc)

    @ctx.room.on("track_subscribed")
    def _on_track_subscribed(track: rtc.Track, publication: Any, participant: Any) -> None:
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            asyncio.create_task(_consume_mic_track(track))

    for p in ctx.room.remote_participants.values():
        for pub in p.track_publications.values():
            if pub.track and pub.track.kind == rtc.TrackKind.KIND_AUDIO:
                asyncio.create_task(_consume_mic_track(pub.track))

    @ctx.room.on("data_received")
    def _on_data(packet: Any) -> None:
        try:
            payload = json.loads(packet.data.decode("utf-8"))
            asyncio.create_task(handle_ui_action(payload, orchestrator, loop))
        except Exception as exc:
            logger.warning("Invalid data-channel payload: %s", exc)

    await loop.start_call()

    silence_task: asyncio.Task | None = None

    async def _silence_watcher() -> None:
        while True:
            await asyncio.sleep(agent_settings.SILENCE_TIMEOUT_SECONDS)
            should_close = await loop.on_silence_timeout()
            if should_close:
                break

    silence_task = asyncio.create_task(_silence_watcher())
    try:
        while getattr(ctx.room, "connection_state", None) != "disconnected":
            await asyncio.sleep(0.5)
    finally:
        silence_task.cancel()
        if metrics.turns:
            await metrics.post_turn(metrics.turns[-1])


def _run_worker() -> None:
    if os.getenv("AGENT_MODE", "").lower() == "fake":
        asyncio.run(main())
        return

    logger.info("VoiceLoop worker ready (LiveKit URL=%s)", agent_settings.LIVEKIT_URL)
    from livekit.agents import WorkerOptions, cli

    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=run_livekit_session,
            ws_url=agent_settings.LIVEKIT_URL,
            api_key=agent_settings.LIVEKIT_API_KEY,
            api_secret=agent_settings.LIVEKIT_API_SECRET,
        )
    )


if __name__ == "__main__":
    _run_worker()

import asyncio

import pytest

from main import DISCLOSURE_TEXT, VoiceLoop
from providers.tts import FakeTTS


@pytest.mark.asyncio
async def test_start_call_plays_disclosure():
    events = []

    async def pub(ev):
        events.append(ev)

    loop = VoiceLoop(tts=FakeTTS(), publish_event=pub)
    await loop.start_call()

    assert events[0]["state"] == "GREETING"
    assert b"".join(loop.spoken_chunks).decode("utf-8") == DISCLOSURE_TEXT


@pytest.mark.asyncio
async def test_barge_in_cancels_inflight_tts():
    async def slow_handler(text: str):
        async def gen():
            yield "First sentence. "
            await asyncio.sleep(5.0)
            yield "Second sentence."
        return gen()

    loop = VoiceLoop(tts=FakeTTS(), turn_handler=slow_handler)
    task = asyncio.create_task(loop.handle_transcript("Tell me about OPD timings"))
    await asyncio.sleep(0.05)
    await loop.on_user_speech_started()
    await task

    spoken = b"".join(loop.spoken_chunks).decode("utf-8")
    assert "First sentence." in spoken
    assert "Second sentence." not in spoken


@pytest.mark.asyncio
async def test_silence_and_unclear_speech():
    events = []

    async def pub(ev):
        events.append(ev)

    loop = VoiceLoop(tts=FakeTTS(), publish_event=pub)
    assert await loop.on_silence_timeout() is False
    assert await loop.on_silence_timeout() is True
    assert events[-1]["state"] == "CLOSE"

    await loop.handle_transcript("...", confidence=0.1)
    await loop.handle_transcript("...", confidence=0.1)
    assert any(e.get("type") == "handoff" for e in events)

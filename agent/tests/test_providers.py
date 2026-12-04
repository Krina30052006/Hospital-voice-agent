import pytest

from providers.base import Delta, Transcript
from providers.llm import FakeLLM
from providers.registry import get_llm, get_stt, get_tts
from providers.stt import DeepgramSTT, FakeSTT
from providers.tts import ElevenLabsTTS, FakeTTS


def test_registry_swaps_providers_without_code_change():
    assert isinstance(get_stt("deepgram"), DeepgramSTT)
    assert isinstance(get_stt("fake"), FakeSTT)
    assert isinstance(get_tts("elevenlabs"), ElevenLabsTTS)
    assert isinstance(get_tts("fake"), FakeTTS)
    assert isinstance(get_llm("fast", model_override="fake"), FakeLLM)


@pytest.mark.asyncio
async def test_fake_adapters_end_to_end():
    stt = FakeSTT([Transcript(text="I want to book an appointment", is_final=True)])
    llm = FakeLLM([[Delta(text="Sure, which department?", finish_reason="stop")]])
    tts = FakeTTS()

    async def empty_audio():
        yield b"audio"

    transcripts = [t async for t in stt.stream(empty_audio())]
    assert transcripts[0].text == "I want to book an appointment"

    async def text_stream():
        async for d in llm.chat([{"role": "user", "content": transcripts[0].text}]):
            if d.text:
                yield d.text

    chunks = [c async for c in tts.synth(text_stream())]
    assert b"".join(c.data for c in chunks) == b"Sure, which department?"

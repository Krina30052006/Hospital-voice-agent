"""Smoke test for STT -> LLM (with 1 tool schema) -> TTS pipeline with per-stage latency."""
import asyncio
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from providers.registry import get_llm, get_stt, get_tts


async def _run(wav_path: str | None = None) -> None:
    stt = get_stt()
    llm = get_llm("fast")
    tts = get_tts()

    async def _audio_gen():
        if wav_path and Path(wav_path).exists():
            yield Path(wav_path).read_bytes()
        else:
            yield b"\x00" * 3200

    t0 = time.perf_counter()
    transcripts = [t async for t in stt.stream(_audio_gen())]
    stt_ms = (time.perf_counter() - t0) * 1000
    user_text = transcripts[-1].text if transcripts else "What are the OPD timings?"

    t1 = time.perf_counter()
    reply_parts = []
    async for d in llm.chat(
        [{"role": "user", "content": user_text}],
        tools=[{"name": "search_kb", "description": "Search hospital KB", "parameters": {"type": "object", "properties": {"query": {"type": "string"}}}}],
    ):
        if d.text:
            reply_parts.append(d.text)
    llm_ms = (time.perf_counter() - t1) * 1000
    reply_text = "".join(reply_parts) or "OPD is open 9 AM to 5 PM."

    async def _text_gen():
        yield reply_text

    t2 = time.perf_counter()
    audio_bytes = sum(len(c.data) async for c in tts.synth(_text_gen()))
    tts_ms = (time.perf_counter() - t2) * 1000

    print(f"STT ({type(stt).__name__}): {stt_ms:.1f} ms -> {user_text!r}")
    print(f"LLM ({type(llm).__name__}): {llm_ms:.1f} ms -> {reply_text!r}")
    print(f"TTS ({type(tts).__name__}): {tts_ms:.1f} ms -> {audio_bytes} bytes")


if __name__ == "__main__":
    asyncio.run(_run(sys.argv[1] if len(sys.argv) > 1 else None))

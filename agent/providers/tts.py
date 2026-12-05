import asyncio
from typing import AsyncIterator

import httpx

from config import agent_settings
from providers.base import AudioChunk


class ElevenLabsTTS:
    """Streaming ElevenLabs TTS outputting 24 kHz mono PCM, cancellable mid-stream."""

    def __init__(
        self,
        voice_id: str = "21m00Tcm4TlvDq8ikWAM",
        model_id: str = "eleven_turbo_v2_5",
        api_key: str | None = None,
        sample_rate: int = agent_settings.AUDIO_SAMPLE_RATE,
    ):
        self.voice_id = voice_id
        self.model_id = model_id
        self.api_key = api_key if api_key is not None else agent_settings.ELEVENLABS_API_KEY
        self.sample_rate = sample_rate

    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]:
        if not self.api_key:
            async for part in text_stream:
                if part:
                    yield AudioChunk(data=part.encode("utf-8"), sample_rate=self.sample_rate)
            return

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}/stream?output_format=pcm_{self.sample_rate}"
        headers = {"xi-api-key": self.api_key, "Content-Type": "application/json"}

        async with httpx.AsyncClient(timeout=15.0) as client:
            async for part in text_stream:
                clean = part.strip()
                if not clean:
                    continue
                payload = {"text": clean, "model_id": self.model_id}
                async with client.stream("POST", url, headers=headers, json=payload) as resp:
                    resp.raise_for_status()
                    async for raw_bytes in resp.aiter_bytes(chunk_size=4096):
                        if raw_bytes:
                            yield AudioChunk(data=raw_bytes, sample_rate=self.sample_rate)


class PiperTTS:
    """Free local TTS using piper-tts, yielding 24 kHz mono PCM chunks."""

    def __init__(
        self,
        model: str | None = None,
        sample_rate: int = agent_settings.AUDIO_SAMPLE_RATE,
    ):
        self.model = model or agent_settings.PIPER_MODEL
        self.sample_rate = sample_rate

    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]:
        async for part in text_stream:
            clean = part.strip()
            if not clean:
                continue
            proc = await asyncio.create_subprocess_exec(
                "piper",
                "--model",
                self.model,
                "--output-raw",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
            )
            assert proc.stdin is not None and proc.stdout is not None
            proc.stdin.write(clean.encode("utf-8"))
            await proc.stdin.drain()
            proc.stdin.close()
            try:
                while True:
                    chunk = await proc.stdout.read(4096)
                    if not chunk:
                        break
                    yield AudioChunk(data=chunk, sample_rate=self.sample_rate)
            finally:
                if proc.returncode is None:
                    proc.terminate()
                    await proc.wait()


class EdgeTTS:
    """Free neural TTS using edge-tts, decoded to 24 kHz mono PCM via PyAV."""

    def __init__(
        self,
        voice: str = "en-IN-NeerjaNeural",
        sample_rate: int = agent_settings.AUDIO_SAMPLE_RATE,
    ):
        self.voice = voice
        self.sample_rate = sample_rate

    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]:
        import io
        import av
        import edge_tts

        async for part in text_stream:
            clean = part.strip()
            if not clean:
                continue
            comm = edge_tts.Communicate(clean, self.voice)
            mp3_buf = bytearray()
            async for msg in comm.stream():
                if msg["type"] == "audio":
                    mp3_buf.extend(msg["data"])
            if not mp3_buf:
                continue
            container = av.open(io.BytesIO(bytes(mp3_buf)), format="mp3")
            resampler = av.AudioResampler(format="s16", layout="mono", rate=self.sample_rate)
            for frame in container.decode(audio=0):
                for resampled in resampler.resample(frame):
                    pcm = resampled.to_ndarray().tobytes()
                    if pcm:
                        yield AudioChunk(data=pcm, sample_rate=self.sample_rate)


class FakeTTS:
    async def synth(self, text_stream: AsyncIterator[str]) -> AsyncIterator[AudioChunk]:
        async for part in text_stream:
            if part:
                yield AudioChunk(data=part.encode("utf-8"), sample_rate=agent_settings.AUDIO_SAMPLE_RATE)

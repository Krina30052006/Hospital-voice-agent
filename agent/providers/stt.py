import asyncio
import json
import math
from typing import AsyncIterator

from config import agent_settings
from providers.base import Transcript


class DeepgramSTT:
    """Real-time English STT over Deepgram WebSocket."""

    def __init__(
        self,
        model: str = "nova-2-general",
        language: str = "en",
        api_key: str | None = None,
        sample_rate: int = 16000,
    ):
        self.model = model
        self.language = language
        self.api_key = api_key if api_key is not None else agent_settings.DEEPGRAM_API_KEY
        self.sample_rate = sample_rate

    async def stream(self, audio: AsyncIterator[bytes]) -> AsyncIterator[Transcript]:
        if not self.api_key:
            async for _ in audio:
                pass
            return

        import websockets

        url = (
            f"wss://api.deepgram.com/v1/listen?model={self.model}&language={self.language}"
            f"&encoding=linear16&sample_rate={self.sample_rate}&interim_results=true"
        )
        headers = {"Authorization": f"Token {self.api_key}"}

        async with websockets.connect(url, additional_headers=headers) as ws:
            async def _sender():
                async for chunk in audio:
                    if chunk:
                        await ws.send(chunk)
                await ws.send(json.dumps({"type": "CloseStream"}))

            async def _keepalive():
                while True:
                    await asyncio.sleep(5.0)
                    await ws.send(json.dumps({"type": "KeepAlive"}))

            sender_task = asyncio.create_task(_sender())
            keepalive_task = asyncio.create_task(_keepalive())
            try:
                async for raw in ws:
                    msg = json.loads(raw)
                    alts = msg.get("channel", {}).get("alternatives", [])
                    if not alts:
                        continue
                    text = alts[0].get("transcript", "").strip()
                    if not text:
                        continue
                    yield Transcript(
                        text=text,
                        is_final=bool(msg.get("is_final", False)),
                        confidence=float(alts[0].get("confidence", 1.0)),
                    )
            finally:
                for t in (sender_task, keepalive_task):
                    if not t.done():
                        t.cancel()


class WhisperSTT:
    """Free local English STT using faster-whisper with VAD segmentation."""

    def __init__(self, model_size: str | None = None):
        self.model_size = model_size or agent_settings.WHISPER_MODEL
        self._model = None

    def _get_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8")
        return self._model

    async def stream(self, audio: AsyncIterator[bytes]) -> AsyncIterator[Transcript]:
        buf = bytearray()
        async for chunk in audio:
            buf.extend(chunk)
        if not buf:
            return

        def _transcribe():
            import io
            import wave

            wav_io = io.BytesIO()
            with wave.open(wav_io, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(bytes(buf))
            wav_io.seek(0)
            model = self._get_model()
            segments, _ = model.transcribe(wav_io, language="en", vad_filter=True)
            out = []
            for seg in segments:
                txt = seg.text.strip()
                if txt:
                    conf = max(0.0, min(1.0, math.exp(getattr(seg, "avg_logprob", -0.2))))
                    out.append(Transcript(text=txt, is_final=True, confidence=conf))
            return out

        for t in await asyncio.to_thread(_transcribe):
            yield t


class FakeSTT:
    def __init__(self, transcripts: list[Transcript] | None = None):
        self._transcripts = transcripts or [Transcript(text="Hello", is_final=True)]

    async def stream(self, audio: AsyncIterator[bytes]) -> AsyncIterator[Transcript]:
        async for _ in audio:
            pass
        for t in self._transcripts:
            yield t

from config import agent_settings
from providers.base import LLM, STT, TTS
from providers.llm import FakeLLM, OpenAICompatibleLLM
from providers.stt import DeepgramSTT, FakeSTT, WhisperSTT
from providers.tts import EdgeTTS, ElevenLabsTTS, FakeTTS, PiperTTS


def get_stt(provider: str | None = None) -> STT:
    name = (provider or agent_settings.STT_PROVIDER).lower()
    if name == "fake":
        return FakeSTT()
    if name == "deepgram":
        return DeepgramSTT()
    if name == "whisper":
        return WhisperSTT()
    raise ValueError(f"Unsupported STT_PROVIDER: {name}")


def get_tts(provider: str | None = None) -> TTS:
    name = (provider or agent_settings.TTS_PROVIDER).lower()
    if name == "fake":
        return FakeTTS()
    if name == "elevenlabs":
        return ElevenLabsTTS()
    if name == "piper":
        return PiperTTS()
    if name == "edge":
        return EdgeTTS()
    raise ValueError(f"Unsupported TTS_PROVIDER: {name}")


def get_llm(route: str = "fast", model_override: str | None = None) -> LLM:
    model = model_override or (
        agent_settings.LLM_STRONG if route == "strong" else agent_settings.LLM_FAST
    )
    if model.lower() == "fake":
        return FakeLLM()
    return OpenAICompatibleLLM(model=model)

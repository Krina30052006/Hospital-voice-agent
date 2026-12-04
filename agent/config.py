from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    STT_PROVIDER: str = "deepgram"
    TTS_PROVIDER: str = "elevenlabs"
    LLM_FAST: str = "gemini-2.5-flash"
    LLM_STRONG: str = "gemini-2.5-pro"

    TOOL_TIMEOUT_SECONDS: float = 4.0
    TOOL_RETRY_COUNT: int = 1
    VERIFY_MAX_ATTEMPTS: int = 3
    SILENCE_TIMEOUT_SECONDS: float = 10.0
    KB_SCORE_THRESHOLD: float = 0.25

    BACKEND_URL: str = "http://localhost:8000"
    AGENT_API_KEY: str = "dev-agent-key"

    LIVEKIT_URL: str = "wss://localhost:7880"
    LIVEKIT_API_KEY: str = ""
    LIVEKIT_API_SECRET: str = ""


agent_settings = AgentSettings()

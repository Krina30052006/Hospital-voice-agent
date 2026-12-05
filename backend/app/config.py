from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB: str = "sunrise_hospital"
    AGENT_API_KEY: str = "dev-agent-key"
    JWT_SECRET: str = "dev-jwt-secret-change-in-prod"
    COOKIE_SECURE: bool = False
    SESSION_HOURS_PATIENT: int = 8
    SESSION_HOURS_ADMIN: int = 2
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIMENSIONS: int = 384
    EMBEDDINGS_PROVIDER: str = "sentence-transformers"
    KB_SCORE_THRESHOLD: float = 0.5
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]


settings = Settings()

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
    DASHBOARD_PASSWORD: str = "dev-dashboard-password"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSIONS: int = 1536
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]


settings = Settings()

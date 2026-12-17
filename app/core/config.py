from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "OpsPilot AI"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./data/opspilot.db"
    log_level: str = "INFO"

    # Optional API key gate. Empty means no authentication (local MVP default).
    api_key: str = ""

    # LLM provider configuration: "ollama", "openai" or "none".
    llm_provider: str = "ollama"
    llm_model: str = "llama3.1"
    ollama_base_url: str = "http://localhost:11434"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_timeout_seconds: float = 30.0
    llm_max_tokens: int = 1024

    # Maximum number of customer follow-up emails drafted in one workflow.
    max_email_drafts: int = 10

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

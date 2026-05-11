from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_POLICIES = Path(__file__).resolve().parent.parent.parent / "policies"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./sentinel.db"
    policies_dir: Path | None = Field(default=None, validation_alias="POLICIES_DIR")
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Optional AI (OpenAI-compatible)
    ai_enabled: bool = False
    openai_api_key: str | None = None
    openai_base_url: str | None = None
    openai_model: str = "gpt-4o-mini"
    ai_only_on_ambiguous: bool = True
    ai_timeout_seconds: float = 3.0
    ai_risk_adjustment_clamp: int = 15

    def resolved_policies_dir(self) -> Path:
        return self.policies_dir if self.policies_dir is not None else _DEFAULT_POLICIES


settings = Settings()

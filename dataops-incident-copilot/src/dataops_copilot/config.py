from __future__ import annotations

import os
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator, model_validator

AppEnv = Literal["local", "ci", "prod"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]
LLMProvider = Literal["none", "gemini", "openai", "bedrock", "ollama"]

_ENV_FIELD_MAP: dict[str, str] = {
    "APP_ENV": "app_env",
    "LOG_LEVEL": "log_level",
    "POSTGRES_DSN": "postgres_dsn",
    "MINIO_ENDPOINT": "minio_endpoint",
    "MINIO_ACCESS_KEY": "minio_access_key",
    "MINIO_SECRET_KEY": "minio_secret_key",
    "LLM_PROVIDER": "llm_provider",
    "LLM_API_KEY": "llm_api_key",
}


def _parse_env_file(path: Path) -> dict[str, str]:
    """Read simple KEY=VALUE lines from a local .env file without extra dependencies."""
    if not path.is_file():
        return {}

    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_val = line.split("=", 1)
        cleaned_key = key.strip()
        cleaned_val = raw_val.strip().strip('"').strip("'")
        values[cleaned_key] = cleaned_val
    return values


class Settings(BaseModel):
    """Validated runtime configuration loaded from environment variables."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    app_env: AppEnv = "local"
    log_level: LogLevel = "INFO"

    postgres_dsn: SecretStr = Field(
        ...,
        description="PostgreSQL connection DSN (with pgvector enabled).",
    )
    minio_endpoint: str = Field(
        ...,
        description="S3-compatible object store endpoint URL.",
    )
    minio_access_key: str = Field(..., min_length=1)
    minio_secret_key: SecretStr = Field(...)

    llm_provider: LLMProvider = "none"
    llm_api_key: SecretStr | None = None

    @field_validator("minio_endpoint")
    @classmethod
    def validate_minio_endpoint(cls, value: str) -> str:
        normalized = value.strip().rstrip("/")
        if not normalized.startswith(("http://", "https://")):
            raise ValueError("MINIO_ENDPOINT must start with 'http://' or 'https://'")
        return normalized

    @field_validator("postgres_dsn")
    @classmethod
    def validate_postgres_dsn(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw.startswith(("postgresql://", "postgresql+psycopg://", "postgres://")):
            raise ValueError("POSTGRES_DSN must use a PostgreSQL URI scheme")
        return SecretStr(raw)

    @model_validator(mode="after")
    def validate_llm_credentials(self) -> Settings:
        """Fail fast if an API-key LLM provider is selected without a key."""
        providers_requiring_key = {"gemini", "openai"}
        if self.llm_provider in providers_requiring_key:
            secret = self.llm_api_key.get_secret_value().strip() if self.llm_api_key else ""
            if not secret:
                raise ValueError(
                    f"LLM_API_KEY is required when LLM_PROVIDER='{self.llm_provider}'"
                )
        return self

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
        env_file: Path | None = Path(".env"),
    ) -> Settings:
        """Load and validate Settings from an optional .env file and environment mapping."""
        merged: dict[str, str] = {}
        if env_file is not None:
            merged.update(_parse_env_file(env_file))

        source = os.environ if environ is None else environ
        for key, value in source.items():
            merged[key.upper()] = value

        payload: dict[str, object] = {}
        for env_key, field_name in _ENV_FIELD_MAP.items():
            if env_key in merged:
                raw_value = merged[env_key]
                # Treat an empty optional LLM_API_KEY as unset rather than an empty secret.
                if field_name == "llm_api_key" and not raw_value.strip():
                    payload[field_name] = None
                else:
                    payload[field_name] = raw_value

        return cls.model_validate(payload)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance for the current process."""
    return Settings.from_env()

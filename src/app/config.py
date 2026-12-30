"""Settings from environment variables, then a local .env file.

In the cluster, secrets arrive as environment variables from the `app-secrets`
Secret, which the Vault Secrets Operator keeps in sync with
`secret/k8s/<app>/app`. Locally, put the same names in `.env`.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "poc-template"
    app_version: str = "dev"
    port: int = 8080
    log_level: str = "info"

    # Local LLM box most POCs talk to. Override per app.
    ollama_host: str = "http://192.168.2.167:11434"
    ollama_model: str = "qwen2.5:7b"


@lru_cache
def get_settings() -> Settings:
    return Settings()

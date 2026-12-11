from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    model_registry_path: str = "../data/models.json"
    experiments_path: str = "../data/experiments.json"
    max_loaded_models: int = 1
    max_input_chars: int = 4000
    max_concurrent_inferences: int = 1
    requests_per_minute: int = 60
    cors_origins: str = "http://localhost:3000"
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    telemetry_retention: int = 10000

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", protected_namespaces=("settings_",))

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "MachinaOne Research Assistant"
    environment: str = "production"
    scrapeatlas_base_url: str = "https://api.scrapeatlas.com"
    scrapeatlas_api_key: str = ""
    scrapeatlas_timeout_seconds: float = 60.0
    scrapeatlas_reddit_max_posts: int = 20
    producthunt_limit: int = 20
    coreweave_base_url: str = "https://api.inference.wandb.ai/v1"
    coreweave_api_key: str = ""
    coreweave_model: str = "meta-llama/Llama-3.1-8B-Instruct"
    coreweave_project: str = ""
    llm_timeout_seconds: float = 90.0
    max_content_chars_per_item: int = 5000
    max_total_context_chars: int = 45000
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

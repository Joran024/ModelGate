from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://modelgate:modelgate@localhost:5435/modelgate"
    redis_url: str = "redis://localhost:6382/0"
    api_key: str = "modelgate-local-key"
    rate_limit_per_minute: int = 60
    provider_a_base_url: str = ""
    provider_a_api_key: str = ""
    provider_a_model: str = ""
    provider_b_base_url: str = ""
    provider_b_api_key: str = ""
    provider_b_model: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

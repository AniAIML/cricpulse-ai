from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    app_name: str = "CricPulse AI"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./cricpulse.db"
    cors_origins: str = "http://localhost:3000,http://localhost:3010,http://16.178.217.215:8080"

    jwt_secret_key: str = "cricpulse-dev-secret-change-in-prod-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7

    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_jwt_secret: str = ""

    cache_backend: str = "memory"
    redis_url: str = ""

    cricket_provider: str = "auto"
    cricapi_key: str = ""
    cricapi_base_url: str = "https://api.cricapi.com/v1"
    sportmonks_api_token: str = ""
    sportmonks_base_url: str = "https://cricket.sportmonks.com/api/v2.0"
    entitysport_token: str = ""
    entitysport_base_url: str = "https://rest.entitysport.com/v2"

    ai_provider: str = "auto"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    bedrock_enabled: bool = False
    bedrock_region: str = "ap-southeast-2"
    bedrock_model: str = "apac.amazon.nova-lite-v1:0"

    fcm_server_key: str = ""


settings = Settings()

from pydantic_settings import BaseSettings
from typing import Optional
from pydantic import field_validator

class Settings(BaseSettings):
    """Application configuration"""
    
    # API Keys
    openai_api_key: Optional[str] = "your-openai-api-key-here"
    tavily_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    mistral_api_key: Optional[str] = None
    azure_di_endpoint: Optional[str] = None
    azure_di_key: Optional[str] = None
    databricks_host: Optional[str] = None
    databricks_token: Optional[str] = None
    
    # Model Configuration
    llm_model: str = "claude-sonnet-4-20250514"
    vision_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-large"
    
    # Application Settings
    debug: bool = True
    log_level: str = "INFO"

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug_flag(cls, value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on", "debug"}:
                return True
            if lowered in {"0", "false", "no", "off", "release", "prod", "production"}:
                return False
        return bool(value)
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"

settings = Settings()

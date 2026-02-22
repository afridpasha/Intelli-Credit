from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    """Application configuration"""
    
    # API Keys
    openai_api_key: Optional[str] = "your-openai-api-key-here"
    tavily_api_key: Optional[str] = None
    
    # Model Configuration
    llm_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-large"
    
    # Application Settings
    debug: bool = True
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"

settings = Settings()

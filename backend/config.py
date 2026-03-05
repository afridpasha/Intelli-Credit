from typing import Optional
from pydantic import field_validator
from pathlib import Path

try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings  # Fallback for older pydantic versions

class Settings(BaseSettings):
    """Application configuration"""
    
    # API Keys
    openai_api_key: Optional[str] = None
    tavily_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    mistral_api_key: Optional[str] = None
    mistral_ocr_endpoint: str = "https://api.mistral.ai/v1/ocr"
    mistral_ocr_model: str = "mistral-ocr-3"
    azure_di_endpoint: Optional[str] = None
    azure_di_key: Optional[str] = None
    azure_di_model_id: str = "prebuilt-layout"
    azure_di_api_version: str = "2024-11-30"
    databricks_host: Optional[str] = None
    databricks_token: Optional[str] = None
    databricks_sql_warehouse_id: Optional[str] = None
    databricks_silver_table: str = "intelli_credit.silver.agent1_ingestion"
    databricks_agent1_job_id: Optional[int] = None

    # Live connector endpoints
    gst_provider_base_url: Optional[str] = None
    gst_provider_token: Optional[str] = None
    gst_provider_returns_endpoint: str = "/returns/summary"

    mca_api_base_url: Optional[str] = None
    mca_api_key: Optional[str] = None
    mca_api_charges_endpoint: str = "/mca/charges"

    ecourts_api_base_url: Optional[str] = None
    ecourts_api_key: Optional[str] = None
    ecourts_api_search_endpoint: str = "/ecourts/cases/search"

    cibil_api_base_url: Optional[str] = None
    cibil_api_key: Optional[str] = None
    cibil_api_report_endpoint: str = "/cibil/cmr/report"

    # OCR and multimodal runtime controls
    enable_paddle_ocr: bool = False
    whisper_model: str = "whisper-1"
    live_provider_timeout_sec: int = 90
    azure_di_poll_timeout_sec: int = 180
    azure_di_poll_interval_sec: int = 3
    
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

    @field_validator("enable_paddle_ocr", mode="before")
    @classmethod
    def parse_bool_flags(cls, value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on", "enabled"}:
                return True
            if lowered in {"0", "false", "no", "off", "disabled"}:
                return False
        return bool(value)
    
    class Config:
        # Look for .env in project root (parent of backend directory)
        env_file = str(Path(__file__).parent.parent / ".env")
        env_file_encoding = 'utf-8'
        case_sensitive = False
        extra = "ignore"

settings = Settings()

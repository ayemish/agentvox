"""
Application configuration management using Pydantic settings.
Handles environment variables and configuration validation.
"""
import os
from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application settings
    environment: str = Field("development", description="Environment: development, staging, production")
    port: int = Field(8000, description="Application port")
    debug: bool = Field(False, description="Debug mode")
    log_level: str = Field("INFO", description="Logging level")
    
    # OpenAI Configuration
    openai_api_key: Optional[str] = Field(None, description="OpenAI API key")
    openai_model: str = Field("gpt-4", description="OpenAI model to use")
    
    # OpenRouter Configuration
    openrouter_api_key: Optional[str] = Field(None, description="OpenRouter API key")
    openrouter_base_url: str = Field("https://openrouter.ai/api/v1", description="OpenRouter API base URL")
    
    # Model Selection Per Agent
    master_orchestrator_model: str = Field("openai/gpt-4o-mini", description="Model for Master Orchestrator")
    communication_agent_model: str = Field("openai/gpt-4o-mini", description="Model for Communication Agent")
    appointment_agent_model: str = Field("openai/gpt-4o-mini", description="Model for Appointment Agent")
    crm_integration_agent_model: str = Field("openai/gpt-4o-mini", description="Model for CRM Integration Agent")
    ai_reasoning_model: str = Field("openai/gpt-4o", description="Model for AI Reasoning service")
    emergency_agent_model: str = Field("openai/gpt-4o", description="Model for Emergency Agent (needs best reasoning)")
    
    # LLM Provider Selection
    llm_provider: str = Field("openrouter", description="LLM provider: openai, openrouter")
    use_different_models_per_agent: bool = Field(True, description="Whether to use different models for different agents")
    
    # Supabase Configuration
    supabase_url: Optional[str] = Field(None, description="Supabase project URL")
    supabase_anon_key: Optional[str] = Field(None, alias="SUPABASE_KEY", description="Supabase anon key")
    supabase_service_key: Optional[str] = Field(None, alias="SUPABASE_SERVICE_ROLE_KEY", description="Supabase service key")
    supabase_db_password: Optional[str] = Field(None, description="Supabase database password for direct connections")
    supabase_db_user: Optional[str] = Field(None, description="Supabase database user for direct connections")
    supabase_db_name: Optional[str] = Field(None, description="Supabase database name")
    supabase_db_host: Optional[str] = Field(None, description="Supabase database host")
    supabase_db_port: int = Field(5432, description="Supabase database port")
    
    # Redis Configuration
    redis_url: str = Field("redis://localhost:6379", description="Redis connection URL")
    redis_max_connections: int = Field(20, description="Redis max connections")
    
    # Twilio Configuration
    twilio_account_sid: Optional[str] = Field(None, description="Twilio account SID")
    twilio_auth_token: Optional[str] = Field(None, description="Twilio auth token")
    twilio_phone_number: Optional[str] = Field(None, description="Twilio phone number")
    
    # VAPI Configuration
    vapi_api_key: Optional[str] = Field(None, description="VAPI API key")
    vapi_webhook_secret: Optional[str] = Field(None, description="VAPI webhook secret")
    vapi_base_url: str = Field("https://api.vapi.ai", description="VAPI base URL")
    
    # GoHighLevel Configuration
    ghl_api_key: Optional[str] = Field(None, alias="GHL_PIT_TOKEN", description="GoHighLevel API key")
    ghl_location_id: Optional[str] = Field(None, alias="GHL_LOCATION_ID", description="GoHighLevel location ID")
    ghl_calendar_id: Optional[str] = Field(None, alias="GHL_CALENDAR_ID", description="GoHighLevel calendar ID")
    ghl_webhook_secret: Optional[str] = Field(None, description="GoHighLevel webhook secret")
    ghl_base_url: str = Field("https://services.leadconnectorhq.com", description="GHL base URL")
    ghl_environment: Optional[str] = Field(None, description="GHL environment label")
    ghl_account_name: Optional[str] = Field(None, description="GHL account name")
    
    # JWT Configuration
    jwt_secret: Optional[str] = Field(None, description="JWT secret key")
    jwt_expires_in: str = Field("24h", description="JWT expiration time")
    
    # Rate Limiting
    rate_limit_window_ms: int = Field(900000, description="Rate limit window in milliseconds")
    rate_limit_max_requests: int = Field(100, description="Max requests per window")
    
    # LangGraph Configuration
    langgraph_memory_store: str = Field("redis", description="Memory store for LangGraph")
    langgraph_checkpoint_namespace: str = Field("voice_agent", description="Checkpoint namespace")
    
    # LangSmith Configuration
    langsmith_api_key: Optional[str] = Field(None, description="LangSmith API key for tracing")
    langsmith_project: str = Field("voice-agent-poc", description="LangSmith project name")
    langsmith_endpoint: str = Field("https://api.smith.langchain.com", description="LangSmith API endpoint")
    langsmith_tracing_enabled: bool = Field(True, description="Enable LangSmith tracing")
    
    # Agent Configuration
    agent_timeout_seconds: int = Field(30, description="Agent processing timeout")
    max_agent_retries: int = Field(3, description="Maximum agent retry attempts")
    
    # Voice Processing
    voice_transcription_language: str = Field("en", description="Default transcription language")
    voice_confidence_threshold: float = Field(0.7, description="Minimum confidence for transcription")
    
    # Monitoring
    enable_metrics: bool = Field(True, description="Enable metrics collection")
    metrics_port: int = Field(9090, description="Metrics endpoint port")
    
    class Config:
        # In production, Railway env vars will be available automatically
        # The .env file is only used for local development
        env_file = ".env" if os.path.exists(".env") else None
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields in .env for MVP
        
    @property
    def is_development(self) -> bool:
        return self.environment.lower() == "development"
    
    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings"""
    settings = Settings()
    
    # Debug: Log what we actually loaded
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"🔍 Settings loaded - OpenRouter key present: {'YES' if settings.openrouter_api_key else 'NO'}")
    logger.info(f"🔍 Settings loaded - OpenAI key present: {'YES' if settings.openai_api_key else 'NO'}")
    logger.info(f"🔍 Settings loaded - LLM provider: {settings.llm_provider}")
    
    return settings

def clear_settings_cache():
    """Clear the settings cache - useful for testing or when env vars change"""
    get_settings.cache_clear()
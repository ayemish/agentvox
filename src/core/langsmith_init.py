"""
LangSmith initialization module.
Call setup_langsmith() at application startup to configure tracing.
"""
import logging
from .langsmith_config import setup_langsmith_tracing

logger = logging.getLogger(__name__)


def initialize_langsmith():
    """
    Initialize LangSmith tracing for the application.
    Should be called once at application startup.
    """
    try:
        success = setup_langsmith_tracing()
        if success:
            logger.info("LangSmith tracing initialized successfully")
        else:
            logger.info("LangSmith tracing not enabled or configured")
        return success
    except Exception as e:
        logger.error(f"Failed to initialize LangSmith: {e}")
        return False


def get_langsmith_status():
    """Get the current status of LangSmith configuration"""
    from .langsmith_config import get_langsmith_config
    import os
    
    config = get_langsmith_config()
    
    status = {
        "enabled": config["tracing_enabled"],
        "configured": bool(config["api_key"]),
        "project": config["project"],
        "endpoint": config["endpoint"],
        "env_vars_set": {
            "LANGCHAIN_TRACING_V2": os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true",
            "LANGCHAIN_API_KEY": bool(os.getenv("LANGCHAIN_API_KEY")),
            "LANGCHAIN_PROJECT": bool(os.getenv("LANGCHAIN_PROJECT")),
            "LANGCHAIN_ENDPOINT": bool(os.getenv("LANGCHAIN_ENDPOINT"))
        }
    }
    
    return status

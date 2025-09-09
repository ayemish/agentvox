"""
LangSmith configuration and initialization for agent tracing and monitoring.
Provides centralized setup for LangSmith tracing across all agents.
"""
import os
import logging
from typing import Optional
from functools import lru_cache

from .config import get_settings

logger = logging.getLogger(__name__)


@lru_cache()
def get_langsmith_config():
    """Get LangSmith configuration from settings"""
    settings = get_settings()
    return {
        "api_key": settings.langsmith_api_key,
        "project": settings.langsmith_project,
        "endpoint": settings.langsmith_endpoint,
        "tracing_enabled": settings.langsmith_tracing_enabled
    }


def setup_langsmith_tracing() -> bool:
    """
    Initialize LangSmith tracing for the application.
    Returns True if successfully configured, False otherwise.
    """
    try:
        config = get_langsmith_config()
        
        if not config["tracing_enabled"]:
            logger.info("LangSmith tracing is disabled")
            return False
            
        if not config["api_key"]:
            logger.warning("LangSmith API key not provided, tracing disabled")
            return False
        
        # Set environment variables for LangSmith
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_ENDPOINT"] = config["endpoint"]
        os.environ["LANGCHAIN_API_KEY"] = config["api_key"]
        os.environ["LANGCHAIN_PROJECT"] = config["project"]
        
        # Test the connection
        from langsmith import Client
        client = Client(
            api_url=config["endpoint"],
            api_key=config["api_key"]
        )
        
        # Try to get project info to verify connection
        try:
            projects = list(client.list_projects(limit=1))
            logger.info(f"LangSmith tracing initialized successfully for project: {config['project']}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to LangSmith: {e}")
            return False
            
    except ImportError:
        logger.error("LangSmith package not installed. Install with: pip install langsmith")
        return False
    except Exception as e:
        logger.error(f"Error setting up LangSmith tracing: {e}")
        return False


def create_langsmith_tracer(run_name: str, tags: Optional[list] = None, metadata: Optional[dict] = None):
    """
    Create a LangSmith tracer for manual tracing of specific operations.
    
    Args:
        run_name: Name for the trace run
        tags: Optional list of tags for the trace
        metadata: Optional metadata dictionary
        
    Returns:
        LangSmith tracer context manager or None if tracing disabled
    """
    try:
        config = get_langsmith_config()
        
        if not config["tracing_enabled"] or not config["api_key"]:
            return None
            
        from langsmith import traceable
        
        @traceable(
            run_type="chain",
            name=run_name,
            tags=tags or [],
            metadata=metadata or {}
        )
        def trace_context():
            return None
            
        return trace_context
        
    except ImportError:
        logger.warning("LangSmith not available for manual tracing")
        return None
    except Exception as e:
        logger.error(f"Error creating LangSmith tracer: {e}")
        return None


def log_agent_interaction(
    agent_name: str,
    input_data: dict,
    output_data: dict,
    processing_time_ms: int,
    success: bool = True,
    error_message: Optional[str] = None,
    metadata: Optional[dict] = None
):
    """
    Log agent interaction to LangSmith for monitoring and analysis.
    
    Args:
        agent_name: Name of the agent
        input_data: Input data for the agent
        output_data: Output data from the agent
        processing_time_ms: Processing time in milliseconds
        success: Whether the operation was successful
        error_message: Error message if operation failed
        metadata: Additional metadata
    """
    try:
        config = get_langsmith_config()
        
        if not config["tracing_enabled"] or not config["api_key"]:
            return
            
        from langsmith import Client
        
        client = Client(
            api_url=config["endpoint"],
            api_key=config["api_key"]
        )
        
        # Prepare run data
        run_data = {
            "name": f"{agent_name}_interaction",
            "run_type": "chain",
            "inputs": input_data,
            "outputs": output_data if success else {"error": error_message},
            "tags": [
                agent_name,
                "voice-agent",
                "success" if success else "error"
            ],
            "extra": {
                "processing_time_ms": processing_time_ms,
                "agent_name": agent_name,
                "success": success,
                **(metadata or {})
            }
        }
        
        # Log to LangSmith
        client.create_run(**run_data)
        
    except Exception as e:
        logger.error(f"Error logging to LangSmith: {e}")


class LangSmithTracer:
    """Context manager for tracing agent operations with LangSmith"""
    
    def __init__(
        self, 
        operation_name: str, 
        agent_name: str = "unknown",
        tags: Optional[list] = None,
        metadata: Optional[dict] = None
    ):
        self.operation_name = operation_name
        self.agent_name = agent_name
        self.tags = tags or []
        self.metadata = metadata or {}
        self.start_time = None
        self.tracer = None
        
    def __enter__(self):
        import time
        self.start_time = time.time()
        
        try:
            config = get_langsmith_config()
            
            if config["tracing_enabled"] and config["api_key"]:
                from langsmith import traceable
                
                self.tracer = traceable(
                    run_type="chain",
                    name=f"{self.agent_name}:{self.operation_name}",
                    tags=self.tags + [self.agent_name, "voice-agent"],
                    metadata=self.metadata
                )
                
        except Exception as e:
            logger.debug(f"Could not initialize LangSmith tracer: {e}")
            
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        processing_time = int((time.time() - self.start_time) * 1000)
        
        # Log the operation result
        success = exc_type is None
        error_message = str(exc_val) if exc_val else None
        
        log_agent_interaction(
            agent_name=self.agent_name,
            input_data={"operation": self.operation_name},
            output_data={"success": success, "processing_time_ms": processing_time},
            processing_time_ms=processing_time,
            success=success,
            error_message=error_message,
            metadata=self.metadata
        )
        
    def add_metadata(self, key: str, value: any):
        """Add metadata to the current trace"""
        self.metadata[key] = value
        
    def add_tag(self, tag: str):
        """Add tag to the current trace"""
        if tag not in self.tags:
            self.tags.append(tag)


# Decorator for automatic agent method tracing
def trace_agent_method(operation_name: str = None, tags: list = None):
    """
    Decorator to automatically trace agent methods with LangSmith.
    
    Args:
        operation_name: Custom operation name (defaults to method name)
        tags: Additional tags for the trace
    """
    def decorator(func):
        def wrapper(self, *args, **kwargs):
            method_name = operation_name or func.__name__
            agent_name = getattr(self, 'agent_name', self.__class__.__name__)
            
            with LangSmithTracer(
                operation_name=method_name,
                agent_name=agent_name,
                tags=tags or [],
                metadata={
                    "method": func.__name__,
                    "class": self.__class__.__name__
                }
            ):
                return func(self, *args, **kwargs)
                
        return wrapper
    return decorator

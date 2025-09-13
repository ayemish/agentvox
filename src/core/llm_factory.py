"""
LLM Factory for flexible model selection across agents.

Supports both OpenAI direct and OpenRouter for accessing multiple LLM providers.
Allows different models per agent for optimal performance/cost balance.
"""
import logging
from typing import Optional, Dict, Any
from functools import lru_cache

from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseChatModel

from .config import get_settings

logger = logging.getLogger(__name__)


class LLMFactory:
    """Factory for creating LLM instances with flexible provider/model selection"""
    
    def __init__(self):
        self.settings = get_settings()
        self._model_cache: Dict[str, BaseChatModel] = {}
        
    def get_llm_for_agent(
        self,
        agent_name: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        client_id: Optional[str] = None,
        **kwargs
    ) -> BaseChatModel:
        """
        Get the appropriate LLM for a specific agent.
        
        Args:
            agent_name: Name of the agent (master_orchestrator, communication_agent, etc.)
            temperature: Override default temperature
            max_tokens: Override default max tokens
            client_id: Client ID for client-specific AI configuration
            **kwargs: Additional model parameters
        """
        # Get client-specific configuration if available
        client_config = None
        if client_id:
            try:
                from .client_config import get_client_config
                client_config = get_client_config(client_id)
            except Exception as e:
                logger.warning(f"Failed to load client config for {client_id}: {e}")
        
        # Get model for this agent (client-specific or global)
        model_name = self._get_model_for_agent(agent_name, client_config)
        
        # Apply client-specific overrides if available
        if client_config:
            if temperature is None:
                temperature = client_config.get_ai_temperature_for_agent(agent_name)
            if max_tokens is None:
                max_tokens = client_config.get_ai_max_tokens_for_agent(agent_name)
        
        # Create cache key
        cache_key = f"{client_id or 'default'}_{agent_name}_{model_name}_{temperature}_{max_tokens}"
        
        # Return cached instance if available
        if cache_key in self._model_cache:
            return self._model_cache[cache_key]
        
        # Create new LLM instance
        llm = self._create_llm(model_name, temperature, max_tokens, client_config, **kwargs)
        
        # Cache the instance
        self._model_cache[cache_key] = llm
        
        logger.info(f"Created LLM for {agent_name} (client: {client_id or 'default'}): {model_name}")
        return llm
    
    def _get_model_for_agent(self, agent_name: str, client_config=None) -> str:
        """Get the configured model for a specific agent"""
        # First check client-specific configuration
        if client_config:
            client_model = client_config.get_ai_model_for_agent(agent_name)
            if client_model:
                logger.info(f"Using client-specific model for {agent_name}: {client_model}")
                return client_model
        
        if not self.settings.use_different_models_per_agent:
            # Use single default model
            return self._get_default_model(client_config)
        
        # Map agent names to model config fields
        model_map = {
            # Legacy agents
            "master_orchestrator": self.settings.master_orchestrator_model,
            "communication_agent": self.settings.communication_agent_model, 
            "appointment_agent": self.settings.appointment_agent_model,
            "crm_integration_agent": self.settings.crm_integration_agent_model,
            "ai_reasoning": self.settings.ai_reasoning_model,
            "emergency_agent": self.settings.emergency_agent_model,
            
            # Optimal agents
            "language_intelligence": self.settings.ai_reasoning_model,  # Use best model for language detection
            "customer_intelligence": self.settings.communication_agent_model,
            "appointment_intelligence": self.settings.appointment_agent_model,
            "data_operations": self.settings.crm_integration_agent_model,
            "response_generation": self.settings.communication_agent_model,
            "integration_orchestrator": self.settings.crm_integration_agent_model,
        }
        
        # Get model for this agent, fallback to default
        return model_map.get(agent_name, self._get_default_model(client_config))
    
    def _get_default_model(self, client_config=None) -> str:
        """Get the default model to use"""
        # Check if client specifies a provider preference
        provider = self.settings.llm_provider
        if client_config:
            client_provider = client_config.get_ai_provider()
            if client_provider:
                provider = client_provider
        
        if provider == "openrouter":
            return "openai/gpt-4o-mini"  # Good default for OpenRouter
        else:
            return self.settings.openai_model
    
    def _create_llm(
        self,
        model_name: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        client_config=None,
        **kwargs
    ) -> BaseChatModel:
        """Create LLM instance based on provider and model"""
        
        # Default parameters
        params = {
            "temperature": temperature or 0.1,
            "model": model_name,
            **kwargs
        }
        
        if max_tokens:
            params["max_tokens"] = max_tokens
        
        # Determine provider from client config or settings
        provider = self.settings.llm_provider
        if client_config:
            client_provider = client_config.get_ai_provider()
            if client_provider:
                provider = client_provider
        
        if provider == "openrouter":
            return self._create_openrouter_llm(params)
        else:
            return self._create_openai_llm(params)
    
    def _create_openrouter_llm(self, params: Dict[str, Any]) -> BaseChatModel:
        """Create OpenRouter-based LLM"""
        # Debug logging
        logger.info(f"🔍 OpenRouter API key present: {'YES' if self.settings.openrouter_api_key else 'NO'}")
        logger.info(f"🔍 OpenAI API key present: {'YES' if self.settings.openai_api_key else 'NO'}")
        logger.info(f"🔍 LLM Provider setting: {self.settings.llm_provider}")
        
        if not self.settings.openrouter_api_key:
            logger.error("OPENROUTER_API_KEY not configured - check Railway environment variables")
            # Fallback to OpenAI if available
            if self.settings.openai_api_key:
                logger.warning("Falling back to direct OpenAI")
                return self._create_openai_llm(params)
            else:
                raise ValueError("Neither OPENROUTER_API_KEY nor OPENAI_API_KEY configured. Please set environment variables in Railway dashboard.")
        
        logger.info("✅ Creating OpenRouter LLM client")
        # Use ChatOpenAI with OpenRouter base URL
        return ChatOpenAI(
            api_key=self.settings.openrouter_api_key,
            base_url=self.settings.openrouter_base_url,
            **params
        )
    
    def _create_openai_llm(self, params: Dict[str, Any]) -> BaseChatModel:
        """Create direct OpenAI LLM"""
        if not self.settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY not configured")
        
        return ChatOpenAI(
            api_key=self.settings.openai_api_key,
            **params
        )
    
    def get_available_models(self) -> Dict[str, list]:
        """Get available models for each provider"""
        models = {}
        
        if self.settings.llm_provider == "openrouter":
            # Popular models available through OpenRouter
            models["openrouter"] = [
                # OpenAI Models
                "openai/gpt-4o",
                "openai/gpt-4o-mini", 
                "openai/gpt-4-turbo",
                "openai/gpt-3.5-turbo",
                
                # Anthropic Models
                "anthropic/claude-3.5-sonnet",
                "anthropic/claude-3-haiku",
                "anthropic/claude-3-opus",
                
                # Google Models
                "google/gemini-pro-1.5",
                "google/gemini-flash-1.5",
                
                # Meta Models
                "meta-llama/llama-3.1-405b-instruct",
                "meta-llama/llama-3.1-70b-instruct",
                "meta-llama/llama-3.1-8b-instruct",
                
                # Other Popular Models
                "mistralai/mixtral-8x7b-instruct",
                "cohere/command-r-plus",
                "perplexity/llama-3.1-sonar-large-128k-online"
            ]
        else:
            models["openai"] = [
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo", 
                "gpt-4",
                "gpt-3.5-turbo"
            ]
        
        return models
    
    def clear_cache(self):
        """Clear the model cache"""
        self._model_cache.clear()
        logger.info("LLM cache cleared")


# Global factory instance
_llm_factory = None

@lru_cache()
def get_llm_factory() -> LLMFactory:
    """Get cached LLM factory instance"""
    global _llm_factory
    if _llm_factory is None:
        _llm_factory = LLMFactory()
    return _llm_factory


def get_llm_for_agent(
    agent_name: str,
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
    client_id: Optional[str] = None,
    **kwargs
) -> BaseChatModel:
    """Convenience function to get LLM for specific agent"""
    factory = get_llm_factory()
    return factory.get_llm_for_agent(agent_name, temperature, max_tokens, client_id, **kwargs)
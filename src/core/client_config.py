"""
Client Configuration Management
Loads comprehensive client configurations for AI agents to access business knowledge,
API credentials, CRM settings, and conversation scripts.
"""

import logging
from pathlib import Path
from typing import Dict, Any, Optional
import yaml
from functools import lru_cache

logger = logging.getLogger(__name__)


class ClientConfig:
    """
    Manages loading and accessing comprehensive client configurations.
    This includes business info, API credentials, knowledge base, etc.
    """
    
    def __init__(self, client_id: str):
        self.client_id = client_id
        self.config_path = Path(__file__).parent.parent.parent / "config" / "clients" / client_id / "client_config.yaml"
        self._config: Optional[Dict[str, Any]] = None
    
    @property
    def config(self) -> Dict[str, Any]:
        """Lazy load configuration"""
        if self._config is None:
            self._config = self._load_config()
        return self._config
    
    def _load_config(self) -> Dict[str, Any]:
        """Load client configuration from YAML file"""
        if not self.config_path.exists():
            logger.warning(f"Client config not found at {self.config_path}, using defaults")
            return self._get_default_config()
        
        try:
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
                logger.info(f"✅ Loaded client config for {self.client_id}")
                return config
        except Exception as e:
            logger.error(f"❌ Failed to load client config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return minimal default configuration"""
        return {
            "client_info": {
                "client_id": self.client_id,
                "name": f"Default Client {self.client_id}",
                "industry": "plumbing"
            },
            "api_credentials": {
                "ghl": {
                    "location_id": None,
                    "calendar_id": None
                }
            }
        }
    
    # ===== BUSINESS INFO ACCESSORS =====
    
    @property
    def client_info(self) -> Dict[str, Any]:
        """Get basic client information"""
        return self.config.get("client_info", {})
    
    @property
    def business_name(self) -> str:
        """Get business name"""
        return self.client_info.get("name", "Unknown Business")
    
    @property
    def industry(self) -> str:
        """Get client industry"""
        return self.client_info.get("industry", "plumbing")
    
    @property
    def phone(self) -> str:
        """Get business phone number"""
        return self.client_info.get("phone", "")
    
    # ===== API CREDENTIALS ACCESSORS =====
    
    @property
    def ghl_location_id(self) -> Optional[str]:
        """Get GoHighLevel location ID"""
        return self.config.get("api_credentials", {}).get("ghl", {}).get("location_id")
    
    @property
    def ghl_calendar_id(self) -> Optional[str]:
        """Get GoHighLevel calendar ID"""
        return self.config.get("api_credentials", {}).get("ghl", {}).get("calendar_id")
    
    @property
    def vapi_assistant_id(self) -> Optional[str]:
        """Get VAPI assistant ID"""
        return self.config.get("vapi_integration", {}).get("assistant_id")
    
    # ===== KNOWLEDGE BASE ACCESSORS =====
    
    @property
    def knowledge_base(self) -> Dict[str, Any]:
        """Get complete knowledge base for AI agents"""
        return self.config.get("knowledge_base", {})
    
    def get_faq_response(self, topic: str) -> Optional[str]:
        """Get FAQ response for a specific topic"""
        faq_responses = self.knowledge_base.get("faq_responses", {})
        if topic in faq_responses:
            return faq_responses[topic].get("response")
        return None
    
    def get_service_info(self, service: str) -> Dict[str, Any]:
        """Get detailed service information"""
        services = self.knowledge_base.get("services_expertise", {})
        return services.get(service, {})
    
    def get_conversation_script(self, script_type: str) -> Optional[str]:
        """Get conversation script template"""
        templates = self.knowledge_base.get("conversation_templates", {})
        return templates.get(script_type, {}).get("script") or templates.get(script_type, {}).get("standard")
    
    # ===== BUSINESS OPERATIONS =====
    
    @property
    def business_hours(self) -> Dict[str, Any]:
        """Get business hours configuration"""
        return self.config.get("business_operations", {}).get("business_hours", {})
    
    @property
    def service_areas(self) -> Dict[str, Any]:
        """Get service area configuration"""
        return self.config.get("business_operations", {}).get("service_areas", {})
    
    @property
    def pricing(self) -> Dict[str, Any]:
        """Get pricing configuration"""
        return self.config.get("business_operations", {}).get("pricing", {})
    
    # ===== SMS & COMMUNICATION =====
    
    def get_sms_template(self, template_name: str) -> Optional[str]:
        """Get SMS template"""
        templates = self.config.get("communication_templates", {}).get("sms_templates", {})
        template_data = templates.get(template_name, {})
        return template_data.get("template")
    
    # ===== AI CONFIGURATION =====
    
    def get_ai_model_for_agent(self, agent_name: str) -> Optional[str]:
        """Get AI model configuration for specific agent"""
        return self.config.get("ai_configuration", {}).get("models", {}).get(agent_name)
    
    def get_ai_temperature_for_agent(self, agent_name: str) -> Optional[float]:
        """Get temperature override for specific agent"""
        return self.config.get("ai_configuration", {}).get("temperature_overrides", {}).get(agent_name)
    
    def get_ai_max_tokens_for_agent(self, agent_name: str) -> Optional[int]:
        """Get max tokens override for specific agent"""
        return self.config.get("ai_configuration", {}).get("max_tokens_overrides", {}).get(agent_name)
    
    def get_ai_provider(self) -> str:
        """Get LLM provider preference (openai, openrouter)"""
        return self.config.get("ai_configuration", {}).get("llm_provider", "openrouter")
    
    # ===== API CREDENTIALS MANAGEMENT =====
    
    def get_ghl_pit_token(self) -> Optional[str]:
        """Get GoHighLevel PIT token for this client"""
        import os
        
        ghl_creds = self.config.get("api_credentials", {}).get("ghl", {})
        
        # Method 1: Environment variable reference
        env_var_name = ghl_creds.get("pit_token_env_var")
        if env_var_name:
            token = os.getenv(env_var_name)
            if token:
                return token
            else:
                logger.warning(f"Environment variable {env_var_name} not found for client {self.client_id}")
        
        # Method 2: Direct token (fallback to global)
        token = ghl_creds.get("pit_token") or os.getenv("GHL_PIT_TOKEN")
        if token:
            return token
            
        # Method 3: Fallback to global environment variable
        return os.getenv("GHL_API_KEY") or os.getenv("GHL_PIT_TOKEN")
    
    def get_api_credentials(self, service: str) -> Dict[str, Any]:
        """Get API credentials for a specific service"""
        creds = self.config.get("api_credentials", {}).get(service, {})
        
        # For GHL, inject the actual PIT token
        if service == "ghl":
            creds = creds.copy()  # Don't modify original
            creds["pit_token"] = self.get_ghl_pit_token()
            
        return creds
    
    # ===== VOICE AGENT BEHAVIOR =====
    
    @property
    def voice_agent_config(self) -> Dict[str, Any]:
        """Get voice agent behavior configuration"""
        return self.config.get("voice_agent_behavior", {})
    
    def get_emergency_keywords(self) -> list:
        """Get emergency detection keywords"""
        return self.config.get("emergency_protocols", {}).get("detection_keywords", [])


# ===== CONVENIENCE FUNCTIONS =====

@lru_cache(maxsize=10)
def get_client_config(client_id: str) -> ClientConfig:
    """
    Get client configuration instance (cached).
    
    Args:
        client_id: Client identifier (e.g., "tennessee_standard")
    
    Returns:
        ClientConfig instance
    """
    return ClientConfig(client_id)


def get_client_knowledge_base(client_id: str) -> Dict[str, Any]:
    """
    Quick access to client's knowledge base for AI agents.
    
    Args:
        client_id: Client identifier
        
    Returns:
        Complete knowledge base dictionary
    """
    config = get_client_config(client_id)
    return config.knowledge_base


def get_client_ghl_settings(client_id: str) -> Dict[str, Any]:
    """
    Get GoHighLevel settings for a client.
    
    Args:
        client_id: Client identifier
        
    Returns:
        Dictionary with location_id, calendar_id, etc.
    """
    config = get_client_config(client_id)
    return {
        "location_id": config.ghl_location_id,
        "calendar_id": config.ghl_calendar_id,
        "business_name": config.business_name,
        "phone": config.phone
    }


def resolve_client_from_assistant_id(assistant_id: str) -> Optional[str]:
    """
    Resolve client_id from VAPI assistant ID.
    This would check all client configs to find matching assistant_id.
    
    Args:
        assistant_id: VAPI assistant ID
        
    Returns:
        client_id if found, None otherwise
    """
    # For MVP, we can hardcode the mapping
    assistant_client_map = {
        "2e284d87-0f96-48a2-ba5e-c09a13ab9354": "tennessee_standard"
    }
    
    return assistant_client_map.get(assistant_id)


# ===== USAGE EXAMPLES =====
"""
# Load client config
config = get_client_config("tennessee_standard")

# Access business info
business_name = config.business_name
phone = config.phone

# Get GHL settings
ghl_location = config.ghl_location_id
ghl_calendar = config.ghl_calendar_id

# Access knowledge base
faq_response = config.get_faq_response("pricing")
service_info = config.get_service_info("drain_cleaning")

# Get conversation scripts
greeting = config.get_conversation_script("opening_greeting")

# Get SMS templates
sms_template = config.get_sms_template("appointment_confirmation")

# Quick functions
knowledge_base = get_client_knowledge_base("tennessee_standard")
ghl_settings = get_client_ghl_settings("tennessee_standard")
"""
"""
CRM Configuration System for SaaS Voice Call Center.
Supports multiple CRMs with specialized integrations and behaviors.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Union
from abc import ABC, abstractmethod
from enum import Enum
import json
import yaml
from pathlib import Path

from ..core.config import get_settings


class CRMType(Enum):
    """Supported CRM types"""
    GHL = "ghl"  # GoHighLevel
    SERVICETITAN = "servicetitan"
    BOULEVARD = "boulevard"
    SALESFORCE = "salesforce"
    HUBSPOT = "hubspot"


@dataclass
class CRMEndpoints:
    """CRM API endpoint configurations"""
    base_url: str
    auth_endpoint: Optional[str] = None
    contacts_endpoint: str = ""
    appointments_endpoint: str = ""
    leads_endpoint: str = ""
    campaigns_endpoint: Optional[str] = None
    webhooks_endpoint: Optional[str] = None
    custom_endpoints: Dict[str, str] = field(default_factory=dict)


@dataclass
class CRMAuth:
    """CRM authentication configuration"""
    auth_type: str  # oauth2, api_key, bearer_token, basic
    api_key_header: Optional[str] = None
    oauth_scopes: List[str] = field(default_factory=list)
    token_refresh_endpoint: Optional[str] = None
    auth_params: Dict[str, str] = field(default_factory=dict)
    
    # For different auth types
    client_id_key: Optional[str] = None
    client_secret_key: Optional[str] = None
    api_key_name: Optional[str] = None


@dataclass
class CRMFieldMapping:
    """Field mappings between our system and CRM"""
    # Contact/Lead fields
    customer_id: str = "id"
    phone_number: str = "phone"
    email: str = "email"
    first_name: str = "first_name"
    last_name: str = "last_name"
    
    # Appointment fields
    appointment_id: str = "id"
    scheduled_time: str = "scheduled_time"
    service_type: str = "service_type"
    notes: str = "notes"
    
    # Custom fields
    custom_fields: Dict[str, str] = field(default_factory=dict)
    
    # Reverse mappings for data coming from CRM
    incoming_mappings: Dict[str, str] = field(default_factory=dict)


@dataclass
class CRMCapabilities:
    """What capabilities this CRM supports"""
    supports_contacts: bool = True
    supports_appointments: bool = True
    supports_leads: bool = True
    supports_campaigns: bool = False
    supports_webhooks: bool = True
    supports_custom_fields: bool = True
    supports_bulk_operations: bool = False
    supports_real_time_sync: bool = False
    
    # Industry-specific capabilities
    supports_service_tickets: bool = False  # ServiceTitan
    supports_inventory: bool = False  # ServiceTitan
    supports_pos_integration: bool = False  # Boulevard


class CRMIntegration(ABC):
    """Abstract base class for CRM integrations"""
    
    @abstractmethod
    async def authenticate(self) -> bool:
        """Authenticate with CRM"""
        pass
    
    @abstractmethod
    async def create_contact(self, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new contact/lead"""
        pass
    
    @abstractmethod
    async def update_contact(self, contact_id: str, contact_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing contact"""
        pass
    
    @abstractmethod
    async def get_contact(self, contact_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve contact by ID"""
        pass
    
    @abstractmethod
    async def search_contacts(self, search_criteria: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search contacts by criteria"""
        pass
    
    @abstractmethod
    async def create_appointment(self, appointment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new appointment"""
        pass
    
    @abstractmethod
    async def update_appointment(self, appointment_id: str, appointment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Update existing appointment"""
        pass
    
    @abstractmethod
    async def get_available_slots(self, date_range: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Get available appointment slots"""
        pass


@dataclass
class CRMConfig:
    """Complete CRM configuration"""
    name: str  # ghl, servicetitan, boulevard
    display_name: str
    crm_type: CRMType
    endpoints: CRMEndpoints
    auth: CRMAuth
    field_mapping: CRMFieldMapping
    capabilities: CRMCapabilities
    
    # Industry-specific configurations
    industry_configs: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Rate limiting and performance
    rate_limit_per_minute: int = 60
    timeout_seconds: int = 30
    retry_attempts: int = 3
    
    # Webhook configuration
    webhook_secret_key: Optional[str] = None
    webhook_events: List[str] = field(default_factory=list)
    
    # Custom configuration per CRM
    custom_config: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def load(cls, crm_name: str, client_id: Optional[str] = None) -> 'CRMConfig':
        """Load CRM configuration from YAML file"""
        config_path = Path(__file__).parent.parent.parent / "config" / "crms" / f"{crm_name}.yaml"
        
        if not config_path.exists():
            raise FileNotFoundError(f"CRM config file not found: {config_path}")
        
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        # Convert nested dicts to dataclass objects
        endpoints_data = config_data.get('endpoints', {})
        endpoints = CRMEndpoints(**endpoints_data)
        
        auth_data = config_data.get('auth', {})
        auth = CRMAuth(**auth_data)
        
        field_mapping_data = config_data.get('field_mapping', {})
        field_mapping = CRMFieldMapping(**field_mapping_data)
        
        capabilities_data = config_data.get('capabilities', {})
        capabilities = CRMCapabilities(**capabilities_data)
        
        # Create main config
        crm_config = cls(
            name=config_data['name'],
            display_name=config_data['display_name'],
            crm_type=CRMType(config_data['crm_type']),
            endpoints=endpoints,
            auth=auth,
            field_mapping=field_mapping,
            capabilities=capabilities,
            industry_configs=config_data.get('industry_configs', {}),
            rate_limit_per_minute=config_data.get('rate_limit_per_minute', 60),
            timeout_seconds=config_data.get('timeout_seconds', 30),
            retry_attempts=config_data.get('retry_attempts', 3),
            webhook_secret_key=config_data.get('webhook_secret_key'),
            webhook_events=config_data.get('webhook_events', []),
            custom_config=config_data.get('custom_config', {})
        )
        
        # Apply client-specific overrides if provided
        if client_id:
            client_overrides_path = Path(__file__).parent.parent.parent / "config" / "clients" / client_id / "crms" / f"{crm_name}.yaml"
            if client_overrides_path.exists():
                with open(client_overrides_path, 'r') as f:
                    client_overrides = yaml.safe_load(f)
                
                # Apply overrides (simple merge for now)
                for key, value in client_overrides.items():
                    if hasattr(crm_config, key):
                        setattr(crm_config, key, value)
        
        return crm_config
    
    def get_industry_config(self, industry: str) -> Dict[str, Any]:
        """Get industry-specific configuration for this CRM"""
        return self.industry_configs.get(industry, {})
    
    def supports_feature(self, feature: str) -> bool:
        """Check if CRM supports a specific feature"""
        return getattr(self.capabilities, f"supports_{feature}", False)


def get_crm_config(crm_name: str, client_id: Optional[str] = None) -> CRMConfig:
    """Get CRM configuration for a client"""
    return CRMConfig.load(crm_name, client_id)


def list_available_crms() -> List[Dict[str, str]]:
    """List all available CRM configurations by scanning YAML files"""
    crms = []
    
    # Check for YAML files in config/crms directory
    config_dir = Path(__file__).parent.parent.parent / "config" / "crms"
    
    if config_dir.exists():
        for yaml_file in config_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r') as f:
                    config = yaml.safe_load(f)
                    crms.append({
                        "id": config.get("name", yaml_file.stem),
                        "name": config.get("display_name", yaml_file.stem.replace("_", " ").title()),
                        "type": config.get("crm_type", "unknown"),
                        "capabilities": list(config.get("capabilities", {}).keys())
                    })
            except Exception as e:
                # Skip invalid files, continue with others
                continue
    
    # Fallback list if no YAML files found
    if not crms:
        crms = [
            {"id": "ghl", "name": "GoHighLevel", "type": "ghl", "capabilities": ["contacts", "appointments", "campaigns"]},
            {"id": "servicetitan", "name": "ServiceTitan", "type": "servicetitan", "capabilities": ["contacts", "appointments", "service_tickets"]},
            {"id": "boulevard", "name": "Boulevard", "type": "boulevard", "capabilities": ["contacts", "appointments", "pos_integration"]}
        ]
    
    return crms


def get_crm_for_industry_client(industry: str, client_id: str) -> Optional[CRMConfig]:
    """Get the configured CRM for a specific industry and client combination"""
    # This would check client configuration to see which CRM they use for which industry
    # For MVP, we can default to a primary CRM per client
    
    # Try to load client's CRM preference
    client_config_path = Path(__file__).parent.parent.parent / "config" / "clients" / client_id / "crm_mapping.yaml"
    
    if client_config_path.exists():
        with open(client_config_path, 'r') as f:
            crm_mapping = yaml.safe_load(f)
        
        # Check if there's an industry-specific CRM
        crm_name = crm_mapping.get("industries", {}).get(industry) or crm_mapping.get("default_crm")
        
        if crm_name:
            return get_crm_config(crm_name, client_id)
    
    return None


class CRMIntegrationFactory:
    """Factory for creating CRM integration instances"""
    
    @staticmethod
    def create_integration(crm_config: CRMConfig) -> CRMIntegration:
        """Create appropriate CRM integration instance"""
        crm_type = crm_config.crm_type
        
        if crm_type == CRMType.GHL:
            from ..integrations.ghl_integration import GHLIntegration
            return GHLIntegration(crm_config)
        elif crm_type == CRMType.SERVICETITAN:
            from ..integrations.servicetitan_integration import ServiceTitanIntegration
            return ServiceTitanIntegration(crm_config)
        elif crm_type == CRMType.BOULEVARD:
            from ..integrations.boulevard_integration import BoulevardIntegration
            return BoulevardIntegration(crm_config)
        else:
            raise ValueError(f"Unsupported CRM type: {crm_type}")
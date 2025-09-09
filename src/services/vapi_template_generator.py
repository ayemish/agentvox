"""
VAPI Template Generator Service
Generates custom VAPI agent configurations based on industry and client settings.
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..core.config import get_settings
from ..core.industry_config import get_industry_config

logger = logging.getLogger(__name__)


class VAPITemplateGenerator:
    """Generate VAPI agent configurations from templates and client data"""
    
    def __init__(self):
        self.settings = get_settings()
        self.templates_dir = Path("templates/vapi")
        self.client_configs_dir = Path("config/vapi_templates")
        
        # Set up Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=select_autoescape(['html', 'xml'])
        )
    
    async def generate_vapi_config(
        self, 
        industry: str, 
        client_id: str,
        client_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate complete VAPI agent configuration"""
        
        try:
            # Load industry configuration
            industry_config = get_industry_config(industry, client_id)
            
            # Load client-specific VAPI configuration
            if not client_config:
                client_config = await self._load_client_vapi_config(client_id, industry)
            
            # Load base template for industry
            template = self._load_industry_template(industry)
            
            # Merge configurations and generate VAPI config
            template_vars = await self._prepare_template_variables(
                industry_config, 
                client_config
            )
            
            # Render template
            rendered_config = template.render(**template_vars)
            
            # Parse as JSON and return
            vapi_config = json.loads(rendered_config)
            
            logger.info(f"Generated VAPI config for {client_id} in {industry} industry")
            return vapi_config
            
        except Exception as e:
            logger.error(f"Failed to generate VAPI config for {client_id}: {e}")
            return await self._get_fallback_config(industry, client_id)
    
    async def _load_client_vapi_config(self, client_id: str, industry: str) -> Dict[str, Any]:
        """Load client-specific VAPI configuration"""
        
        config_file = self.client_configs_dir / f"{client_id}.yaml"
        
        if not config_file.exists():
            logger.warning(f"No VAPI config found for client {client_id}, using defaults")
            return await self._get_default_client_config(industry)
        
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    def _load_industry_template(self, industry: str) -> Any:
        """Load Jinja2 template for industry"""
        
        template_file = f"{industry}_template.json"
        template_path = self.templates_dir / template_file
        
        if not template_path.exists():
            logger.warning(f"No template found for {industry}, using default")
            template_file = "default_template.json"
        
        return self.jinja_env.get_template(template_file)
    
    async def _prepare_template_variables(
        self, 
        industry_config: Any, 
        client_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare template variables from industry and client configs"""
        
        # Base template variables
        template_vars = {
            'timestamp': datetime.now().isoformat(),
            'industry': industry_config.name,
            'display_name': industry_config.display_name
        }
        
        # Add client information
        client_info = client_config.get('client_info', {})
        template_vars.update(client_info)
        
        # Add agent configuration
        agent_config = client_config.get('agent_config', {})
        template_vars.update({
            'agent_name': agent_config.get('agent_name', 'Assistant'),
            'voice_provider': agent_config.get('voice_provider', 'playht'),
            'voice_id': agent_config.get('voice_id', 'jennifer'),
            'silence_timeout': agent_config.get('silence_timeout', 45),
            'background_sound': agent_config.get('background_sound', 'office'),
            'response_delay': agent_config.get('response_delay', 0.8),
            'llm_request_delay': agent_config.get('llm_request_delay', 0.2)
        })
        
        # Add services from both industry and client config
        template_vars.update(await self._prepare_services_data(industry_config, client_config))
        
        # Add emergency configuration
        template_vars.update(await self._prepare_emergency_data(industry_config, client_config))
        
        # Add business data
        template_vars.update(await self._prepare_business_data(client_config))
        
        # Add quality commitments and value propositions
        template_vars.update(await self._prepare_quality_data(client_config))
        
        return template_vars
    
    async def _prepare_services_data(
        self, 
        industry_config: Any, 
        client_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare services data for template"""
        
        services_data = {}
        
        # Get services from client config or industry config
        services = client_config.get('services', {})
        
        if 'residential_services' in services:
            services_data['residential_services'] = [
                {'service': service} for service in services['residential_services']
            ]
        
        if 'commercial_services' in services:
            services_data['commercial_services'] = [
                {'service': service} for service in services['commercial_services']
            ]
        
        # Add service types from industry config
        if hasattr(industry_config, 'service_types'):
            if 'residential_services' not in services_data:
                services_data['residential_services'] = [
                    {'service': f"{st.name}: {st.description}"} 
                    for st in industry_config.service_types
                ]
        
        return services_data
    
    async def _prepare_emergency_data(
        self, 
        industry_config: Any, 
        client_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Prepare emergency handling data for template"""
        
        emergency_data = {}
        
        # Emergency keywords from industry config
        if hasattr(industry_config, 'urgency_keywords'):
            emergency_data['emergency_keywords'] = ', '.join(industry_config.urgency_keywords)
        
        # Client-specific emergency config
        emergency_config = client_config.get('emergency_config', {})
        
        if emergency_config.get('gas_safety_protocol', {}).get('enabled'):
            emergency_data['gas_safety_protocol'] = [{
                'gas_safety_instructions': emergency_config['gas_safety_protocol']['gas_safety_instructions']
            }]
        
        return emergency_data
    
    async def _prepare_business_data(self, client_config: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare business-specific data for template"""
        
        business_data = {}
        
        # Company details
        company_details = client_config.get('company_details', {})
        business_data.update(company_details)
        
        # License information
        license_info = company_details.get('license_info', {})
        if license_info.get('has_license'):
            business_data['license_info'] = [{
                'license_number': license_info.get('license_number')
            }]
        
        # Financing options
        financing = client_config.get('financing_options', [])
        if financing:
            business_data['financing_options'] = [{'option': option} for option in financing]
        
        return business_data
    
    async def _prepare_quality_data(self, client_config: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare quality commitments and value propositions"""
        
        quality_data = {}
        
        # Quality commitments
        commitments = client_config.get('quality_commitments', [])
        if commitments:
            quality_data['quality_commitments'] = [
                {'commitment': commitment} for commitment in commitments
            ]
        
        # Value propositions (for real estate and other industries)
        value_props = client_config.get('value_propositions', [])
        if value_props:
            quality_data['value_propositions'] = [
                {'proposition': prop} for prop in value_props
            ]
        
        return quality_data
    
    async def _get_default_client_config(self, industry: str) -> Dict[str, Any]:
        """Get default client configuration for industry"""
        
        defaults = {
            'plumbing': {
                'client_info': {
                    'company_name': 'Professional Plumbing',
                    'tagline': 'Your Trusted Plumbing Experts',
                    'city': 'Your City',
                    'state': 'ST',
                    'service_area': 'Your Service Area',
                    'phone_number': '(555) 123-4567',
                    'rating': '5-star'
                },
                'agent_config': {
                    'agent_name': 'Assistant',
                    'voice_provider': 'playht',
                    'voice_id': 'jennifer'
                }
            },
            'real_estate': {
                'client_info': {
                    'company_name': 'Professional Realty',
                    'tagline': 'Your Trusted Real Estate Team',
                    'city': 'Your City',
                    'state': 'ST',
                    'service_area': 'Your Service Area',
                    'phone_number': '(555) 123-4567',
                    'rating': '5-star'
                },
                'agent_config': {
                    'agent_name': 'Assistant',
                    'voice_provider': 'playht',
                    'voice_id': 'sarah'
                }
            }
        }
        
        return defaults.get(industry, defaults['plumbing'])
    
    async def _get_fallback_config(self, industry: str, client_id: str) -> Dict[str, Any]:
        """Get fallback VAPI configuration when generation fails"""
        
        return {
            "name": f"{client_id.title()} Assistant",
            "description": f"AI assistant for {client_id}",
            "config": {
                "name": f"Assistant - {client_id.title()}",
                "model": {
                    "provider": "openai",
                    "model": "gpt-4o",
                    "temperature": 0.3,
                    "maxTokens": 200,
                    "messages": [
                        {
                            "role": "system",
                            "content": f"You are an AI assistant for a {industry} business. Provide helpful customer service and assistance with scheduling appointments."
                        }
                    ]
                },
                "voice": {
                    "provider": "playht",
                    "voiceId": "jennifer"
                },
                "transcriber": {
                    "provider": "deepgram",
                    "model": "nova-2",
                    "language": "en"
                },
                "firstMessage": f"Hello! I'm an AI assistant here to help with your {industry} needs. How can I assist you today?",
                "endCallMessage": "Thank you for calling! Have a great day!",
                "silenceTimeoutSeconds": 45,
                "backgroundSound": "office",
                "responseDelaySeconds": 0.8,
                "llmRequestDelaySeconds": 0.2
            }
        }
    
    async def save_generated_config(
        self, 
        client_id: str, 
        industry: str, 
        config: Dict[str, Any]
    ) -> str:
        """Save generated VAPI config to file"""
        
        # Create output directory
        output_dir = Path(f"generated/vapi_configs/{industry}")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save configuration
        output_file = output_dir / f"{client_id}_vapi_config.json"
        
        with open(output_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.info(f"Saved VAPI config to {output_file}")
        return str(output_file)
    
    async def update_client_template(
        self, 
        client_id: str, 
        updates: Dict[str, Any]
    ) -> bool:
        """Update client-specific VAPI template configuration"""
        
        try:
            config_file = self.client_configs_dir / f"{client_id}.yaml"
            
            # Load existing or create new
            if config_file.exists():
                with open(config_file, 'r') as f:
                    current_config = yaml.safe_load(f)
            else:
                current_config = {}
            
            # Deep merge updates
            def deep_merge(base: dict, updates: dict) -> dict:
                for key, value in updates.items():
                    if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                        deep_merge(base[key], value)
                    else:
                        base[key] = value
                return base
            
            updated_config = deep_merge(current_config, updates)
            
            # Save updated configuration
            with open(config_file, 'w') as f:
                yaml.dump(updated_config, f, default_flow_style=False, indent=2)
            
            logger.info(f"Updated VAPI template for client {client_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update client template for {client_id}: {e}")
            return False


# Global template generator instance
_template_generator: Optional[VAPITemplateGenerator] = None


def get_vapi_template_generator() -> VAPITemplateGenerator:
    """Get the global VAPI template generator instance"""
    global _template_generator
    if _template_generator is None:
        _template_generator = VAPITemplateGenerator()
    return _template_generator
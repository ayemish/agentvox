"""
Industry Configuration System for SaaS Voice Call Center.
Supports multiple industries with specialized behaviors.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
import json
import yaml
from pathlib import Path

from ..core.config import get_settings


@dataclass
class PricingPsychology:
    """Pricing and psychology configuration for an industry"""
    emergency_multiplier: float = 1.5
    after_hours_multiplier: float = 1.3
    weekend_multiplier: float = 1.2
    diagnostic_fee: int = 0
    value_anchors: List[str] = field(default_factory=list)
    payment_options: List[str] = field(default_factory=lambda: ["cash", "card"])
    financing_available: bool = False
    insurance_accepted: bool = False


@dataclass
class ServiceType:
    """Service type definition for an industry"""
    name: str
    duration_minutes: int
    base_price_min: int
    base_price_max: int
    description: str
    requires_onsite: bool = True
    emergency_service: bool = False
    qualification_questions: List[str] = field(default_factory=list)


class EmergencyHandler(ABC):
    """Abstract base class for industry-specific emergency handlers"""
    
    @abstractmethod
    async def assess_severity(self, transcript: str, context: Dict[str, Any]) -> str:
        """Assess emergency severity: low, medium, high, critical"""
        pass
    
    @abstractmethod
    async def generate_response(self, transcript: str, context: Dict[str, Any], severity: str) -> str:
        """Generate appropriate emergency response"""
        pass
    
    @abstractmethod
    def get_emergency_keywords(self) -> List[str]:
        """Get list of emergency keywords for this industry"""
        pass


class BookingLogic(ABC):
    """Abstract base class for industry-specific booking logic"""
    
    @abstractmethod
    async def get_available_slots(
        self, 
        service_type: str, 
        urgency: str,
        preferred_times: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Get available appointment slots"""
        pass
    
    @abstractmethod
    async def calculate_pricing(
        self, 
        service_type: str, 
        urgency: str,
        time_of_day: str,
        day_of_week: str
    ) -> Dict[str, Any]:
        """Calculate pricing for service"""
        pass


@dataclass
class IndustryConfig:
    """Complete configuration for an industry"""
    name: str
    display_name: str
    urgency_keywords: List[str]
    qualification_questions: List[str]
    service_types: List[ServiceType]
    pricing_psychology: PricingPsychology
    emergency_handler: EmergencyHandler
    booking_logic: BookingLogic
    compliance_requirements: List[str]
    business_hours: Dict[str, Dict[str, str]]
    service_area_description: str = "Local service area"
    response_templates: Dict[str, str] = field(default_factory=dict)
    
    @classmethod
    def load(cls, industry_name: str, client_id: Optional[str] = None) -> 'IndustryConfig':
        """Load industry configuration"""
        config_path = Path(f"config/industries/{industry_name}.yaml")
        
        if not config_path.exists():
            raise ValueError(f"Industry config not found: {industry_name}")
        
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        # Load client-specific overrides if provided
        if client_id:
            client_config_path = Path(f"config/clients/{client_id}/industry_overrides.yaml")
            if client_config_path.exists():
                with open(client_config_path, 'r') as f:
                    client_overrides = yaml.safe_load(f)
                config_data.update(client_overrides.get(industry_name, {}))
        
        return cls._from_dict(config_data)
    
    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> 'IndustryConfig':
        """Create IndustryConfig from dictionary"""
        # This would be implemented to parse the YAML structure
        # For now, return a basic structure
        return cls(
            name=data['name'],
            display_name=data['display_name'],
            urgency_keywords=data['urgency_keywords'],
            qualification_questions=data['qualification_questions'],
            service_types=[ServiceType(**st) for st in data['service_types']],
            pricing_psychology=PricingPsychology(**data['pricing_psychology']),
            emergency_handler=cls._load_emergency_handler(data['name']),
            booking_logic=cls._load_booking_logic(data['name']),
            compliance_requirements=data['compliance_requirements'],
            business_hours=data['business_hours'],
            service_area_description=data.get('service_area_description', 'Local service area'),
            response_templates=data.get('response_templates', {})
        )
    
    @staticmethod
    def _load_emergency_handler(industry_name: str) -> EmergencyHandler:
        """Load appropriate emergency handler for industry"""
        handlers = {
            'plumbing': PlumbingEmergencyHandler(),
            'hvac': HVACEmergencyHandler(),
            'dental': DentalEmergencyHandler(),
            'electrical': ElectricalEmergencyHandler(),
            'roofing': RoofingEmergencyHandler()
        }
        return handlers.get(industry_name, DefaultEmergencyHandler())
    
    @staticmethod
    def _load_booking_logic(industry_name: str) -> BookingLogic:
        """Load appropriate booking logic for industry"""
        logic_handlers = {
            'plumbing': PlumbingBookingLogic(),
            'hvac': HVACBookingLogic(),
            'dental': DentalBookingLogic(),
            'electrical': ElectricalBookingLogic(),
            'roofing': RoofingBookingLogic()
        }
        return logic_handlers.get(industry_name, DefaultBookingLogic())
    
    def save(self, client_id: Optional[str] = None) -> None:
        """Save configuration to file"""
        if client_id:
            # Save as client override
            config_path = Path(f"config/clients/{client_id}/industry_overrides.yaml")
            config_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            # Save as base industry config
            config_path = Path(f"config/industries/{self.name}.yaml")
            config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert to dictionary and save
        config_dict = self._to_dict()
        with open(config_path, 'w') as f:
            yaml.dump(config_dict, f, default_flow_style=False)
    
    def _to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'name': self.name,
            'display_name': self.display_name,
            'urgency_keywords': self.urgency_keywords,
            'qualification_questions': self.qualification_questions,
            'service_types': [
                {
                    'name': st.name,
                    'duration_minutes': st.duration_minutes,
                    'base_price_min': st.base_price_min,
                    'base_price_max': st.base_price_max,
                    'description': st.description,
                    'requires_onsite': st.requires_onsite,
                    'emergency_service': st.emergency_service,
                    'qualification_questions': st.qualification_questions
                }
                for st in self.service_types
            ],
            'pricing_psychology': {
                'emergency_multiplier': self.pricing_psychology.emergency_multiplier,
                'after_hours_multiplier': self.pricing_psychology.after_hours_multiplier,
                'weekend_multiplier': self.pricing_psychology.weekend_multiplier,
                'diagnostic_fee': self.pricing_psychology.diagnostic_fee,
                'value_anchors': self.pricing_psychology.value_anchors,
                'payment_options': self.pricing_psychology.payment_options,
                'financing_available': self.pricing_psychology.financing_available,
                'insurance_accepted': self.pricing_psychology.insurance_accepted
            },
            'compliance_requirements': self.compliance_requirements,
            'business_hours': self.business_hours,
            'service_area_description': self.service_area_description,
            'response_templates': self.response_templates
        }


# Default implementations
class DefaultEmergencyHandler(EmergencyHandler):
    async def assess_severity(self, transcript: str, context: Dict[str, Any]) -> str:
        urgent_keywords = ['emergency', 'urgent', 'asap', 'immediately', 'crisis']
        if any(keyword in transcript.lower() for keyword in urgent_keywords):
            return 'high'
        return 'medium'
    
    async def generate_response(self, transcript: str, context: Dict[str, Any], severity: str) -> str:
        if severity == 'critical':
            return "This sounds like a critical situation. I'm connecting you with our emergency team immediately."
        elif severity == 'high':
            return "I understand this is urgent. I'm prioritizing your request and we'll have someone contact you within the hour."
        else:
            return "I can help you with that. Let me get you scheduled with our next available appointment."
    
    def get_emergency_keywords(self) -> List[str]:
        return ['emergency', 'urgent', 'asap', 'immediately', 'crisis', 'help']


class DefaultBookingLogic(BookingLogic):
    async def get_available_slots(
        self, 
        service_type: str, 
        urgency: str,
        preferred_times: List[str] = None
    ) -> List[Dict[str, Any]]:
        # Return basic availability
        return [
            {"date": "2024-01-15", "time": "10:00 AM", "available": True},
            {"date": "2024-01-15", "time": "2:00 PM", "available": True},
            {"date": "2024-01-16", "time": "9:00 AM", "available": True}
        ]
    
    async def calculate_pricing(
        self, 
        service_type: str, 
        urgency: str,
        time_of_day: str,
        day_of_week: str
    ) -> Dict[str, Any]:
        base_price = {"min": 150, "max": 300}
        
        if urgency == 'emergency':
            base_price["min"] = int(base_price["min"] * 1.5)
            base_price["max"] = int(base_price["max"] * 1.5)
        
        return {
            "price_range": base_price,
            "diagnostic_fee": 0,
            "total_estimate": base_price
        }


# Industry-specific handlers (will be implemented in separate files)
class PlumbingEmergencyHandler(EmergencyHandler):
    def get_emergency_keywords(self) -> List[str]:
        return [
            'leak', 'flooding', 'burst pipe', 'no water', 'sewage backup', 
            'gas smell', 'emergency', 'water everywhere', 'toilet overflow',
            'frozen pipes', 'no hot water'
        ]
    
    async def assess_severity(self, transcript: str, context: Dict[str, Any]) -> str:
        transcript_lower = transcript.lower()
        
        # Critical severity indicators
        critical_keywords = ['gas smell', 'flooding', 'sewage backup', 'burst pipe']
        if any(keyword in transcript_lower for keyword in critical_keywords):
            return 'critical'
        
        # High severity indicators  
        high_keywords = ['leak', 'no water', 'toilet overflow', 'emergency']
        if any(keyword in transcript_lower for keyword in high_keywords):
            return 'high'
        
        # Medium severity
        medium_keywords = ['slow drain', 'running toilet', 'dripping faucet']
        if any(keyword in transcript_lower for keyword in medium_keywords):
            return 'medium'
        
        return 'low'
    
    async def generate_response(self, transcript: str, context: Dict[str, Any], severity: str) -> str:
        if 'gas' in transcript.lower():
            return (
                "If you smell gas, please leave the building immediately and call the gas company. "
                "I'm also dispatching our emergency technician who will arrive within 2 hours. "
                "Do not use any electrical switches or create sparks."
            )
        elif severity == 'critical':
            return (
                "This sounds like a plumbing emergency that could cause significant water damage. "
                "I'm dispatching our emergency technician immediately. In the meantime, try to "
                "locate your main water shutoff valve to minimize damage. They'll arrive within 2 hours."
            )
        elif severity == 'high':
            return (
                "I understand this is urgent plumbing issue. I'm prioritizing your service call. "
                "We can have a technician there today. I have emergency slots available at 2 PM and 4 PM. "
                "Which works better for you?"
            )
        else:
            return (
                "I can help you with that plumbing issue. Our next available appointment is tomorrow morning. "
                "Would 9 AM or 11 AM work better for you?"
            )


class PlumbingBookingLogic(BookingLogic):
    async def get_available_slots(
        self, 
        service_type: str, 
        urgency: str,
        preferred_times: List[str] = None
    ) -> List[Dict[str, Any]]:
        # Plumbing-specific availability logic
        if urgency == 'emergency':
            return [
                {"date": "today", "time": "within 2 hours", "service_fee": 200},
                {"date": "today", "time": "within 4 hours", "service_fee": 150}
            ]
        else:
            return [
                {"date": "2024-01-15", "time": "9:00 AM", "duration": "2 hours"},
                {"date": "2024-01-15", "time": "1:00 PM", "duration": "2 hours"},
                {"date": "2024-01-16", "time": "8:00 AM", "duration": "2 hours"}
            ]
    
    async def calculate_pricing(
        self, 
        service_type: str, 
        urgency: str,
        time_of_day: str,
        day_of_week: str
    ) -> Dict[str, Any]:
        service_prices = {
            'drain_cleaning': {'min': 150, 'max': 300},
            'toilet_repair': {'min': 200, 'max': 400},
            'pipe_repair': {'min': 300, 'max': 800},
            'water_heater': {'min': 500, 'max': 1500},
            'emergency': {'min': 200, 'max': 600}
        }
        
        base_price = service_prices.get(service_type, {'min': 200, 'max': 500})
        
        # Apply multipliers
        if urgency == 'emergency':
            base_price['min'] = int(base_price['min'] * 1.5)
            base_price['max'] = int(base_price['max'] * 1.5)
        
        diagnostic_fee = 89
        
        return {
            "price_range": base_price,
            "diagnostic_fee": diagnostic_fee,
            "total_estimate": {
                "min": base_price['min'] + diagnostic_fee,
                "max": base_price['max'] + diagnostic_fee
            },
            "payment_options": ["cash", "card", "financing_available"]
        }


# Placeholder classes for other industries
class HVACEmergencyHandler(DefaultEmergencyHandler):
    pass

class DentalEmergencyHandler(DefaultEmergencyHandler):
    pass

class ElectricalEmergencyHandler(DefaultEmergencyHandler):
    pass

class RoofingEmergencyHandler(DefaultEmergencyHandler):
    pass

class HVACBookingLogic(DefaultBookingLogic):
    pass

class DentalBookingLogic(DefaultBookingLogic):
    pass

class ElectricalBookingLogic(DefaultBookingLogic):
    pass

class RoofingBookingLogic(DefaultBookingLogic):
    pass


def get_industry_config(industry_name: str, client_id: Optional[str] = None) -> IndustryConfig:
    """Get industry configuration for a client"""
    return IndustryConfig.load(industry_name, client_id)


def list_available_industries() -> List[Dict[str, str]]:
    """List all available industry configurations by scanning YAML files"""
    industries = []
    
    # Check for YAML files in config/industries directory
    config_dir = Path(__file__).parent.parent.parent / "config" / "industries"
    
    if config_dir.exists():
        for yaml_file in config_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r') as f:
                    config = yaml.safe_load(f)
                    industries.append({
                        "id": config.get("name", yaml_file.stem),
                        "name": config.get("display_name", yaml_file.stem.replace("_", " ").title()),
                        "category": config.get("category", "other")
                    })
            except Exception as e:
                # Skip invalid files, continue with others
                continue
    
    # Fallback list if no YAML files found
    if not industries:
        industries = [
            {"id": "plumbing", "name": "Plumbing & Water Services", "category": "home_services"},
            {"id": "hvac", "name": "HVAC & Climate Control", "category": "home_services"},
            {"id": "electrical", "name": "Electrical Services", "category": "home_services"},
            {"id": "roofing", "name": "Roofing & Exterior", "category": "home_services"},
            {"id": "dental", "name": "Dental Practice", "category": "healthcare"},
            {"id": "legal", "name": "Legal Services", "category": "professional_services"},
            {"id": "veterinary", "name": "Veterinary Care", "category": "healthcare"},
            {"id": "auto_repair", "name": "Auto Repair Services", "category": "automotive"}
        ]
    
    return industries
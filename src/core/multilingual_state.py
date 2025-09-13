"""
Multilingual AI Agent State Architecture
Supports 12+ languages with industry-specific workflows
"""
from typing import List, Optional, Dict, Any, Union
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class SupportedLanguage(str, Enum):
    ENGLISH = "en"
    SPANISH = "es"  
    RUSSIAN = "ru"
    CHINESE = "zh"
    FRENCH = "fr"
    ARABIC = "ar"
    PORTUGUESE = "pt"
    KOREAN = "ko"
    VIETNAMESE = "vi"
    GERMAN = "de"
    ITALIAN = "it"
    DUTCH = "nl"
    HAITIAN_CREOLE = "ht"


class Industry(str, Enum):
    # Home Services
    PLUMBING = "plumbing"
    HVAC = "hvac"
    ROOFING = "roofing"
    INTERIOR_RENOVATIONS = "interior_renovations"
    FENCING = "fencing"
    CONCRETE_DEMOLITION = "concrete_demolition"
    LANDSCAPING = "landscaping"
    IRONWORKS = "ironworks"
    
    # Professional Services
    REAL_ESTATE = "real_estate"
    IMMIGRATION_LAW = "immigration_law"
    LAW_FIRMS = "law_firms"
    DENTISTS = "dentists"
    AGENCIES = "agencies"
    
    # Healthcare/Beauty
    MEDICAL_SPAS = "medical_spas"
    DENTAL_PRACTICES = "dental_practices"
    BEAUTY_SALONS = "beauty_salons"


class CRMSystem(str, Enum):
    GOHIGHLEVEL = "ghl"
    SERVICETITAN = "servicetitan"
    BOULEVARD = "boulevard"


class Channel(str, Enum):
    VOICE = "voice"
    SMS = "sms"
    EMAIL = "email"
    WEBSITE_CHAT = "website_chat"
    INSTAGRAM_DM = "instagram_dm"
    FACEBOOK_DM = "facebook_dm"


class MessageDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class UrgencyLevel(str, Enum):
    EMERGENCY = "emergency"
    URGENT = "urgent"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class IntentType(str, Enum):
    # Universal intents
    APPOINTMENT_BOOKING = "appointment_booking"
    APPOINTMENT_RESCHEDULE = "appointment_reschedule"
    APPOINTMENT_CANCEL = "appointment_cancel"
    CONTACT_INFO_UPDATE = "contact_info_update"
    EMERGENCY_DISPATCH = "emergency_dispatch"
    GENERAL_INQUIRY = "general_inquiry"
    
    # Industry-specific intents
    IMMIGRATION_CONSULTATION = "immigration_consultation"
    POST_OP_FOLLOWUP = "post_op_followup"
    PAYMENT_INQUIRY = "payment_inquiry"
    GIFT_CARD_BALANCE = "gift_card_balance"
    SERVICE_HISTORY = "service_history"
    REACTIVATION_RESPONSE = "reactivation_response"


class CustomerProfile(BaseModel):
    """Multilingual customer profile"""
    id: str
    phone: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    
    # Address (all optional for international customers)
    address1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    
    # Language & Cultural Context
    preferred_language: SupportedLanguage = SupportedLanguage.ENGLISH
    detected_language: Optional[SupportedLanguage] = None
    cultural_context: Dict[str, Any] = Field(default_factory=dict)  # Time zones, holidays, customs
    
    # CRM Integration
    primary_crm: CRMSystem
    crm_contact_ids: Dict[CRMSystem, str] = Field(default_factory=dict)
    
    # Industry Context
    industry: Industry
    service_history: List[Dict[str, Any]] = Field(default_factory=list)
    last_service_date: Optional[datetime] = None
    lifetime_value: float = 0.0
    
    # Payment & Billing (for Boulevard integration)
    gift_card_balance: Optional[float] = None
    outstanding_balance: Optional[float] = None
    preferred_payment_method: Optional[str] = None
    
    def get_display_name(self) -> str:
        """Get customer display name"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        elif self.phone:
            return f"Customer {self.phone}"
        else:
            return f"Customer {self.id}"
    
    @property
    def ghl_contact_id(self) -> Optional[str]:
        """Get GoHighLevel contact ID"""
        return self.crm_contact_ids.get(CRMSystem.GOHIGHLEVEL)


class MultilingualMessage(BaseModel):
    """Message with language detection and translation capabilities"""
    content: str
    detected_language: Optional[SupportedLanguage] = None
    confidence: float = 0.0
    translation: Optional[Dict[SupportedLanguage, str]] = None
    
    direction: MessageDirection
    timestamp: datetime = Field(default_factory=datetime.now)
    channel: Channel
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IndustryServiceCatalog(BaseModel):
    """Industry-specific service catalog"""
    industry: Industry
    services: List[Dict[str, Any]] = Field(default_factory=list)
    pricing_tiers: Dict[str, float] = Field(default_factory=dict)
    service_providers: List[str] = Field(default_factory=list)
    
    # Boulevard-specific
    treatment_categories: Optional[List[str]] = None
    gift_card_denominations: Optional[List[float]] = None
    
    # ServiceTitan-specific  
    job_types: Optional[List[str]] = None
    technician_specialties: Optional[List[str]] = None


class MultilingualIntent(BaseModel):
    """Intent analysis with cultural context"""
    primary_intent: IntentType
    confidence: float
    secondary_intents: List[IntentType] = Field(default_factory=list)
    
    # Language-specific context
    detected_language: SupportedLanguage
    cultural_nuances: Dict[str, Any] = Field(default_factory=dict)
    urgency_cultural_context: Optional[str] = None  # "Hispanic cultures often express urgency differently"
    urgency_level: UrgencyLevel = Field(default=UrgencyLevel.NORMAL)
    
    # Industry context
    industry_specific_data: Dict[str, Any] = Field(default_factory=dict)
    requires_interpreter: bool = False


class CRMOperation(BaseModel):
    """CRM operation request"""
    crm_system: CRMSystem
    operation_type: str
    data: Dict[str, Any]
    language_context: SupportedLanguage
    success: bool = False
    error: Optional[str] = None


class MultilingualResponse(BaseModel):
    """Response in customer's preferred language"""
    primary_language: SupportedLanguage
    content: str
    translations: Dict[SupportedLanguage, str] = Field(default_factory=dict)
    
    # Cultural adaptation
    culturally_adapted: bool = False
    cultural_notes: Optional[str] = None
    
    # Delivery options
    channel: Channel
    scheduled_for: Optional[datetime] = None
    requires_human_review: bool = False


# Main LangGraph State
class MultilingualAgentState(TypedDict):
    # Input
    customer_id: str
    current_message: MultilingualMessage
    channel: Channel
    
    # Customer Context
    customer_profile: Optional[CustomerProfile]
    conversation_history: List[MultilingualMessage]
    industry_catalog: Optional[IndustryServiceCatalog]
    
    # Analysis Results
    intent_analysis: Optional[MultilingualIntent]
    language_detection: Optional[Dict[str, float]]  # Language confidence scores
    
    # Business Operations
    appointment_request: Optional[Dict[str, Any]]
    contact_updates: Optional[Dict[str, Any]]
    payment_operations: Optional[List[Dict[str, Any]]]
    
    # External System Operations
    crm_operations: List[CRMOperation]
    outbound_campaigns: List[Dict[str, Any]]
    
    # Responses
    responses_to_send: List[MultilingualResponse]
    
    # Flow Control
    next_agent: str
    completed: bool
    requires_human_escalation: bool
    requires_clarification: Optional[Dict[str, Any]]  # For missing info requests
    errors: List[str]
    
    # Original webhook data (for accessing GHL contact info)
    webhook_data: Optional[Dict[str, Any]]
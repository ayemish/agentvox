"""
Pydantic models for structured AI outputs
Eliminates need for JSON parsing and provides type safety
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class ContactUpdateAction(str, Enum):
    UPDATE_ADDRESS = "update_address"
    UPDATE_PHONE = "update_phone"
    UPDATE_EMAIL = "update_email"
    UPDATE_NAME = "update_name"
    NO_UPDATE = "no_update"
    NEEDS_MORE_INFO = "needs_more_info"


class AddressUpdate(BaseModel):
    """Structured model for address updates"""
    action: ContactUpdateAction
    address1: Optional[str] = Field(None, description="Street address")
    city: Optional[str] = Field(None, description="City name")
    state: Optional[str] = Field(None, description="State abbreviation")
    postal_code: Optional[str] = Field(None, description="ZIP code")
    needs_more_info: bool = Field(False, description="Whether more information is needed")
    response_message: Optional[str] = Field(None, description="Message to send to customer")


class ContactUpdate(BaseModel):
    """Structured model for any contact field update"""
    action: ContactUpdateAction
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    needs_more_info: bool = False
    response_message: Optional[str] = None
    confidence: float = Field(default=0.8, description="Confidence in the extraction")


class IntentClassification(BaseModel):
    """Structured model for intent classification"""
    primary_intent: str
    confidence: float
    requires_action: bool
    suggested_agent: Optional[str] = None
    context_references: List[str] = Field(default_factory=list)


class CustomerInformationRequest(BaseModel):
    """Structured model for customer information requests"""
    requesting_info: bool
    info_types: List[str] = Field(default_factory=list)  # ["address", "phone", "email", "appointments"]
    specific_questions: List[str] = Field(default_factory=list)
    response_message: str


class MessageAnalysisComplete(BaseModel):
    """Complete structured analysis of customer message"""
    intent: IntentClassification
    contact_update: Optional[ContactUpdate] = None
    info_request: Optional[CustomerInformationRequest] = None
    sentiment: str
    urgency_level: str
    requires_followup: bool
    summary: str
    suggested_response: str
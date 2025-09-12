"""
Optimal LangGraph State Definition
Using Pydantic for type safety and clear data contracts
"""
from typing import List, Optional, Dict, Any
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class MessageDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class AgentAction(str, Enum):
    ANALYZE_MESSAGE = "analyze_message"
    UPDATE_CONTACT = "update_contact"
    SYNC_CRM = "sync_crm"
    SEND_MESSAGE = "send_message"
    COMPLETE = "complete"


class CustomerData(BaseModel):
    """Structured customer information"""
    id: str
    phone: str
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    address1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    crm_contact_id: Optional[str] = None
    
    def get_display_name(self) -> str:
        if self.first_name or self.last_name:
            return f"{self.first_name or ''} {self.last_name or ''}".strip()
        return self.phone


class MessageData(BaseModel):
    """Structured message information"""
    content: str
    direction: MessageDirection
    timestamp: datetime = Field(default_factory=datetime.now)
    channel: str = "sms"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ContactUpdate(BaseModel):
    """Structured contact update information"""
    field_updates: Dict[str, str] = Field(default_factory=dict)
    needs_crm_sync: bool = False
    confidence: float = 0.0
    
    
class CRMOperation(BaseModel):
    """Structured CRM operation"""
    operation_type: str  # "update_contact", "create_task", etc.
    data: Dict[str, Any]
    success: bool = False
    error: Optional[str] = None


class MessageToSend(BaseModel):
    """Structured outbound message"""
    recipient: str
    content: str
    channel: str = "sms"
    scheduled_for: Optional[datetime] = None


# LangGraph State (TypedDict for LangGraph compatibility)
class OptimalAgentState(TypedDict):
    # Input data
    customer_id: str
    current_message: MessageData
    channel: str
    
    # Enriched data
    customer_data: Optional[CustomerData]
    conversation_history: List[MessageData]
    
    # Analysis results
    intent: Optional[str]
    contact_updates: Optional[ContactUpdate]
    
    # Operations to perform
    crm_operations: List[CRMOperation]
    messages_to_send: List[MessageToSend]
    
    # Flow control
    next_action: AgentAction
    completed: bool
    errors: List[str]
"""
LangGraph State Management for Voice Agent Platform

Lightweight in-memory state that flows between agents during a single request.
Supabase persistence handled separately by webhook layer (existing working pattern).

Follows LangGraph best practices:
- Agents communicate through shared state
- CRM Integration Agent handles ALL external CRM calls
- Other agents consume state data only (no direct external calls)
- Master Orchestrator controls agent execution order
"""

from typing import Dict, List, Any, Optional, TypedDict
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class AgentType(str, Enum):
    """Available agent types in the system"""
    MASTER_ORCHESTRATOR = "master_orchestrator"
    CRM_INTEGRATION = "crm_integration_agent"  
    COMMUNICATION = "communication_agent"
    APPOINTMENT = "appointment_agent"
    ANALYSIS = "analysis_agent"


class ChannelType(str, Enum):
    """Communication channels"""
    VOICE = "voice"
    SMS = "sms"
    EMAIL = "email"
    CHAT = "chat"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    WHATSAPP = "whatsapp"


class PriorityLevel(int, Enum):
    """Request priority levels"""
    LOW = 1
    NORMAL = 2
    MEDIUM = 3
    HIGH = 4
    CRITICAL = 5


@dataclass 
class ContactData:
    """Simple contact data structure populated by CRM Integration Agent"""
    # Basic info
    customer_id: str  # GHL contact ID
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    
    # Address fields
    address1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    
    # Metadata
    source: Optional[str] = None
    tags: List[str] = None
    fetched_at: Optional[datetime] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.fetched_at is None:
            self.fetched_at = datetime.utcnow()
    
    def get_formatted_address(self) -> Optional[str]:
        """Get properly formatted address string"""
        if not any([self.address1, self.city, self.state, self.postal_code]):
            return None
            
        address_parts = []
        
        if self.address1:
            address_parts.append(self.address1)
        
        # Build location string with proper formatting  
        location_parts = []
        if self.city:
            location_parts.append(self.city)
        if self.state and self.postal_code:
            location_parts.append(f"{self.state} {self.postal_code}")
        elif self.state:
            location_parts.append(self.state)
        elif self.postal_code:
            location_parts.append(self.postal_code)
        
        if location_parts:
            address_parts.append(", ".join(location_parts))
        
        return ", ".join(address_parts) if address_parts else None
    
    def get_display_name(self) -> str:
        """Get display name for the contact"""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        elif self.first_name:
            return self.first_name
        return "Customer"
    
    def get_contact_info_summary(self) -> str:
        """Get formatted contact info for display to user"""
        info_parts = []
        
        # Name
        display_name = self.get_display_name()
        if display_name != "Customer":
            info_parts.append(f"Name: {display_name}")
        
        # Phone and email
        if self.phone:
            info_parts.append(f"Phone: {self.phone}")
        if self.email:
            info_parts.append(f"Email: {self.email}")
        
        # Address
        address = self.get_formatted_address()
        if address:
            info_parts.append(f"Address: {address}")
        else:
            info_parts.append("Address: We don't have an address on file for you. You can provide it and I'll update your record.")
        
        return "; ".join(info_parts) if info_parts else ""


@dataclass 
class AppointmentData:
    """Structured appointment information"""
    appointment_id: Optional[str] = None
    contact_id: Optional[str] = None
    scheduled_time: Optional[str] = None
    end_time: Optional[str] = None
    title: Optional[str] = None
    service_type: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    calendar_id: Optional[str] = None
    location: Optional[str] = None
    
    # Parsed/computed fields
    formatted_date: Optional[str] = None
    formatted_time: Optional[str] = None
    duration_minutes: Optional[int] = None


@dataclass
class AgentAction:
    """Record of agent actions taken"""
    agent_type: AgentType
    action_type: str
    timestamp: datetime
    data: Dict[str, Any] = field(default_factory=dict)
    success: bool = True
    error_message: Optional[str] = None


@dataclass
class AgentResponse:
    """Standardized agent response structure"""
    agent_type: AgentType
    success: bool
    message: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    actions_taken: List[str] = field(default_factory=list)
    next_suggested_agent: Optional[AgentType] = None
    error_message: Optional[str] = None
    processing_time_ms: Optional[int] = None


class AgentState(TypedDict, total=False):
    """
    Lightweight state object that flows between agents during request processing.
    
    LangGraph Best Practices:
    1. Single source of truth for request data
    2. CRM Integration Agent enriches state early in flow
    3. Other agents consume state data only (no external calls)
    4. Supabase persistence handled separately by webhook layer
    """
    
    # Core request data
    request_id: str
    customer_id: str  # GHL contact ID
    current_message: str
    channel: ChannelType
    timestamp: str
    
    # Contact data (populated by CRM Integration Agent ONLY)
    contact_data: Optional[ContactData]
    
    # Appointment data (populated by Appointment Agent)
    appointment_data: Optional[Dict[str, Any]]
    appointments_list: Optional[List[AppointmentData]]
    
    # Request analysis
    intent: Optional[str]
    sentiment: Optional[str] 
    priority_level: Optional[PriorityLevel]
    urgency: Optional[str]
    requires_human_handoff: Optional[bool]
    
    # Agent orchestration
    current_agent: Optional[AgentType]
    agents_involved: Optional[List[AgentType]]
    agent_responses: Optional[Dict[str, AgentResponse]]
    
    # Communication strategy  
    communication_strategy: Optional[Dict[str, Any]]
    response_channel: Optional[ChannelType]
    multi_channel_delivery: Optional[bool]
    
    # Final response
    response: Optional[Dict[str, Any]]
    response_message: Optional[str]
    
    # Metadata and tracking
    webhook_data: Optional[Dict[str, Any]]  # Original webhook data
    customer_data: Optional[Dict[str, Any]]  # Legacy field for backwards compatibility
    channel_metadata: Optional[Dict[str, Any]]
    conversation_context: Optional[Dict[str, Any]]
    session_data: Optional[Dict[str, Any]]
    
    # Error handling
    errors: Optional[List[str]]
    warnings: Optional[List[str]]
    
    # Action history
    action_history: Optional[List[AgentAction]]
    
    # Industry/client context
    industry_name: Optional[str]
    client_id: Optional[str]
    location_data: Optional[Dict[str, Any]]


def create_initial_state(
    request_id: str,
    customer_id: str, 
    current_message: str,
    channel: ChannelType,
    webhook_data: Optional[Dict[str, Any]] = None,
    industry_name: str = "plumbing",
    client_id: str = "tennessee_standard"
) -> AgentState:
    """Create initial state object for a new request"""
    
    return AgentState(
        request_id=request_id,
        customer_id=customer_id,
        current_message=current_message,
        channel=channel,
        timestamp=datetime.utcnow().isoformat(),
        
        # Initialize empty collections
        agents_involved=[],
        agent_responses={},
        errors=[],
        warnings=[],
        action_history=[],
        
        # Context data
        webhook_data=webhook_data or {},
        industry_name=industry_name,
        client_id=client_id,
        
        # Backwards compatibility
        customer_data=webhook_data or {}
    )


def update_state(state: AgentState, updates: Dict[str, Any]) -> AgentState:
    """
    Immutable state update following LangGraph patterns.
    Returns new state with updates applied.
    """
    new_state = state.copy()
    
    for key, value in updates.items():
        if key in new_state or hasattr(AgentState, key):
            new_state[key] = value
    
    return new_state


def add_agent_response(
    state: AgentState, 
    agent_type: AgentType,
    response: AgentResponse
) -> AgentState:
    """Add an agent response to the state"""
    
    # Initialize if needed
    if not state.get("agent_responses"):
        state["agent_responses"] = {}
    if not state.get("agents_involved"):
        state["agents_involved"] = []
    
    # Add response
    state["agent_responses"][agent_type.value] = response
    
    # Track agent involvement
    if agent_type not in state["agents_involved"]:
        state["agents_involved"].append(agent_type)
    
    # Update current agent
    state["current_agent"] = agent_type
    
    return state


def add_action_to_history(
    state: AgentState,
    agent_type: AgentType,
    action_type: str, 
    data: Optional[Dict[str, Any]] = None,
    success: bool = True,
    error_message: Optional[str] = None
) -> AgentState:
    """Add an action to the state history"""
    
    if not state.get("action_history"):
        state["action_history"] = []
    
    action = AgentAction(
        agent_type=agent_type,
        action_type=action_type,
        timestamp=datetime.utcnow(),
        data=data or {},
        success=success,
        error_message=error_message
    )
    
    state["action_history"].append(action)
    return state


def get_contact_data(state: AgentState) -> Optional[ContactData]:
    """Safely get contact data from state"""
    return state.get("contact_data")


def should_fetch_fresh_contact_data(state: AgentState, max_age_minutes: int = 5) -> bool:
    """Determine if contact data needs to be refreshed"""
    contact_data = state.get("contact_data")
    if not contact_data:
        return True
    
    if not contact_data.fetched_at:
        return True
    
    try:
        from datetime import timedelta
        age_threshold = datetime.utcnow() - timedelta(minutes=max_age_minutes)
        return contact_data.fetched_at < age_threshold
    except:
        return True  # If parsing fails, fetch fresh data


def create_contact_data_from_crm_response(crm_response: Dict[str, Any]) -> ContactData:
    """
    Create ContactData from GHL API response.
    Called by CRM Integration Agent only.
    """
    # Handle nested contact structure from GHL API
    contact_info = crm_response.get("contact", crm_response)
    
    # Parse tags if they're a string
    tags = contact_info.get("tags", [])
    if isinstance(tags, str):
        tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
    elif not isinstance(tags, list):
        tags = []
    
    return ContactData(
        customer_id=contact_info.get("id", ""),
        first_name=contact_info.get("firstName"),
        last_name=contact_info.get("lastName"), 
        email=contact_info.get("email"),
        phone=contact_info.get("phone"),
        address1=contact_info.get("address1"),
        city=contact_info.get("city"),
        state=contact_info.get("state"),
        postal_code=contact_info.get("postalCode"),
        country=contact_info.get("country"),
        source=contact_info.get("source"),
        tags=tags,
        fetched_at=datetime.utcnow()
    )
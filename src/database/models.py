"""
Database models using Pydantic for validation and SQLAlchemy-style definitions.
Compatible with Supabase PostgreSQL schema.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator


class CustomerBase(BaseModel):
    phone: str = Field(..., max_length=20, description="Customer phone number")
    email: Optional[str] = Field(None, max_length=255, description="Customer email")
    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")
    ghl_contact_id: Optional[str] = Field(None, max_length=255, description="GoHighLevel contact ID")
    lifecycle_stage: str = Field("lead", max_length=50, description="Customer lifecycle stage")
    assigned_agent: Optional[str] = Field(None, max_length=50, description="Assigned agent")
    priority_level: int = Field(3, ge=1, le=5, description="Priority level (1-5)")

    @validator('phone')
    def validate_phone(cls, v):
        # Basic phone validation - can be enhanced
        if not v.startswith('+'):
            raise ValueError('Phone number must start with +')
        return v

    @validator('email')
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v


class Customer(CustomerBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


class AgentInteractionBase(BaseModel):
    customer_id: UUID
    agent_type: str = Field(..., max_length=50, description="Type of agent")
    interaction_type: str = Field(..., max_length=50, description="Type of interaction")
    request_data: Optional[Dict[str, Any]] = Field(None, description="Request payload")
    response_data: Optional[Dict[str, Any]] = Field(None, description="Response payload")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
    success: bool = Field(True, description="Whether interaction was successful")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class AgentInteraction(AgentInteractionBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


class ConversationStateBase(BaseModel):
    customer_id: UUID
    channel: str = Field(..., max_length=50, description="Communication channel")
    current_agent: Optional[str] = Field(None, max_length=50, description="Current processing agent")
    state_data: Optional[Dict[str, Any]] = Field(None, description="Agent state data")
    context: Optional[Dict[str, Any]] = Field(None, description="Conversation context")
    last_message: Optional[str] = Field(None, description="Last message content")
    last_activity: datetime = Field(default_factory=datetime.now)

    @validator('channel')
    def validate_channel(cls, v):
        valid_channels = ['voice', 'sms', 'email', 'web', 'chat']
        if v not in valid_channels:
            raise ValueError(f'Channel must be one of: {valid_channels}')
        return v


class ConversationState(ConversationStateBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


class AgentWorkflowBase(BaseModel):
    workflow_name: str = Field(..., max_length=255, description="Workflow name")
    trigger_type: str = Field(..., max_length=50, description="Workflow trigger type")
    agent_sequence: List[str] = Field(..., description="Sequence of agents to execute")
    conditions: Optional[Dict[str, Any]] = Field(None, description="Workflow conditions")
    active: bool = Field(True, description="Whether workflow is active")

    @validator('agent_sequence')
    def validate_agent_sequence(cls, v):
        if not v or len(v) == 0:
            raise ValueError('Agent sequence cannot be empty')
        return v


class AgentWorkflow(AgentWorkflowBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


class AgentMetricBase(BaseModel):
    agent_type: str = Field(..., max_length=50, description="Agent type")
    metric_name: str = Field(..., max_length=100, description="Metric name")
    metric_value: float = Field(..., description="Metric value")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


class AgentMetric(AgentMetricBase):
    id: UUID = Field(default_factory=uuid4)
    timestamp: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


class AppointmentBase(BaseModel):
    customer_id: UUID
    ghl_appointment_id: Optional[str] = Field(None, max_length=255, description="GHL appointment ID")
    service_type: Optional[str] = Field(None, max_length=100, description="Service type")
    scheduled_at: datetime = Field(..., description="Appointment scheduled time")
    duration_minutes: int = Field(30, ge=15, le=480, description="Duration in minutes")
    status: str = Field("scheduled", max_length=50, description="Appointment status")
    notes: Optional[str] = Field(None, description="Appointment notes")
    agent_booked: Optional[str] = Field(None, max_length=50, description="Agent that booked")

    @validator('status')
    def validate_status(cls, v):
        valid_statuses = ['scheduled', 'confirmed', 'completed', 'cancelled', 'no_show']
        if v not in valid_statuses:
            raise ValueError(f'Status must be one of: {valid_statuses}')
        return v


class Appointment(AppointmentBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


class VoiceTranscriptBase(BaseModel):
    customer_id: UUID
    interaction_id: UUID
    transcript: str = Field(..., description="Voice transcript text")
    language: str = Field("en", max_length=10, description="Language code")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    duration_seconds: Optional[int] = Field(None, ge=0, description="Audio duration in seconds")
    audio_url: Optional[str] = Field(None, description="URL to audio file")

    @validator('confidence_score')
    def validate_confidence(cls, v):
        if v is not None and (v < 0 or v > 1):
            raise ValueError('Confidence score must be between 0 and 1')
        return v


class VoiceTranscript(VoiceTranscriptBase):
    id: UUID = Field(default_factory=uuid4)
    processed_at: datetime = Field(default_factory=datetime.now)

    class Config:
        orm_mode = True


# Request/Response models for API endpoints
class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    ghl_contact_id: Optional[str] = Field(None, max_length=255)
    lifecycle_stage: Optional[str] = Field(None, max_length=50)
    assigned_agent: Optional[str] = Field(None, max_length=50)
    priority_level: Optional[int] = Field(None, ge=1, le=5)


class AgentInteractionCreate(AgentInteractionBase):
    pass


class ConversationStateCreate(ConversationStateBase):
    pass


class ConversationStateUpdate(BaseModel):
    current_agent: Optional[str] = Field(None, max_length=50)
    state_data: Optional[Dict[str, Any]] = None
    context: Optional[Dict[str, Any]] = None
    last_message: Optional[str] = None
    last_activity: Optional[datetime] = None


class AppointmentCreate(AppointmentBase):
    pass


class AppointmentUpdate(BaseModel):
    ghl_appointment_id: Optional[str] = Field(None, max_length=255)
    service_type: Optional[str] = Field(None, max_length=100)
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=15, le=480)
    status: Optional[str] = Field(None, max_length=50)
    notes: Optional[str] = None
    agent_booked: Optional[str] = Field(None, max_length=50)
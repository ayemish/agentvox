"""
Database models for Universal Voice Agent Platform MVP Schema.
Multi-industry support with comprehensive conversation state management.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, validator

# =====================================================
# AGENT PERFORMANCE MODELS
# =====================================================

class AgentMetricBase(BaseModel):
    agent_type: str = Field(..., max_length=50, description="Type of agent")
    metric_name: str = Field(..., max_length=100, description="Metric name")
    metric_value: float = Field(..., description="Metric value")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

class AgentMetric(AgentMetricBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True

class AgentInteractionBase(BaseModel):
    customer_id: str = Field(..., max_length=255, description="Customer ID (UUID or string)")
    agent_type: str = Field(..., max_length=50, description="Type of agent")
    request_data: Dict[str, Any] = Field(default_factory=dict, description="Request data")
    response_data: Dict[str, Any] = Field(default_factory=dict, description="Response data")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
    success: bool = Field(True, description="Whether the interaction was successful")
    error_message: Optional[str] = Field(None, description="Error message if failed")

class AgentInteraction(AgentInteractionBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True

class AgentInteractionCreate(AgentInteractionBase):
    pass


# =====================================================
# INDUSTRY CONFIGURATION MODELS
# =====================================================

class IndustryConfigBase(BaseModel):
    industry_key: str = Field(..., max_length=50, description="Industry identifier")
    display_name: str = Field(..., max_length=100, description="Display name")
    config: Dict[str, Any] = Field(default_factory=dict, description="Industry configuration")
    services: Optional[Dict[str, Any]] = Field(None, description="Available services")
    business_hours: Optional[Dict[str, Any]] = Field(None, description="Operating hours")
    emergency_keywords: List[str] = Field(default_factory=list, description="Emergency keywords")
    active: bool = Field(True, description="Whether industry config is active")


class IndustryConfig(IndustryConfigBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


# =====================================================
# CUSTOMER MODELS - Multi-CRM Support
# =====================================================

class CustomerBase(BaseModel):
    industry_key: str = Field(..., max_length=50, description="Industry type")
    phone: str = Field(..., max_length=20, description="Customer phone number")
    email: Optional[str] = Field(None, max_length=255, description="Customer email")
    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")
    
    # Multilingual support
    preferred_language: str = Field("en", max_length=5, description="ISO 639-1 language code")
    detected_languages: List[str] = Field(default_factory=list, description="Languages detected in conversations")
    cultural_context: Optional[Dict[str, Any]] = Field(None, description="Cultural preferences and context")
    
    # Multi-CRM support
    primary_crm_type: str = Field("ghl", max_length=50, description="Primary CRM system")
    crm_contacts: Dict[str, str] = Field(default_factory=dict, description="CRM contact IDs")
    
    # Business fields
    lifecycle_stage: str = Field("lead", max_length=50, description="Customer lifecycle stage")
    lead_source: Optional[str] = Field(None, max_length=100, description="Lead source")
    
    # Metadata and scoring
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    tags: List[str] = Field(default_factory=list, description="Customer tags")
    quality_score: int = Field(5, ge=1, le=10, description="Lead quality score")
    lifetime_value: float = Field(0.0, ge=0.0, description="Customer lifetime value")
    
    # Sync tracking
    last_crm_sync: Optional[datetime] = Field(None, description="Last CRM sync time")
    crm_sync_status: str = Field("pending", max_length=50, description="CRM sync status")

    @validator('phone')
    def validate_phone(cls, v):
        # Remove formatting for storage, but accept various formats
        cleaned = ''.join(filter(str.isdigit, v))
        if len(cleaned) < 10:
            raise ValueError('Phone number must have at least 10 digits')
        return v

    @validator('email')
    def validate_email(cls, v):
        if v and '@' not in v:
            raise ValueError('Invalid email format')
        return v

    @validator('lifecycle_stage')
    def validate_lifecycle_stage(cls, v):
        valid_stages = ['lead', 'qualified', 'customer', 'closed_won', 'closed_lost']
        if v not in valid_stages:
            raise ValueError(f'Lifecycle stage must be one of: {valid_stages}')
        return v


class Customer(CustomerBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


# =====================================================
# CONVERSATION MODELS - Multi-Channel State Management
# =====================================================

class ConversationBase(BaseModel):
    customer_id: str = Field(..., max_length=255, description="Customer ID from CRM system")
    session_id: UUID = Field(default_factory=uuid4, description="Session grouping ID")
    channel: str = Field(..., max_length=50, description="Communication channel")
    external_conversation_id: Optional[str] = Field(None, max_length=255, description="External system ID")
    
    # Multilingual support
    conversation_language: str = Field("en", max_length=5, description="Primary language for this conversation")
    language_confidence: float = Field(1.0, ge=0.0, le=1.0, description="Language detection confidence")
    cultural_adaptations: List[str] = Field(default_factory=list, description="Cultural adaptations applied")
    
    # AI agent state management
    current_phase: Optional[str] = Field(None, max_length=50, description="Current conversation phase")
    current_agent: Optional[str] = Field(None, max_length=50, description="Current processing agent")
    agent_flow_path: List[str] = Field(default_factory=list, description="Agents that processed this conversation")
    
    # Urgency handling
    urgency_level: str = Field("standard", max_length=20, description="Urgency level")
    urgency_detected_at: Optional[datetime] = Field(None, description="When urgency was detected")
    urgency_keywords_matched: List[str] = Field(default_factory=list, description="Matched urgency keywords")
    
    # Comprehensive context
    context: Dict[str, Any] = Field(default_factory=dict, description="Complete conversation state")
    
    # Outcomes and results
    outcome: Optional[str] = Field(None, max_length=50, description="Conversation outcome")
    outcome_value: Optional[float] = Field(None, ge=0.0, description="Revenue or value")
    disposition: Optional[str] = Field(None, max_length=100, description="Detailed outcome reason")
    
    # Content management
    transcript: Optional[str] = Field(None, description="Full conversation transcript")
    summary: Optional[str] = Field(None, description="AI-generated summary")
    
    # Integration tracking
    vapi_call_id: Optional[str] = Field(None, max_length=255, description="VAPI call ID")
    ghl_conversation_id: Optional[str] = Field(None, max_length=255, description="GHL conversation ID")
    
    # Quality and review
    requires_review: bool = Field(False, description="Requires human review")
    review_notes: Optional[str] = Field(None, description="Review notes")

    @validator('channel')
    def validate_channel(cls, v):
        valid_channels = ['voice', 'sms', 'email', 'website_chat', 'instagram_dm', 'facebook_dm']
        if v not in valid_channels:
            raise ValueError(f'Channel must be one of: {valid_channels}')
        return v

    @validator('urgency_level')
    def validate_urgency_level(cls, v):
        valid_levels = ['emergency', 'urgent', 'standard']
        if v not in valid_levels:
            raise ValueError(f'Urgency level must be one of: {valid_levels}')
        return v

    @validator('current_phase')
    def validate_phase(cls, v):
        if v is None:
            return v
        valid_phases = ['greeting', 'qualification', 'objection_handling', 'scheduling', 'closing']
        if v not in valid_phases:
            raise ValueError(f'Phase must be one of: {valid_phases}')
        return v


class Conversation(ConversationBase):
    id: UUID = Field(default_factory=uuid4)
    started_at: datetime = Field(default_factory=datetime.now)
    ended_at: Optional[datetime] = Field(None, description="When conversation ended")
    last_activity: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


# =====================================================
# MESSAGE MODELS - Detailed Message History
# =====================================================

class MessageBase(BaseModel):
    conversation_id: UUID
    direction: str = Field(..., max_length=10, description="Message direction")
    sender_type: str = Field(..., max_length=20, description="Who sent the message")
    content: str = Field(..., description="Message content")
    content_type: str = Field("text", max_length=50, description="Content type")
    
    # Multilingual support
    language: str = Field("en", max_length=5, description="Message language")
    original_content: Optional[str] = Field(None, description="Original content if translated")
    translation_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Translation confidence")
    
    # Channel-specific metadata
    channel_metadata: Dict[str, Any] = Field(default_factory=dict, description="Channel-specific data")
    
    # AI processing
    processed_by_agent: Optional[str] = Field(None, max_length=50, description="Processing agent")
    ai_confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="AI confidence score")
    intent_detected: Optional[str] = Field(None, max_length=100, description="Detected customer intent")
    sentiment_score: Optional[float] = Field(None, ge=-1.0, le=1.0, description="Sentiment analysis score")
    
    # Integration
    external_message_id: Optional[str] = Field(None, max_length=255, description="External message ID")

    @validator('direction')
    def validate_direction(cls, v):
        valid_directions = ['inbound', 'outbound']
        if v not in valid_directions:
            raise ValueError(f'Direction must be one of: {valid_directions}')
        return v

    @validator('sender_type')
    def validate_sender_type(cls, v):
        valid_types = ['customer', 'agent', 'system']
        if v not in valid_types:
            raise ValueError(f'Sender type must be one of: {valid_types}')
        return v


class Message(MessageBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


# =====================================================
# APPOINTMENT MODELS - Universal Scheduling
# =====================================================

class AppointmentBase(BaseModel):
    customer_id: str = Field(..., max_length=255, description="Customer ID from CRM system")
    conversation_id: Optional[UUID] = Field(None, description="Related conversation")
    
    # Multi-CRM appointment tracking
    crm_appointment_id: Optional[str] = Field(None, max_length=255, description="CRM appointment ID")
    crm_type: Optional[str] = Field(None, max_length=50, description="Which CRM system")
    
    # Appointment details
    appointment_type: str = Field(..., max_length=50, description="Type of appointment")
    service_type: Optional[str] = Field(None, max_length=100, description="Service type")
    
    # Scheduling
    scheduled_at: datetime = Field(..., description="Appointment time")
    duration_minutes: int = Field(60, ge=15, le=480, description="Duration in minutes")
    
    # Assignment
    assigned_to: Optional[str] = Field(None, max_length=255, description="Service provider")
    assigned_metadata: Dict[str, Any] = Field(default_factory=dict, description="Provider details")
    
    # Status and value
    status: str = Field("scheduled", max_length=50, description="Appointment status")
    estimated_value: Optional[float] = Field(None, ge=0.0, description="Estimated value")
    actual_value: Optional[float] = Field(None, ge=0.0, description="Actual value")
    
    # Details
    notes: Optional[str] = Field(None, description="Appointment notes")
    special_instructions: Optional[str] = Field(None, description="Special instructions")

    @validator('appointment_type')
    def validate_appointment_type(cls, v):
        valid_types = ['service_call', 'estimate', 'consultation', 'emergency', 'showing', 'meeting']
        if v not in valid_types:
            raise ValueError(f'Appointment type must be one of: {valid_types}')
        return v

    @validator('status')
    def validate_status(cls, v):
        valid_statuses = ['scheduled', 'confirmed', 'in_progress', 'completed', 'cancelled', 'no_show']
        if v not in valid_statuses:
            raise ValueError(f'Status must be one of: {valid_statuses}')
        return v


class Appointment(AppointmentBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


# =====================================================
# CONVERSATION SUMMARY MODELS
# =====================================================

class ConversationSummaryBase(BaseModel):
    customer_id: str = Field(..., max_length=255, description="Customer ID from CRM system")
    summary_type: str = Field(..., max_length=50, description="Type of summary")
    date_range_start: datetime = Field(..., description="Summary period start")
    date_range_end: datetime = Field(..., description="Summary period end")
    
    # Content
    summary: str = Field(..., description="AI-generated summary")
    key_topics: List[str] = Field(default_factory=list, description="Main topics")
    action_items: List[str] = Field(default_factory=list, description="Follow-up items")
    
    # Metadata
    conversations_included: int = Field(0, ge=0, description="Number of conversations")
    channels_included: List[str] = Field(default_factory=list, description="Channels summarized")
    
    # AI processing
    generated_by: str = Field("ai_summarizer", max_length=50, description="Who generated")
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence")

    @validator('summary_type')
    def validate_summary_type(cls, v):
        valid_types = ['daily', 'weekly', 'full_history']
        if v not in valid_types:
            raise ValueError(f'Summary type must be one of: {valid_types}')
        return v


class ConversationSummary(ConversationSummaryBase):
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True


# =====================================================
# CRM SYNC LOG MODELS
# =====================================================

class CRMSyncLogBase(BaseModel):
    entity_type: str = Field(..., max_length=50, description="Type of entity synced")
    entity_id: UUID = Field(..., description="ID of synced entity")
    
    crm_type: str = Field(..., max_length=50, description="CRM system type")
    crm_entity_id: Optional[str] = Field(None, max_length=255, description="CRM entity ID")
    
    sync_operation: str = Field(..., max_length=50, description="Sync operation")
    sync_status: str = Field(..., max_length=50, description="Sync status")
    
    sync_data: Optional[Dict[str, Any]] = Field(None, description="Synced data")
    error_details: Optional[str] = Field(None, description="Error details")

    @validator('entity_type')
    def validate_entity_type(cls, v):
        valid_types = ['customer', 'conversation', 'appointment', 'message']
        if v not in valid_types:
            raise ValueError(f'Entity type must be one of: {valid_types}')
        return v

    @validator('sync_operation')
    def validate_sync_operation(cls, v):
        valid_operations = ['create', 'update', 'delete', 'fetch']
        if v not in valid_operations:
            raise ValueError(f'Sync operation must be one of: {valid_operations}')
        return v

    @validator('sync_status')
    def validate_sync_status(cls, v):
        valid_statuses = ['success', 'error', 'partial']
        if v not in valid_statuses:
            raise ValueError(f'Sync status must be one of: {valid_statuses}')
        return v


class CRMSyncLog(CRMSyncLogBase):
    id: UUID = Field(default_factory=uuid4)
    attempted_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = Field(None, description="When sync completed")

    class Config:
        from_attributes = True


# =====================================================
# REQUEST/RESPONSE MODELS FOR API
# =====================================================

# Customer models
class CustomerCreate(CustomerBase):
    pass

class CustomerUpdate(BaseModel):
    industry_key: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    preferred_language: Optional[str] = Field(None, max_length=5)
    detected_languages: Optional[List[str]] = None
    cultural_context: Optional[Dict[str, Any]] = None
    primary_crm_type: Optional[str] = Field(None, max_length=50)
    crm_contacts: Optional[Dict[str, str]] = None
    lifecycle_stage: Optional[str] = Field(None, max_length=50)
    lead_source: Optional[str] = Field(None, max_length=100)
    metadata: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    quality_score: Optional[int] = Field(None, ge=1, le=10)
    lifetime_value: Optional[float] = Field(None, ge=0.0)
    crm_sync_status: Optional[str] = Field(None, max_length=50)

# Conversation models
class ConversationCreate(ConversationBase):
    pass

class ConversationUpdate(BaseModel):
    session_id: Optional[UUID] = None
    channel: Optional[str] = Field(None, max_length=50)
    external_conversation_id: Optional[str] = Field(None, max_length=255)
    conversation_language: Optional[str] = Field(None, max_length=5)
    language_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    cultural_adaptations: Optional[List[str]] = None
    current_phase: Optional[str] = Field(None, max_length=50)
    current_agent: Optional[str] = Field(None, max_length=50)
    agent_flow_path: Optional[List[str]] = None
    urgency_level: Optional[str] = Field(None, max_length=20)
    urgency_detected_at: Optional[datetime] = None
    urgency_keywords_matched: Optional[List[str]] = None
    context: Optional[Dict[str, Any]] = None
    outcome: Optional[str] = Field(None, max_length=50)
    outcome_value: Optional[float] = Field(None, ge=0.0)
    disposition: Optional[str] = Field(None, max_length=100)
    transcript: Optional[str] = None
    summary: Optional[str] = None
    vapi_call_id: Optional[str] = Field(None, max_length=255)
    ghl_conversation_id: Optional[str] = Field(None, max_length=255)
    ended_at: Optional[datetime] = None
    requires_review: Optional[bool] = None
    review_notes: Optional[str] = None

# Message models
class MessageCreate(MessageBase):
    pass

# Appointment models
class AppointmentCreate(AppointmentBase):
    pass

class AppointmentUpdate(BaseModel):
    conversation_id: Optional[UUID] = None
    crm_appointment_id: Optional[str] = Field(None, max_length=255)
    crm_type: Optional[str] = Field(None, max_length=50)
    appointment_type: Optional[str] = Field(None, max_length=50)
    service_type: Optional[str] = Field(None, max_length=100)
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(None, ge=15, le=480)
    assigned_to: Optional[str] = Field(None, max_length=255)
    assigned_metadata: Optional[Dict[str, Any]] = None
    status: Optional[str] = Field(None, max_length=50)
    estimated_value: Optional[float] = Field(None, ge=0.0)
    actual_value: Optional[float] = Field(None, ge=0.0)
    notes: Optional[str] = None
    special_instructions: Optional[str] = None

# Summary models
class ConversationSummaryCreate(ConversationSummaryBase):
    pass

# CRM sync models
class CRMSyncLogCreate(CRMSyncLogBase):
    pass

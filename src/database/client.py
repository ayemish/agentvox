"""
Supabase database client implementation.
Handles connection, queries, and database operations.
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from supabase import Client, create_client
from supabase.client import ClientOptions

from ..core.config import get_settings
from .models import (
    AgentInteraction,
    AgentInteractionCreate,
    AgentMetric,
    AgentMetricBase,
    AgentWorkflow,
    Appointment,
    AppointmentCreate,
    AppointmentUpdate,
    ConversationState,
    ConversationStateCreate,
    ConversationStateUpdate,
    Customer,
    CustomerCreate,
    CustomerUpdate,
    VoiceTranscript,
    VoiceTranscriptBase,
)

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Base database exception"""
    pass


class SupabaseClient:
    """Async Supabase client wrapper for database operations"""
    
    def __init__(self):
        self.settings = get_settings()
        self.client: Optional[Client] = None
        self._connection_pool = None
    
    async def connect(self) -> None:
        """Initialize Supabase client connection"""
        # Skip database connection for MVP if credentials not provided
        if not self.settings.supabase_url or not self.settings.supabase_service_key:
            logger.info("Supabase credentials not configured, skipping database connection for MVP")
            return
            
        try:
            self.client = create_client(
                supabase_url=self.settings.supabase_url,
                supabase_key=self.settings.supabase_service_key,
                options=ClientOptions(
                    postgrest_client_timeout=30,
                    storage_client_timeout=30,
                )
            )
            logger.info("Connected to Supabase successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Supabase: {e}")
            raise DatabaseError(f"Database connection failed: {e}")
    
    async def disconnect(self) -> None:
        """Clean up database connections"""
        if self.client:
            # Supabase client doesn't require explicit disconnect
            self.client = None
            logger.info("Disconnected from Supabase")
    
    @asynccontextmanager
    async def get_client(self):
        """Context manager for database operations"""
        if not self.client:
            await self.connect()
        try:
            yield self.client
        except Exception as e:
            logger.error(f"Database operation failed: {e}")
            raise DatabaseError(f"Database operation failed: {e}")
    
    # Customer operations
    async def create_customer(self, customer_data: CustomerCreate) -> Customer:
        """Create a new customer"""
        async with self.get_client() as client:
            result = client.table("customers").insert(customer_data.dict()).execute()
            if not result.data:
                raise DatabaseError("Failed to create customer")
            return Customer(**result.data[0])
    
    async def get_customer(self, customer_id: UUID) -> Optional[Customer]:
        """Get customer by ID"""
        async with self.get_client() as client:
            result = client.table("customers").select("*").eq("id", str(customer_id)).execute()
            if not result.data:
                return None
            return Customer(**result.data[0])
    
    async def get_customer_by_phone(self, phone: str) -> Optional[Customer]:
        """Get customer by phone number"""
        async with self.get_client() as client:
            result = client.table("customers").select("*").eq("phone", phone).execute()
            if not result.data:
                return None
            return Customer(**result.data[0])
    
    async def update_customer(self, customer_id: UUID, customer_data: CustomerUpdate) -> Optional[Customer]:
        """Update customer information"""
        async with self.get_client() as client:
            update_dict = {k: v for k, v in customer_data.dict().items() if v is not None}
            if not update_dict:
                return await self.get_customer(customer_id)
            
            result = (
                client.table("customers")
                .update(update_dict)
                .eq("id", str(customer_id))
                .execute()
            )
            if not result.data:
                return None
            return Customer(**result.data[0])
    
    async def list_customers(self, limit: int = 100, offset: int = 0) -> List[Customer]:
        """List customers with pagination"""
        async with self.get_client() as client:
            result = (
                client.table("customers")
                .select("*")
                .order("created_at", desc=True)
                .range(offset, offset + limit - 1)
                .execute()
            )
            return [Customer(**row) for row in result.data]
    
    # Agent interaction operations
    async def create_interaction(self, interaction_data: AgentInteractionCreate) -> AgentInteraction:
        """Create agent interaction record"""
        async with self.get_client() as client:
            data_dict = interaction_data.dict()
            data_dict["customer_id"] = str(data_dict["customer_id"])
            
            result = client.table("agent_interactions").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create interaction")
            return AgentInteraction(**result.data[0])
    
    async def get_customer_interactions(
        self, 
        customer_id: UUID, 
        limit: int = 50
    ) -> List[AgentInteraction]:
        """Get interactions for a customer"""
        async with self.get_client() as client:
            result = (
                client.table("agent_interactions")
                .select("*")
                .eq("customer_id", str(customer_id))
                .order("created_at", desc=True)
                .limit(limit)
                .execute()
            )
            return [AgentInteraction(**row) for row in result.data]
    
    # Conversation state operations
    async def get_conversation_state(
        self, 
        customer_id: UUID, 
        channel: str
    ) -> Optional[ConversationState]:
        """Get conversation state for customer and channel"""
        async with self.get_client() as client:
            result = (
                client.table("conversation_states")
                .select("*")
                .eq("customer_id", str(customer_id))
                .eq("channel", channel)
                .execute()
            )
            if not result.data:
                return None
            return ConversationState(**result.data[0])
    
    async def upsert_conversation_state(
        self, 
        state_data: ConversationStateCreate
    ) -> ConversationState:
        """Create or update conversation state"""
        async with self.get_client() as client:
            data_dict = state_data.dict()
            data_dict["customer_id"] = str(data_dict["customer_id"])
            
            result = (
                client.table("conversation_states")
                .upsert(data_dict, on_conflict="customer_id,channel")
                .execute()
            )
            if not result.data:
                raise DatabaseError("Failed to upsert conversation state")
            return ConversationState(**result.data[0])
    
    async def update_conversation_state(
        self,
        customer_id: UUID,
        channel: str,
        update_data: ConversationStateUpdate
    ) -> Optional[ConversationState]:
        """Update conversation state"""
        async with self.get_client() as client:
            update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
            if not update_dict:
                return await self.get_conversation_state(customer_id, channel)
            
            result = (
                client.table("conversation_states")
                .update(update_dict)
                .eq("customer_id", str(customer_id))
                .eq("channel", channel)
                .execute()
            )
            if not result.data:
                return None
            return ConversationState(**result.data[0])
    
    # Agent workflow operations
    async def get_workflow_by_trigger(self, trigger_type: str) -> List[AgentWorkflow]:
        """Get active workflows by trigger type"""
        async with self.get_client() as client:
            result = (
                client.table("agent_workflows")
                .select("*")
                .eq("trigger_type", trigger_type)
                .eq("active", True)
                .execute()
            )
            return [AgentWorkflow(**row) for row in result.data]
    
    # Agent metrics operations
    async def record_agent_metric(self, metric_data: AgentMetricBase) -> AgentMetric:
        """Record agent performance metric"""
        async with self.get_client() as client:
            result = client.table("agent_metrics").insert(metric_data.dict()).execute()
            if not result.data:
                raise DatabaseError("Failed to record metric")
            return AgentMetric(**result.data[0])
    
    async def get_agent_metrics(
        self,
        agent_type: str,
        metric_name: Optional[str] = None,
        hours_back: int = 24
    ) -> List[AgentMetric]:
        """Get agent metrics within time window"""
        async with self.get_client() as client:
            query = (
                client.table("agent_metrics")
                .select("*")
                .eq("agent_type", agent_type)
                .gte("timestamp", f"now() - interval '{hours_back} hours'")
                .order("timestamp", desc=True)
            )
            
            if metric_name:
                query = query.eq("metric_name", metric_name)
            
            result = query.execute()
            return [AgentMetric(**row) for row in result.data]
    
    # Appointment operations
    async def create_appointment(self, appointment_data: AppointmentCreate) -> Appointment:
        """Create new appointment"""
        async with self.get_client() as client:
            data_dict = appointment_data.dict()
            data_dict["customer_id"] = str(data_dict["customer_id"])
            data_dict["scheduled_at"] = data_dict["scheduled_at"].isoformat()
            
            result = client.table("appointments").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create appointment")
            return Appointment(**result.data[0])
    
    async def update_appointment(
        self, 
        appointment_id: UUID, 
        appointment_data: AppointmentUpdate
    ) -> Optional[Appointment]:
        """Update appointment"""
        async with self.get_client() as client:
            update_dict = {k: v for k, v in appointment_data.dict().items() if v is not None}
            if "scheduled_at" in update_dict and update_dict["scheduled_at"]:
                update_dict["scheduled_at"] = update_dict["scheduled_at"].isoformat()
            
            result = (
                client.table("appointments")
                .update(update_dict)
                .eq("id", str(appointment_id))
                .execute()
            )
            if not result.data:
                return None
            return Appointment(**result.data[0])
    
    async def get_customer_appointments(
        self, 
        customer_id: UUID, 
        status: Optional[str] = None
    ) -> List[Appointment]:
        """Get appointments for customer"""
        async with self.get_client() as client:
            query = (
                client.table("appointments")
                .select("*")
                .eq("customer_id", str(customer_id))
                .order("scheduled_at", desc=True)
            )
            
            if status:
                query = query.eq("status", status)
            
            result = query.execute()
            return [Appointment(**row) for row in result.data]
    
    # Voice transcript operations
    async def create_voice_transcript(self, transcript_data: VoiceTranscriptBase) -> VoiceTranscript:
        """Create voice transcript record"""
        async with self.get_client() as client:
            data_dict = transcript_data.dict()
            data_dict["customer_id"] = str(data_dict["customer_id"])
            data_dict["interaction_id"] = str(data_dict["interaction_id"])
            
            result = client.table("voice_transcripts").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create voice transcript")
            return VoiceTranscript(**result.data[0])


# Global database instance
_db_client: Optional[SupabaseClient] = None


async def get_database() -> SupabaseClient:
    """Get database client instance"""
    global _db_client
    if _db_client is None:
        _db_client = SupabaseClient()
        await _db_client.connect()
    return _db_client


async def close_database() -> None:
    """Close database connection"""
    global _db_client
    if _db_client:
        await _db_client.disconnect()
        _db_client = None
"""
MVP Supabase database client for Universal Voice Agent Platform.
Handles multi-industry, multi-channel conversation management.
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

from supabase import Client, create_client
from supabase.client import ClientOptions

from ..core.config import get_settings
from .models_mvp import (
    # Industry models
    IndustryConfig,
    # Customer models
    Customer, CustomerCreate, CustomerUpdate,
    # Conversation models
    Conversation, ConversationCreate, ConversationUpdate,
    # Message models
    Message, MessageCreate,
    # Appointment models
    Appointment, AppointmentCreate, AppointmentUpdate,
    # Summary models
    ConversationSummary, ConversationSummaryCreate,
    # CRM sync models
    CRMSyncLog, CRMSyncLogCreate,
    # Agent models
    AgentMetric, AgentMetricBase, AgentInteraction, AgentInteractionCreate,
)

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Base database exception"""
    pass


class MVPDatabaseClient:
    """
    MVP Supabase client for Universal Voice Agent Platform.
    Supports multi-industry, multi-channel conversation management.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self.client: Optional[Client] = None
        self._connection_pool = None
    
    async def connect(self) -> None:
        """Initialize Supabase client connection"""
        if not self.settings.supabase_url or not self.settings.supabase_service_key:
            logger.warning("Supabase credentials not configured, database operations will be mocked")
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
            logger.info("Connected to Supabase MVP database successfully")
        except Exception as e:
            logger.error(f"Failed to connect to Supabase: {e}")
            raise DatabaseError(f"Database connection failed: {e}")
    
    async def disconnect(self) -> None:
        """Clean up database connections"""
        if self.client:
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

    # =====================================================
    # INDUSTRY CONFIGURATION OPERATIONS
    # =====================================================
    
    async def get_industry_config(self, industry_key: str) -> Optional[IndustryConfig]:
        """Get industry configuration by key"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            result = client.table("industry_configs").select("*").eq("industry_key", industry_key).execute()
            if not result.data:
                return None
            return IndustryConfig(**result.data[0])
    
    async def list_industry_configs(self, active_only: bool = True) -> List[IndustryConfig]:
        """List all industry configurations"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            query = client.table("industry_configs").select("*")
            if active_only:
                query = query.eq("active", True)
            result = query.execute()
            return [IndustryConfig(**row) for row in result.data]

    # =====================================================
    # CUSTOMER OPERATIONS
    # =====================================================
    
    async def create_customer(self, customer_data: CustomerCreate) -> Customer:
        """Create a new customer"""
        if not self.client:
            # Mock for testing
            return Customer(**customer_data.dict(), id=UUID("00000000-0000-0000-0000-000000000000"))
            
        async with self.get_client() as client:
            result = client.table("customers").insert(customer_data.dict()).execute()
            if not result.data:
                raise DatabaseError("Failed to create customer")
            return Customer(**result.data[0])
    
    async def get_customer(self, customer_id: UUID) -> Optional[Customer]:
        """Get customer by ID"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            result = client.table("customers").select("*").eq("id", str(customer_id)).execute()
            if not result.data:
                return None
            return Customer(**result.data[0])
    
    async def get_customer_by_phone(self, industry_key: str, phone: str) -> Optional[Customer]:
        """Get customer by phone number within industry"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            result = (
                client.table("customers")
                .select("*")
                .eq("industry_key", industry_key)
                .eq("phone", phone)
                .execute()
            )
            if not result.data:
                return None
            return Customer(**result.data[0])
    
    async def update_customer(self, customer_id: UUID, customer_data: CustomerUpdate) -> Optional[Customer]:
        """Update customer information"""
        if not self.client:
            return None
            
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
    
    async def list_customers(
        self, 
        industry_key: Optional[str] = None,
        limit: int = 100, 
        offset: int = 0
    ) -> List[Customer]:
        """List customers with optional industry filter"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            query = client.table("customers").select("*")
            if industry_key:
                query = query.eq("industry_key", industry_key)
            
            result = (
                query
                .order("created_at", desc=True)
                .range(offset, offset + limit - 1)
                .execute()
            )
            return [Customer(**row) for row in result.data]

    # =====================================================
    # CONVERSATION OPERATIONS
    # =====================================================
    
    async def create_conversation(self, conversation_data: ConversationCreate) -> Conversation:
        """Create a new conversation"""
        if not self.client:
            # Mock for testing
            return Conversation(**conversation_data.model_dump(), id=UUID("00000000-0000-0000-0000-000000000001"))
            
        async with self.get_client() as client:
            data_dict = conversation_data.model_dump()
            data_dict["customer_id"] = str(data_dict["customer_id"])
            data_dict["session_id"] = str(data_dict["session_id"])
            
            result = client.table("conversations").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create conversation")
            return Conversation(**result.data[0])
    
    async def get_conversation(self, conversation_id: UUID) -> Optional[Conversation]:
        """Get conversation by ID"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            result = client.table("conversations").select("*").eq("id", str(conversation_id)).execute()
            if not result.data:
                return None
            return Conversation(**result.data[0])
    
    async def get_conversation_by_external_id(self, external_conversation_id: str) -> Optional[Conversation]:
        """Get conversation by external conversation ID (e.g., GHL conversation ID)"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            result = client.table("conversations").select("*").eq("external_conversation_id", external_conversation_id).execute()
            if not result.data:
                return None
            return Conversation(**result.data[0])
    
    async def get_conversation_by_customer_channel(self, customer_id: str, channel: str) -> Optional[Conversation]:
        """Get conversation by customer ID and channel (groups all messages from same contact/channel)"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            result = (
                client.table("conversations")
                .select("*")
                .eq("customer_id", customer_id)
                .eq("channel", channel)
                .order("started_at", desc=True)
                .limit(1)
                .execute()
            )
            if not result.data:
                return None
            return Conversation(**result.data[0])
    
    async def update_conversation(
        self, 
        conversation_id: UUID, 
        conversation_data: ConversationUpdate
    ) -> Optional[Conversation]:
        """Update conversation information"""
        if not self.client:
            return None
            
        async with self.get_client() as client:
            update_dict = {k: v for k, v in conversation_data.dict().items() if v is not None}
            if not update_dict:
                return await self.get_conversation(conversation_id)
            
            # Convert UUID fields to strings
            if "session_id" in update_dict and update_dict["session_id"]:
                update_dict["session_id"] = str(update_dict["session_id"])
            
            # Convert datetime fields to ISO format
            datetime_fields = ["ended_at", "urgency_detected_at"]
            for field in datetime_fields:
                if field in update_dict and update_dict[field]:
                    update_dict[field] = update_dict[field].isoformat()
            
            result = (
                client.table("conversations")
                .update(update_dict)
                .eq("id", str(conversation_id))
                .execute()
            )
            if not result.data:
                return None
            return Conversation(**result.data[0])
    
    async def get_customer_conversations(
        self, 
        customer_id: UUID, 
        channel: Optional[str] = None,
        limit: int = 50
    ) -> List[Conversation]:
        """Get conversations for a customer"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            query = (
                client.table("conversations")
                .select("*")
                .eq("customer_id", str(customer_id))
            )
            
            if channel:
                query = query.eq("channel", channel)
            
            result = (
                query
                .order("last_activity", desc=True)
                .limit(limit)
                .execute()
            )
            return [Conversation(**row) for row in result.data]
    
    async def get_active_conversations_by_session(self, session_id: UUID) -> List[Conversation]:
        """Get all conversations in a session"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            result = (
                client.table("conversations")
                .select("*")
                .eq("session_id", str(session_id))
                .is_("ended_at", "null")
                .order("last_activity", desc=True)
                .execute()
            )
            return [Conversation(**row) for row in result.data]

    # =====================================================
    # MESSAGE OPERATIONS
    # =====================================================
    
    async def create_message(self, message_data: Union[MessageCreate, Dict[str, Any]]) -> Message:
        """Create a new message"""
        if not self.client:
            # Mock for testing
            if isinstance(message_data, dict):
                return Message(**message_data, id=UUID("00000000-0000-0000-0000-000000000002"))
            return Message(**message_data.dict(), id=UUID("00000000-0000-0000-0000-000000000002"))
            
        async with self.get_client() as client:
            if isinstance(message_data, dict):
                data_dict = message_data
            else:
                data_dict = message_data.dict()
            data_dict["conversation_id"] = str(data_dict["conversation_id"]) if data_dict["conversation_id"] else None
            
            result = client.table("messages").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create message")
            return Message(**result.data[0])
    
    async def get_conversation_messages(
        self, 
        conversation_id: UUID, 
        limit: int = 100
    ) -> List[Message]:
        """Get messages for a conversation"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            result = (
                client.table("messages")
                .select("*")
                .eq("conversation_id", str(conversation_id))
                .order("created_at", desc=False)
                .limit(limit)
                .execute()
            )
            return [Message(**row) for row in result.data]

    # =====================================================
    # APPOINTMENT OPERATIONS
    # =====================================================
    
    async def create_appointment(self, appointment_data: AppointmentCreate) -> Appointment:
        """Create new appointment"""
        if not self.client:
            # Mock for testing
            return Appointment(**appointment_data.dict(), id=UUID("00000000-0000-0000-0000-000000000003"))
            
        async with self.get_client() as client:
            # Handle both dict and Pydantic models
            if hasattr(appointment_data, 'model_dump'):
                data_dict = appointment_data.model_dump()
            elif hasattr(appointment_data, 'dict'):
                data_dict = appointment_data.dict()
            else:
                data_dict = appointment_data
            data_dict["customer_id"] = str(data_dict["customer_id"])
            if data_dict.get("conversation_id"):
                data_dict["conversation_id"] = str(data_dict["conversation_id"])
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
        if not self.client:
            return None
            
        async with self.get_client() as client:
            update_dict = {k: v for k, v in appointment_data.dict().items() if v is not None}
            if "scheduled_at" in update_dict and update_dict["scheduled_at"]:
                update_dict["scheduled_at"] = update_dict["scheduled_at"].isoformat()
            if "conversation_id" in update_dict and update_dict["conversation_id"]:
                update_dict["conversation_id"] = str(update_dict["conversation_id"])
            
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
        if not self.client:
            return []
            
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

    # =====================================================
    # CONVERSATION SUMMARY OPERATIONS
    # =====================================================
    
    async def create_conversation_summary(
        self, 
        summary_data: ConversationSummaryCreate
    ) -> ConversationSummary:
        """Create conversation summary"""
        if not self.client:
            # Mock for testing
            return ConversationSummary(**summary_data.dict(), id=UUID("00000000-0000-0000-0000-000000000004"))
            
        async with self.get_client() as client:
            data_dict = summary_data.dict()
            data_dict["customer_id"] = str(data_dict["customer_id"])
            data_dict["date_range_start"] = data_dict["date_range_start"].isoformat()
            data_dict["date_range_end"] = data_dict["date_range_end"].isoformat()
            
            result = client.table("conversation_summaries").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create conversation summary")
            return ConversationSummary(**result.data[0])
    
    async def get_customer_summaries(
        self, 
        customer_id: UUID, 
        summary_type: Optional[str] = None
    ) -> List[ConversationSummary]:
        """Get conversation summaries for customer"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            query = (
                client.table("conversation_summaries")
                .select("*")
                .eq("customer_id", str(customer_id))
            )
            
            if summary_type:
                query = query.eq("summary_type", summary_type)
            
            result = query.order("created_at", desc=True).execute()
            return [ConversationSummary(**row) for row in result.data]

    # =====================================================
    # CRM SYNC OPERATIONS
    # =====================================================
    
    async def create_crm_sync_log(self, sync_data: CRMSyncLogCreate) -> CRMSyncLog:
        """Create CRM sync log entry"""
        if not self.client:
            # Mock for testing
            return CRMSyncLog(**sync_data.dict(), id=UUID("00000000-0000-0000-0000-000000000005"))
            
        async with self.get_client() as client:
            data_dict = sync_data.dict()
            data_dict["entity_id"] = str(data_dict["entity_id"])
            
            result = client.table("crm_sync_log").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to create CRM sync log")
            return CRMSyncLog(**result.data[0])
    
    async def get_sync_logs(
        self, 
        entity_type: Optional[str] = None,
        crm_type: Optional[str] = None,
        sync_status: Optional[str] = None,
        limit: int = 100
    ) -> List[CRMSyncLog]:
        """Get CRM sync logs with filters"""
        if not self.client:
            return []
            
        async with self.get_client() as client:
            query = client.table("crm_sync_log").select("*")
            
            if entity_type:
                query = query.eq("entity_type", entity_type)
            if crm_type:
                query = query.eq("crm_type", crm_type)
            if sync_status:
                query = query.eq("sync_status", sync_status)
            
            result = (
                query
                .order("attempted_at", desc=True)
                .limit(limit)
                .execute()
            )
            return [CRMSyncLog(**row) for row in result.data]

    # =====================================================
    # AGENT PERFORMANCE OPERATIONS
    # =====================================================
    
    async def record_agent_metric(self, metric_data: Union[AgentMetricBase, Dict[str, Any]]) -> AgentMetric:
        """Record agent performance metric"""
        if not self.client:
            # Mock for testing
            if isinstance(metric_data, dict):
                return AgentMetric(**metric_data, id=UUID("00000000-0000-0000-0000-000000000006"))
            return AgentMetric(**metric_data.dict(), id=UUID("00000000-0000-0000-0000-000000000006"))
            
        async with self.get_client() as client:
            if isinstance(metric_data, dict):
                data_dict = metric_data
            else:
                data_dict = metric_data.dict()
            
            result = client.table("agent_metrics").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to record agent metric")
            return AgentMetric(**result.data[0])
    
    async def record_agent_interaction(self, interaction_data: Union[AgentInteractionCreate, Dict[str, Any]]) -> AgentInteraction:
        """Record agent interaction"""
        if not self.client:
            # Mock for testing
            if isinstance(interaction_data, dict):
                return AgentInteraction(**interaction_data, id=UUID("00000000-0000-0000-0000-000000000007"))
            return AgentInteraction(**interaction_data.dict(), id=UUID("00000000-0000-0000-0000-000000000007"))
            
        async with self.get_client() as client:
            if isinstance(interaction_data, dict):
                data_dict = interaction_data
            else:
                data_dict = interaction_data.dict()
            
            result = client.table("agent_interactions").insert(data_dict).execute()
            if not result.data:
                raise DatabaseError("Failed to record agent interaction")
            return AgentInteraction(**result.data[0])

    # =====================================================
    # HELPER FUNCTIONS
    # =====================================================
    
    async def get_customer_context(self, customer_id: UUID, limit: int = 50) -> Optional[Dict[str, Any]]:
        """
        Get complete customer context for AI agents.
        Uses the get_customer_context function from the database.
        """
        if not self.client:
            return None
            
        try:
            async with self.get_client() as client:
                # Call the database function directly
                result = client.rpc("get_customer_context", {
                    "p_customer_id": str(customer_id),
                    "p_limit": limit
                }).execute()
                
                if result.data:
                    return result.data[0] if isinstance(result.data, list) else result.data
                return None
        except Exception as e:
            logger.error(f"Failed to get customer context: {e}")
            # Fallback: manually build context
            return await self._build_customer_context_fallback(customer_id, limit)
    
    async def _build_customer_context_fallback(self, customer_id: UUID, limit: int) -> Optional[Dict[str, Any]]:
        """Fallback method to build customer context manually"""
        try:
            customer = await self.get_customer(customer_id)
            if not customer:
                return None
            
            conversations = await self.get_customer_conversations(customer_id, limit=limit)
            summaries = await self.get_customer_summaries(customer_id)
            latest_summary = summaries[0] if summaries else None
            
            return {
                "customer": customer.dict(),
                "recent_conversations": [conv.dict() for conv in conversations],
                "latest_summary": latest_summary.dict() if latest_summary else None,
                "context_generated_at": "now()"
            }
        except Exception as e:
            logger.error(f"Failed to build customer context fallback: {e}")
            return None


# Global database instance
_mvp_db_client: Optional[MVPDatabaseClient] = None


async def get_mvp_database() -> MVPDatabaseClient:
    """Get MVP database client instance"""
    global _mvp_db_client
    if _mvp_db_client is None:
        _mvp_db_client = MVPDatabaseClient()
        await _mvp_db_client.connect()
    return _mvp_db_client


async def close_mvp_database() -> None:
    """Close MVP database connection"""
    global _mvp_db_client
    if _mvp_db_client:
        await _mvp_db_client.disconnect()
        _mvp_db_client = None

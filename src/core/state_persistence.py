"""
State persistence service that integrates LangGraph agent state with Supabase.

This service ensures conversation state, messages, and context are properly 
saved to Supabase while maintaining the lightweight in-memory state flow
that LangGraph agents use during request processing.
"""
import asyncio
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
from uuid import UUID, uuid4

from .agent_state import AgentState, ContactData, AppointmentData, create_contact_data_from_crm_response
from ..database.client_mvp import get_mvp_database
from ..database.models_mvp import (
    Customer, CustomerCreate, CustomerUpdate,
    Conversation, ConversationCreate, ConversationUpdate,  
    Message, MessageCreate,
    Appointment, AppointmentCreate, AppointmentUpdate,
    ConversationSummary, ConversationSummaryCreate
)

logger = logging.getLogger(__name__)


class StatePersistenceService:
    """Service for persisting LangGraph agent state to Supabase"""
    
    def __init__(self):
        self.db = None
    
    async def _get_db(self):
        """Get database client"""
        if not self.db:
            self.db = await get_mvp_database()
        return self.db
    
    async def save_conversation_state(
        self,
        state: AgentState,
        save_messages: bool = True,
        save_customer_updates: bool = True
    ) -> Optional[Dict[str, Any]]:
        """
        Save the complete conversation state to Supabase.
        
        Args:
            state: Current agent state
            save_messages: Whether to save individual messages
            save_customer_updates: Whether to save customer info updates
            
        Returns:
            Dict with saved entity IDs and metadata
        """
        try:
            db = await self._get_db()
            saved_entities = {}
            
            # 1. Ensure customer exists and is up to date
            customer_id = await self._ensure_customer_exists(state, save_customer_updates)
            if customer_id:
                saved_entities["customer_id"] = customer_id
            
            # 2. Create or update conversation
            conversation_id = await self._save_conversation(state, customer_id)
            if conversation_id:
                saved_entities["conversation_id"] = conversation_id
            
            # 3. Save messages if requested
            if save_messages and conversation_id:
                message_ids = await self._save_messages(state, conversation_id)
                saved_entities["message_ids"] = message_ids
            
            # 4. Save/update appointments if present
            appointment_ids = await self._save_appointments(state, customer_id, conversation_id)
            if appointment_ids:
                saved_entities["appointment_ids"] = appointment_ids
            
            # 5. Create conversation summary if conversation is complete
            if state.get("conversation_ended", False):
                summary_id = await self._save_conversation_summary(state, customer_id, conversation_id)
                if summary_id:
                    saved_entities["summary_id"] = summary_id
            
            logger.info(f"Saved conversation state: {saved_entities}")
            return saved_entities
            
        except Exception as e:
            logger.error(f"Failed to save conversation state: {e}")
            return None
    
    async def _ensure_customer_exists(
        self, 
        state: AgentState, 
        save_updates: bool = True
    ) -> Optional[UUID]:
        """Ensure customer exists in Supabase, create or update as needed"""
        try:
            db = await self._get_db()
            contact_data = state.get("contact_data")
            customer_id = state.get("customer_id")
            
            if not contact_data:
                logger.warning("No contact data available to save customer")
                return None
            
            # Try to find existing customer by phone or CRM ID
            existing_customer = None
            if contact_data.phone:
                industry_key = state.get("industry_name", "plumbing")
                existing_customer = await db.get_customer_by_phone(industry_key, contact_data.phone)
            
            if existing_customer:
                # Update existing customer if we have new data and updates are enabled
                if save_updates:
                    update_data = CustomerUpdate(
                        first_name=contact_data.first_name,
                        last_name=contact_data.last_name,
                        email=contact_data.email,
                        phone=contact_data.phone,
                        address1=contact_data.address1,
                        city=contact_data.city,
                        state=contact_data.state,
                        postal_code=contact_data.postal_code,
                        country=contact_data.country,
                        tags=contact_data.tags,
                        external_crm_id=customer_id,
                        last_contact_at=datetime.utcnow()
                    )
                    
                    updated_customer = await db.update_customer(existing_customer.id, update_data)
                    return updated_customer.id if updated_customer else existing_customer.id
                else:
                    return existing_customer.id
            else:
                # Create new customer
                customer_data = CustomerCreate(
                    industry_key=state.get("industry_name", "plumbing"),
                    external_crm_id=customer_id,
                    first_name=contact_data.first_name,
                    last_name=contact_data.last_name,
                    email=contact_data.email,
                    phone=contact_data.phone,
                    address1=contact_data.address1,
                    city=contact_data.city,
                    state=contact_data.state,
                    postal_code=contact_data.postal_code,
                    country=contact_data.country,
                    tags=contact_data.tags or [],
                    first_contact_at=datetime.utcnow(),
                    last_contact_at=datetime.utcnow(),
                    contact_source=state.get("channel", "unknown")
                )
                
                new_customer = await db.create_customer(customer_data)
                return new_customer.id
                
        except Exception as e:
            logger.error(f"Failed to ensure customer exists: {e}")
            return None
    
    async def _save_conversation(
        self,
        state: AgentState,
        customer_id: Optional[UUID]
    ) -> Optional[UUID]:
        """Save or update conversation in Supabase"""
        try:
            if not customer_id:
                return None
                
            db = await self._get_db()
            channel = state.get("channel", "unknown")
            
            # Look for existing conversation by external ID or customer/channel
            existing_conversation = None
            external_conversation_id = state.get("webhook_data", {}).get("conversation", {}).get("id")
            
            if external_conversation_id:
                existing_conversation = await db.get_conversation_by_external_id(external_conversation_id)
            
            if not existing_conversation:
                # Try to find by customer and channel (group messages from same contact/channel)
                existing_conversation = await db.get_conversation_by_customer_channel(
                    str(customer_id), channel
                )
            
            if existing_conversation:
                # Update existing conversation
                update_data = ConversationUpdate(
                    last_activity=datetime.utcnow(),
                    message_count=(existing_conversation.message_count or 0) + 1,
                    current_status=self._determine_conversation_status(state),
                    priority_level=state.get("priority_level", 2),
                    urgency_detected=state.get("priority_level", 0) >= 4,
                    sentiment_overall=state.get("sentiment", "neutral"),
                    ai_confidence_score=state.get("confidence", 0.8),
                    metadata={
                        **existing_conversation.metadata,
                        "last_message": state.get("current_message", ""),
                        "agents_involved": state.get("agents_involved", []),
                        "last_state_update": datetime.utcnow().isoformat()
                    }
                )
                
                if state.get("conversation_ended", False):
                    update_data.ended_at = datetime.utcnow()
                    update_data.current_status = "completed"
                
                updated_conversation = await db.update_conversation(existing_conversation.id, update_data)
                return updated_conversation.id if updated_conversation else existing_conversation.id
            else:
                # Create new conversation
                conversation_data = ConversationCreate(
                    customer_id=str(customer_id),
                    session_id=uuid4(),  # Create new session ID
                    channel=channel,
                    external_conversation_id=external_conversation_id,
                    started_at=datetime.utcnow(),
                    last_activity=datetime.utcnow(),
                    current_status=self._determine_conversation_status(state),
                    message_count=1,
                    priority_level=state.get("priority_level", 2),
                    urgency_detected=state.get("priority_level", 0) >= 4,
                    sentiment_overall=state.get("sentiment", "neutral"),
                    ai_confidence_score=state.get("confidence", 0.8),
                    industry_context=state.get("industry_name", "plumbing"),
                    metadata={
                        "first_message": state.get("current_message", ""),
                        "agents_involved": state.get("agents_involved", []),
                        "request_id": state.get("request_id"),
                        "webhook_data": state.get("webhook_data", {}),
                        "created_by": "langraph_agents"
                    }
                )
                
                new_conversation = await db.create_conversation(conversation_data)
                return new_conversation.id
                
        except Exception as e:
            logger.error(f"Failed to save conversation: {e}")
            return None
    
    def _determine_conversation_status(self, state: AgentState) -> str:
        """Determine conversation status from agent state"""
        if state.get("conversation_ended", False):
            return "completed"
        elif state.get("requires_human_handoff", False):
            return "escalated"
        elif state.get("priority_level", 0) >= 5:
            return "urgent"
        elif state.get("errors", []):
            return "error" 
        else:
            return "active"
    
    async def _save_messages(
        self,
        state: AgentState,
        conversation_id: UUID
    ) -> List[UUID]:
        """Save messages from the conversation"""
        try:
            db = await self._get_db()
            message_ids = []
            
            current_message = state.get("current_message", "")
            response_message = state.get("response_message", "")
            
            # Save customer message (inbound)
            if current_message:
                customer_message_data = MessageCreate(
                    conversation_id=conversation_id,
                    content=current_message,
                    message_type="inbound",
                    channel=state.get("channel", "unknown"),
                    sender_type="customer",
                    ai_processed=True,
                    sentiment=state.get("sentiment", "neutral"),
                    intent_detected=state.get("intent", "general_inquiry"),
                    urgency_level=state.get("priority_level", 2),
                    metadata={
                        "request_id": state.get("request_id"),
                        "agents_involved": state.get("agents_involved", []),
                        "processing_time": state.get("processing_time_ms", 0),
                        "ai_reasoning": state.get("ai_reasoning", "")
                    }
                )
                
                customer_message = await db.create_message(customer_message_data)
                message_ids.append(customer_message.id)
            
            # Save agent response (outbound)
            if response_message:
                agent_message_data = MessageCreate(
                    conversation_id=conversation_id,
                    content=response_message,
                    message_type="outbound", 
                    channel=state.get("response_channel", state.get("channel", "unknown")),
                    sender_type="ai_agent",
                    ai_generated=True,
                    delivery_status="pending",
                    metadata={
                        "generating_agent": state.get("current_agent", "unknown"),
                        "communication_strategy": state.get("communication_strategy", {}),
                        "response_confidence": state.get("confidence", 0.8),
                        "multi_channel": state.get("multi_channel_delivery", False)
                    }
                )
                
                agent_message = await db.create_message(agent_message_data)
                message_ids.append(agent_message.id)
            
            return message_ids
            
        except Exception as e:
            logger.error(f"Failed to save messages: {e}")
            return []
    
    async def _save_appointments(
        self,
        state: AgentState,
        customer_id: Optional[UUID],
        conversation_id: Optional[UUID]
    ) -> List[UUID]:
        """Save appointment data if present"""
        try:
            if not customer_id:
                return []
                
            db = await self._get_db()
            appointment_ids = []
            
            appointment_data = state.get("appointment_data")
            appointments_list = state.get("appointments_list", [])
            
            # Process single appointment
            if appointment_data and isinstance(appointment_data, dict):
                appointment_id = await self._save_single_appointment(
                    appointment_data, customer_id, conversation_id
                )
                if appointment_id:
                    appointment_ids.append(appointment_id)
            
            # Process appointments list
            for appt in appointments_list:
                if isinstance(appt, AppointmentData):
                    appt_dict = appt.__dict__
                else:
                    appt_dict = appt
                
                appointment_id = await self._save_single_appointment(
                    appt_dict, customer_id, conversation_id
                )
                if appointment_id:
                    appointment_ids.append(appointment_id)
            
            return appointment_ids
            
        except Exception as e:
            logger.error(f"Failed to save appointments: {e}")
            return []
    
    async def _save_single_appointment(
        self,
        appointment_data: Dict[str, Any],
        customer_id: UUID,
        conversation_id: Optional[UUID]
    ) -> Optional[UUID]:
        """Save a single appointment"""
        try:
            db = await self._get_db()
            
            # Parse scheduled time
            scheduled_time = appointment_data.get("scheduled_time")
            if isinstance(scheduled_time, str):
                try:
                    scheduled_at = datetime.fromisoformat(scheduled_time.replace('Z', '+00:00'))
                except:
                    # Fallback parsing for different formats
                    scheduled_at = datetime.utcnow()
            else:
                scheduled_at = scheduled_time or datetime.utcnow()
            
            appointment_create = AppointmentCreate(
                customer_id=customer_id,
                conversation_id=conversation_id,
                external_appointment_id=appointment_data.get("appointment_id"),
                scheduled_at=scheduled_at,
                title=appointment_data.get("title", "Service Appointment"),
                service_type=appointment_data.get("service_type", "general"),
                status=appointment_data.get("status", "scheduled"),
                location=appointment_data.get("location"),
                notes=appointment_data.get("notes", ""),
                duration_minutes=appointment_data.get("duration_minutes", 60),
                calendar_provider="ghl",
                external_calendar_id=appointment_data.get("calendar_id"),
                metadata={
                    "imported_from": "langraph_state",
                    "original_data": appointment_data
                }
            )
            
            new_appointment = await db.create_appointment(appointment_create)
            return new_appointment.id
            
        except Exception as e:
            logger.error(f"Failed to save single appointment: {e}")
            return None
    
    async def _save_conversation_summary(
        self,
        state: AgentState,
        customer_id: Optional[UUID], 
        conversation_id: Optional[UUID]
    ) -> Optional[UUID]:
        """Create conversation summary if conversation is ended"""
        try:
            if not customer_id or not conversation_id:
                return None
            
            db = await self._get_db()
            
            # Generate summary based on state
            summary_text = self._generate_conversation_summary(state)
            
            summary_data = ConversationSummaryCreate(
                customer_id=customer_id,
                conversation_ids=[conversation_id],
                summary_type="single_conversation",
                summary_text=summary_text,
                date_range_start=datetime.utcnow(),  # Would ideally be conversation start
                date_range_end=datetime.utcnow(),
                key_topics=self._extract_key_topics(state),
                sentiment_analysis=state.get("sentiment", "neutral"),
                action_items=self._extract_action_items(state),
                escalation_reasons=[],  # Could extract from errors
                metadata={
                    "agents_involved": state.get("agents_involved", []),
                    "total_messages": 1,  # Would count from message history
                    "priority_level": state.get("priority_level", 2),
                    "generated_by": "langraph_state_persistence"
                }
            )
            
            summary = await db.create_conversation_summary(summary_data)
            return summary.id
            
        except Exception as e:
            logger.error(f"Failed to save conversation summary: {e}")
            return None
    
    def _generate_conversation_summary(self, state: AgentState) -> str:
        """Generate a summary of the conversation from state"""
        parts = []
        
        customer_message = state.get("current_message", "")
        response_message = state.get("response_message", "")
        intent = state.get("intent", "general inquiry")
        sentiment = state.get("sentiment", "neutral")
        
        parts.append(f"Customer Intent: {intent.replace('_', ' ').title()}")
        parts.append(f"Sentiment: {sentiment.title()}")
        
        if customer_message:
            parts.append(f"Customer Message: {customer_message[:200]}...")
        
        if response_message:
            parts.append(f"Agent Response: {response_message[:200]}...")
        
        agents_involved = state.get("agents_involved", [])
        if agents_involved:
            agents_str = ", ".join([agent.replace('_', ' ').title() for agent in agents_involved])
            parts.append(f"Agents Involved: {agents_str}")
        
        return "\n\n".join(parts)
    
    def _extract_key_topics(self, state: AgentState) -> List[str]:
        """Extract key topics from conversation state"""
        topics = []
        
        intent = state.get("intent")
        if intent:
            topics.append(intent.replace('_', ' ').title())
        
        # Add topics based on data presence
        if state.get("contact_data"):
            topics.append("Contact Information")
        
        if state.get("appointment_data") or state.get("appointments_list"):
            topics.append("Appointments")
        
        if state.get("priority_level", 0) >= 4:
            topics.append("Urgent Request")
        
        return topics
    
    def _extract_action_items(self, state: AgentState) -> List[str]:
        """Extract action items from conversation state"""
        actions = []
        
        # Check for common action patterns
        if "update" in state.get("intent", ""):
            actions.append("Update customer information")
        
        if "appointment" in state.get("intent", ""):
            actions.append("Schedule or manage appointment")
        
        if state.get("requires_human_handoff", False):
            actions.append("Escalate to human agent")
        
        if state.get("priority_level", 0) >= 5:
            actions.append("Handle as emergency priority")
        
        return actions
    
    async def load_conversation_context(
        self,
        customer_id: str,
        channel: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Load conversation context for customer from Supabase"""
        try:
            db = await self._get_db()
            
            # Get customer context using the database function
            context = await db.get_customer_context(UUID(customer_id))
            
            return context
            
        except Exception as e:
            logger.error(f"Failed to load conversation context: {e}")
            return None


# Global service instance
_state_persistence = None

def get_state_persistence_service() -> StatePersistenceService:
    """Get global state persistence service instance"""
    global _state_persistence
    if _state_persistence is None:
        _state_persistence = StatePersistenceService()
    return _state_persistence
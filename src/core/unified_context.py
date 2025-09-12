"""
Unified Cross-Channel Context Manager

Manages customer context across all communication channels (SMS, Email, Voice, Social).
Uses the existing customers.metadata field to store unified context summaries.
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from ..database.client_mvp import get_mvp_database
from ..database.models_mvp import CustomerUpdate
from ..core.ai_reasoning import get_ai_reasoning, ResponseFormat

logger = logging.getLogger(__name__)


class UnifiedContextManager:
    """Manages unified customer context across all channels"""
    
    def __init__(self):
        self.ai_reasoning = get_ai_reasoning()
    
    async def load_unified_context(self, customer_id: str) -> Dict[str, Any]:
        """Load unified context for a customer across all channels"""
        try:
            db = await get_mvp_database()
            
            # Get customer data (customer_id could be GHL contact ID, not UUID)
            # Try by UUID first, but handle invalid UUID format gracefully
            customer_result = None
            try:
                customer_result = db.client.table("customers").select("*").eq("id", customer_id).execute()
            except Exception as e:
                # If UUID format is invalid, this will fail - that's expected for CRM contact IDs
                logger.debug(f"UUID query failed (expected for CRM contact IDs): {e}")
                customer_result = type('MockResult', (), {'data': []})()  # Empty result
            
            # If not found by UUID, search by CRM contact ID
            if not customer_result.data:
                # Search by CRM contact ID using JSON path query
                try:
                    # Try different CRM types
                    crm_types = ["ghl", "salesforce", "hubspot", "boulevard"]
                    for crm_type in crm_types:
                        crm_search = db.client.table("customers").select("*").eq(f"crm_contacts->>{crm_type}", customer_id).execute()
                        if crm_search.data:
                            customer_result.data = crm_search.data
                            logger.info(f"Found customer by {crm_type} contact ID: {customer_id}")
                            break
                except Exception as e:
                    logger.warning(f"CRM search failed: {e}")
                
                # Fallback: search by phone if customer_id looks like a phone
                if not customer_result.data and customer_id.startswith("+"):
                    phone_search = db.client.table("customers").select("*").eq("phone", customer_id).execute()
                    customer_result.data = phone_search.data
            
            if not customer_result.data:
                logger.warning(f"Customer {customer_id} not found")
                return self._create_empty_context()
            
            customer = customer_result.data[0]
            metadata = customer.get("metadata", {})
            unified_context = metadata.get("unified_context", {})
            
            # If no unified context exists, create one from existing data
            if not unified_context:
                logger.info(f"Creating initial unified context for customer {customer_id}")
                unified_context = await self._initialize_context_from_history(customer_id, customer)
            
            # Enrich context with recent activity
            enriched_context = await self._enrich_with_recent_activity(customer_id, unified_context)
            
            return enriched_context
            
        except Exception as e:
            logger.error(f"Failed to load unified context for {customer_id}: {e}")
            return self._create_empty_context()
    
    async def update_unified_context(
        self, 
        customer_id: str, 
        new_interaction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update unified context after a new interaction"""
        try:
            # Load current context
            current_context = await self.load_unified_context(customer_id)
            
            # Generate updated context using AI
            updated_context = await self._ai_update_context(current_context, new_interaction)
            
            # Save to database
            await self._save_unified_context(customer_id, updated_context)
            
            logger.info(f"Updated unified context for customer {customer_id}")
            return updated_context
            
        except Exception as e:
            logger.error(f"Failed to update unified context for {customer_id}: {e}")
            return current_context
    
    async def get_context_summary_for_ai(self, customer_id: str) -> str:
        """Get formatted context summary for AI agents"""
        context = await self.load_unified_context(customer_id)
        
        if not context.get("summary"):
            return "No previous context available."
        
        summary_parts = [
            f"Customer Context Summary: {context['summary']}",
        ]
        
        if context.get("key_facts"):
            facts = ", ".join(context["key_facts"])
            summary_parts.append(f"Key Facts: {facts}")
        
        if context.get("preferences"):
            prefs = []
            for key, value in context["preferences"].items():
                prefs.append(f"{key}: {value}")
            if prefs:
                summary_parts.append(f"Preferences: {', '.join(prefs)}")
        
        if context.get("interaction_count", 0) > 0:
            summary_parts.append(f"Previous interactions: {context['interaction_count']}")
        
        return " | ".join(summary_parts)
    
    def _create_empty_context(self) -> Dict[str, Any]:
        """Create empty context structure"""
        return {
            "summary": "",
            "key_facts": [],
            "preferences": {},
            "last_updated": datetime.now().isoformat(),
            "interaction_count": 0,
            "channels_used": [],
            "recent_topics": []
        }
    
    async def _initialize_context_from_history(
        self, 
        customer_id: str, 
        customer_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Initialize context from existing customer data and conversation history"""
        try:
            db = await get_mvp_database()
            
            # Get conversation history across all channels
            conversations_result = db.client.table("conversations").select(
                "id, channel, summary, context, started_at, outcome"
            ).eq("customer_id", customer_id).order("started_at", desc=True).limit(10).execute()
            
            # Get recent messages for more context
            messages_result = None
            if conversations_result.data:
                conversation_ids = [conv["id"] for conv in conversations_result.data]
                messages_result = db.client.table("messages").select(
                    "content, sender_type, created_at, channel_metadata"
                ).in_("conversation_id", conversation_ids).order("created_at", desc=True).limit(20).execute()
            else:
                messages_result = type('MockResult', (), {'data': []})()  # Empty result
            
            # Initialize context from customer metadata
            initial_context = self._create_empty_context()
            initial_context["summary"] = f"Customer {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}"
            
            # Extract info from existing metadata
            existing_metadata = customer_data.get("metadata", {})
            if existing_metadata:
                initial_context["key_facts"] = [
                    f"{k}: {v}" for k, v in existing_metadata.items() 
                    if k not in ["unified_context"] and v
                ]
            
            # Add conversation insights
            channels_used = []
            topics = []
            
            for conv in conversations_result.data:
                if conv.get("channel"):
                    channels_used.append(conv["channel"])
                
                if conv.get("summary"):
                    topics.append(conv["summary"])
            
            initial_context["channels_used"] = list(set(channels_used))
            initial_context["recent_topics"] = topics[:5]  # Keep most recent 5
            initial_context["interaction_count"] = len(conversations_result.data)
            
            # Use AI to create a coherent summary if we have conversation data
            if conversations_result.data or messages_result.data:
                initial_context = await self._ai_generate_initial_summary(
                    customer_data, conversations_result.data, messages_result.data, initial_context
                )
            
            return initial_context
            
        except Exception as e:
            logger.error(f"Failed to initialize context from history: {e}")
            return self._create_empty_context()
    
    async def _enrich_with_recent_activity(
        self, 
        customer_id: str, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Enrich context with very recent activity (last 24 hours)"""
        try:
            db = await get_mvp_database()
            
            # Get recent conversations (last 24 hours)
            recent_conversations = db.client.table("conversations").select(
                "channel, summary, started_at, outcome"
            ).eq("customer_id", customer_id).gte(
                "started_at", 
                (datetime.now().replace(hour=0, minute=0, second=0).isoformat())
            ).execute()
            
            if recent_conversations.data:
                # Add recent activity note
                recent_channels = [conv["channel"] for conv in recent_conversations.data]
                context["recent_activity"] = {
                    "last_24h_interactions": len(recent_conversations.data),
                    "channels_today": list(set(recent_channels)),
                    "last_interaction": max(conv["started_at"] for conv in recent_conversations.data)
                }
            
            return context
            
        except Exception as e:
            logger.error(f"Failed to enrich with recent activity: {e}")
            return context
    
    async def _ai_update_context(
        self, 
        current_context: Dict[str, Any], 
        new_interaction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use AI to update context with new interaction"""
        try:
            # First analyze the new message to understand it better
            message_analysis = await self.ai_reasoning.analyze_message(
                message=new_interaction.get("message", ""),
                context={
                    "current_context": current_context,
                    "channel": new_interaction.get("channel", "unknown"),
                    "response": new_interaction.get("response", "")
                },
                response_format=ResponseFormat.STANDARD
            )
            
            # Use AI insights to update context intelligently
            updated_context = current_context.copy()
            
            # Update metadata
            updated_context["last_updated"] = datetime.now().isoformat()
            updated_context["interaction_count"] = current_context.get("interaction_count", 0) + 1
            
            # Track channel usage
            current_channels = set(current_context.get("channels_used", []))
            current_channels.add(new_interaction.get("channel", "unknown"))
            updated_context["channels_used"] = list(current_channels)
            
            # Enhance summary with AI insights
            if not updated_context.get("summary"):
                updated_context["summary"] = message_analysis.customer_goal
            else:
                # Enhance existing summary with new insights
                customer_goal = message_analysis.customer_goal
                if customer_goal and customer_goal not in updated_context["summary"]:
                    updated_context["summary"] += f". Recent: {customer_goal}"
            
            # Extract key facts from AI analysis
            facts = updated_context.get("key_facts", [])
            
            # Add facts based on intent
            intent = message_analysis.intent.primary_intent.value
            if intent == "emergency" and not any("emergency" in fact.lower() for fact in facts):
                facts.append("Has contacted for emergency services")
            elif intent == "appointment_booking" and not any("appointment" in fact.lower() for fact in facts):
                facts.append("Has requested service appointment")
            elif intent == "contact_info_update" and not any("contact update" in fact.lower() for fact in facts):
                facts.append("Has requested to update contact information")
            elif intent == "pricing_inquiry" and not any("pricing" in fact.lower() for fact in facts):
                facts.append("Has inquired about service pricing")
                
            # Add extracted entities as facts
            for entity_type, entity_value in message_analysis.entities.items():
                if entity_type in ["phone", "email", "address"] and entity_value:
                    fact = f"Provided {entity_type}: {entity_value}"
                    if not any(entity_type in existing_fact for existing_fact in facts):
                        facts.append(fact)
            
            updated_context["key_facts"] = facts
            
            # Update preferences based on AI analysis
            preferences = updated_context.get("preferences", {})
            
            # Preferred contact method
            channel = new_interaction.get("channel")
            if channel and channel != "unknown":
                preferences["preferred_contact"] = channel
            
            # Communication style preferences from sentiment
            sentiment = message_analysis.sentiment
            if sentiment.sentiment == "positive" and sentiment.intensity > 0.7:
                preferences["communication_style"] = "friendly_detailed"
            elif sentiment.sentiment == "negative" and sentiment.intensity > 0.6:
                preferences["communication_style"] = "professional_brief"
            
            # Urgency preference from emergency level
            if message_analysis.emergency.level.value in ["urgent", "life_threatening"]:
                preferences["urgency_response"] = "immediate_priority"
            
            updated_context["preferences"] = preferences
            
            # Add recent topics
            recent_topics = updated_context.get("recent_topics", [])
            if message_analysis.one_line_summary:
                recent_topics.insert(0, message_analysis.one_line_summary)
                # Keep only last 5 topics
                updated_context["recent_topics"] = recent_topics[:5]
            
            logger.info(f"AI-enhanced context update completed for {new_interaction.get('channel', 'unknown')} interaction")
            return updated_context
                
        except Exception as e:
            logger.error(f"AI context update failed: {e}")
            return self._fallback_context_update(current_context, new_interaction)
    
    def _fallback_context_update(
        self, 
        current_context: Dict[str, Any], 
        new_interaction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Intelligent fallback context update without AI"""
        updated_context = current_context.copy()
        
        # Update metadata
        updated_context["last_updated"] = datetime.now().isoformat()
        updated_context["interaction_count"] = current_context.get("interaction_count", 0) + 1
        
        # Track channel usage
        current_channels = set(current_context.get("channels_used", []))
        current_channels.add(new_interaction.get("channel", "unknown"))
        updated_context["channels_used"] = list(current_channels)
        
        # Smart summary updates
        customer_message = new_interaction.get("message", "").lower()
        intent = new_interaction.get("intent", "")
        
        # Update summary with interaction insights
        if not updated_context.get("summary"):
            updated_context["summary"] = f"Customer has contacted via {new_interaction.get('channel', 'unknown')}"
        else:
            # Add channel info if new
            current_summary = updated_context["summary"]
            channel = new_interaction.get("channel", "unknown")
            if channel not in current_summary and len(updated_context["channels_used"]) > 1:
                updated_context["summary"] += f". Also contacted via {channel}"
        
        # Smart key facts extraction
        facts = updated_context.get("key_facts", [])
        
        # Emergency contact
        if new_interaction.get("urgency") == "emergency":
            if not any("emergency" in fact.lower() for fact in facts):
                facts.append("Has contacted for emergency services")
        
        # Contact info requests
        if "contact_info" in intent or any(word in customer_message for word in ["address", "phone", "email", "contact"]):
            if not any("contact info" in fact.lower() for fact in facts):
                facts.append("Has requested contact information")
        
        # Service requests
        if any(word in customer_message for word in ["schedule", "appointment", "service", "repair", "fix"]):
            if not any("service" in fact.lower() for fact in facts):
                facts.append("Has requested service/appointment")
        
        updated_context["key_facts"] = facts
        
        # Basic preferences
        preferences = updated_context.get("preferences", {})
        
        # Preferred contact method
        channel = new_interaction.get("channel")
        if channel and channel != "unknown":
            preferences["preferred_contact"] = channel
            
        updated_context["preferences"] = preferences
        
        return updated_context
    
    async def _ai_generate_initial_summary(
        self,
        customer_data: Dict[str, Any],
        conversations: List[Dict[str, Any]],
        messages: List[Dict[str, Any]], 
        initial_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use AI to generate initial context summary from historical data"""
        try:
            # If we have conversation data, analyze it to create better context
            if conversations or messages:
                # Combine recent messages into a single analysis context
                combined_messages = []
                for msg in messages[:5]:  # Last 5 messages
                    if msg.get("content"):
                        combined_messages.append(msg["content"])
                
                if combined_messages:
                    # Analyze the combined conversation history
                    combined_text = " | ".join(combined_messages)
                    message_analysis = await self.ai_reasoning.analyze_message(
                        message=combined_text,
                        context={
                            "customer_data": customer_data,
                            "conversation_count": len(conversations),
                            "analysis_type": "historical_context_generation"
                        },
                        response_format=ResponseFormat.FULL
                    )
                    
                    # Update initial context with AI insights
                    if message_analysis.customer_goal:
                        initial_context["summary"] = f"{initial_context.get('summary', '')}. {message_analysis.customer_goal}".strip(". ")
                    
                    # Extract key facts from conversation analysis
                    facts = initial_context.get("key_facts", [])
                    
                    # Add intent-based facts
                    intent = message_analysis.intent.primary_intent.value
                    if intent != "general_inquiry":
                        facts.append(f"Primary interaction type: {intent.replace('_', ' ')}")
                    
                    # Add entity-based facts
                    for entity_type, entity_value in message_analysis.entities.items():
                        if entity_type in ["phone", "email", "address"] and entity_value:
                            facts.append(f"Has provided {entity_type}: {entity_value}")
                    
                    # Add sentiment insights
                    if message_analysis.sentiment.sentiment != "neutral":
                        facts.append(f"Communication style: {message_analysis.sentiment.sentiment}")
                    
                    initial_context["key_facts"] = facts
                    
                    # Update preferences
                    preferences = initial_context.get("preferences", {})
                    
                    # Communication preferences from sentiment
                    if message_analysis.sentiment.intensity > 0.6:
                        if message_analysis.sentiment.sentiment == "positive":
                            preferences["communication_style"] = "friendly_detailed"
                        elif message_analysis.sentiment.sentiment == "negative":
                            preferences["communication_style"] = "professional_supportive"
                    
                    # Emergency response preference
                    if message_analysis.emergency.level.value in ["urgent", "life_threatening"]:
                        preferences["response_priority"] = "urgent"
                    
                    initial_context["preferences"] = preferences
                    
                    # Add topic tracking
                    if message_analysis.one_line_summary:
                        initial_context["recent_topics"] = [message_analysis.one_line_summary]
                    
                    logger.info(f"AI-generated initial context summary for customer {customer_data.get('first_name', 'Unknown')}")
            
            return initial_context
                
        except Exception as e:
            logger.error(f"AI initial summary generation failed: {e}")
            # Return the basic initial context on error
            return initial_context
    
    async def _save_unified_context(self, customer_id: str, context: Dict[str, Any]):
        """Save unified context to customer metadata"""
        try:
            db = await get_mvp_database()
            
            # Get current customer data (handle GHL contact IDs)
            current_customer = None
            try:
                current_customer = db.client.table("customers").select("*").eq("id", customer_id).execute()
            except Exception as e:
                # UUID format invalid - expected for CRM contact IDs
                logger.debug(f"UUID query failed in save method: {e}")
                current_customer = type('MockResult', (), {'data': []})()  # Empty result
            
            # If not found by UUID, search by CRM contact ID
            if not current_customer.data:
                try:
                    # Search by CRM contact ID using JSON path query
                    crm_types = ["ghl", "salesforce", "hubspot", "boulevard"]
                    for crm_type in crm_types:
                        crm_search = db.client.table("customers").select("*").eq(f"crm_contacts->>{crm_type}", customer_id).execute()
                        if crm_search.data:
                            current_customer.data = crm_search.data
                            customer_id = crm_search.data[0]["id"]  # Use the actual UUID
                            logger.info(f"Found customer for context save by {crm_type} contact ID")
                            break
                    
                    if not current_customer.data:
                        logger.error(f"Customer {customer_id} not found for context save")
                        return
                        
                except Exception as e:
                    logger.error(f"Customer search failed for context save: {e}")
                    return
            
            # Update metadata with unified context
            current_metadata = current_customer.data[0].get("metadata", {})
            current_metadata["unified_context"] = context
            
            # Save back to database
            db.client.table("customers").update({
                "metadata": current_metadata,
                "updated_at": datetime.now().isoformat()
            }).eq("id", customer_id).execute()
            
            logger.info(f"Saved unified context for customer {customer_id}")
            
        except Exception as e:
            logger.error(f"Failed to save unified context for {customer_id}: {e}")


# Global instance
_unified_context_manager = None

def get_unified_context_manager() -> UnifiedContextManager:
    """Get global unified context manager instance"""
    global _unified_context_manager
    if _unified_context_manager is None:
        _unified_context_manager = UnifiedContextManager()
    return _unified_context_manager
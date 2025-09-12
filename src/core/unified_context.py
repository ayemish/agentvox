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
from ..core.ai_reasoning import get_ai_reasoning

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
            # Try by ID first, then by phone if it's a GHL contact ID
            customer_result = db.client.table("customers").select("*").eq("id", customer_id).execute()
            
            # If not found by UUID, search by CRM contact ID
            if not customer_result.data:
                # First try crm_contacts field (JSON contains CRM IDs)
                crm_search = db.client.table("customers").select("*").contains("crm_contacts", {"ghl": customer_id}).execute()
                
                if crm_search.data:
                    customer_result.data = crm_search.data
                else:
                    # Fallback: search by phone if customer_id looks like a phone
                    if customer_id.startswith("+"):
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
                "channel, summary, context, started_at, outcome"
            ).eq("customer_id", customer_id).order("started_at", desc=True).limit(10).execute()
            
            # Get recent messages for more context
            messages_result = db.client.table("messages").select(
                "content, sender_type, created_at, channel_metadata"
            ).in_(
                "conversation_id", 
                [conv["id"] for conv in conversations_result.data] if conversations_result.data else []
            ).order("created_at", desc=True).limit(20).execute()
            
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
            # Prepare data for AI
            interaction_summary = {
                "channel": new_interaction.get("channel", "unknown"),
                "message": new_interaction.get("message", ""),
                "response": new_interaction.get("response", ""),
                "intent": new_interaction.get("intent", ""),
                "urgency": new_interaction.get("urgency", "normal"),
                "outcome": new_interaction.get("outcome", "")
            }
            
            # AI prompt for context update
            prompt = f"""
            You are updating a customer's unified context across all communication channels.
            
            CURRENT CONTEXT:
            Summary: {current_context.get('summary', 'None')}
            Key Facts: {', '.join(current_context.get('key_facts', []))}
            Preferences: {current_context.get('preferences', {})}
            
            NEW INTERACTION:
            Channel: {interaction_summary['channel']}
            Customer Message: {interaction_summary['message']}
            AI Response: {interaction_summary['response']}
            Intent: {interaction_summary['intent']}
            Urgency: {interaction_summary['urgency']}
            
            Update the context by:
            1. Enhancing the summary with new insights
            2. Adding/updating key facts
            3. Updating preferences if mentioned
            4. Keeping it concise but informative
            
            Return ONLY a JSON object with: summary, key_facts (array), preferences (object)
            """
            
            ai_response = await self.ai_reasoning.analyze_message(
                message=f"Context update request: {interaction_summary['message']}", 
                context={"current_context": current_context, "new_interaction": interaction_summary},
                response_format="json"
            )
            
            # Handle AI response (could be string or object)
            import json
            try:
                # Try to extract JSON from AI response if it's an analysis object
                if hasattr(ai_response, 'intent') and hasattr(ai_response.intent, 'primary_intent'):
                    # This is an analysis response, use fallback update
                    return self._fallback_context_update(current_context, new_interaction)
                
                # Try to parse as JSON string
                if isinstance(ai_response, str):
                    ai_updates = json.loads(ai_response)
                else:
                    # Convert response object to dict
                    ai_updates = {}
                
                # Update context with AI insights
                updated_context = current_context.copy()
                updated_context["summary"] = ai_updates.get("summary", current_context.get("summary", ""))
                updated_context["key_facts"] = ai_updates.get("key_facts", current_context.get("key_facts", []))
                updated_context["preferences"].update(ai_updates.get("preferences", {}))
                
                # Update metadata
                updated_context["last_updated"] = datetime.now().isoformat()
                updated_context["interaction_count"] = current_context.get("interaction_count", 0) + 1
                
                # Track channel usage
                current_channels = set(current_context.get("channels_used", []))
                current_channels.add(new_interaction.get("channel", "unknown"))
                updated_context["channels_used"] = list(current_channels)
                
                return updated_context
                
            except (json.JSONDecodeError, AttributeError, TypeError):
                logger.warning("AI response parsing failed, using fallback update")
                return self._fallback_context_update(current_context, new_interaction)
                
        except Exception as e:
            logger.error(f"AI context update failed: {e}")
            return self._fallback_context_update(current_context, new_interaction)
    
    def _fallback_context_update(
        self, 
        current_context: Dict[str, Any], 
        new_interaction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Fallback context update without AI"""
        updated_context = current_context.copy()
        
        # Simple updates
        updated_context["last_updated"] = datetime.now().isoformat()
        updated_context["interaction_count"] = current_context.get("interaction_count", 0) + 1
        
        # Track channel usage
        current_channels = set(current_context.get("channels_used", []))
        current_channels.add(new_interaction.get("channel", "unknown"))
        updated_context["channels_used"] = list(current_channels)
        
        # Add basic fact if urgent
        if new_interaction.get("urgency") == "emergency":
            facts = updated_context.get("key_facts", [])
            if "emergency contact" not in ' '.join(facts).lower():
                facts.append("Has contacted for emergency services")
                updated_context["key_facts"] = facts
        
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
            # Prepare conversation summaries
            conv_summaries = []
            for conv in conversations[:5]:  # Last 5 conversations
                conv_summaries.append(f"[{conv.get('channel', 'unknown')}] {conv.get('summary', 'No summary')}")
            
            # Prepare recent messages
            recent_messages = []
            for msg in messages[:10]:  # Last 10 messages
                sender = "Customer" if msg.get("sender_type") == "customer" else "AI"
                recent_messages.append(f"{sender}: {msg.get('content', '')[:100]}")
            
            prompt = f"""
            Generate a unified customer context summary from their interaction history.
            
            CUSTOMER INFO:
            Name: {customer_data.get('first_name', '')} {customer_data.get('last_name', '')}
            Industry: {customer_data.get('industry_key', 'unknown')}
            Existing metadata: {customer_data.get('metadata', {})}
            
            CONVERSATION SUMMARIES:
            {chr(10).join(conv_summaries) if conv_summaries else 'No conversations'}
            
            RECENT MESSAGES:
            {chr(10).join(recent_messages[:5]) if recent_messages else 'No messages'}
            
            Create a concise context summary including:
            1. Brief customer profile
            2. Key facts learned from interactions
            3. Preferences or special requirements
            
            Return ONLY a JSON object with: summary, key_facts (array), preferences (object)
            """
            
            ai_response = await self.ai_reasoning.analyze_message(
                message="Generate customer context summary",
                context={
                    "customer_data": customer_data,
                    "conversations": conv_summaries,
                    "messages": recent_messages
                },
                response_format="json"
            )
            
            # Parse and apply AI response
            import json
            try:
                ai_summary = json.loads(ai_response)
                
                initial_context.update({
                    "summary": ai_summary.get("summary", initial_context.get("summary", "")),
                    "key_facts": ai_summary.get("key_facts", initial_context.get("key_facts", [])),
                    "preferences": ai_summary.get("preferences", initial_context.get("preferences", {}))
                })
                
                return initial_context
                
            except json.JSONDecodeError:
                logger.warning("AI initial summary was not valid JSON")
                return initial_context
                
        except Exception as e:
            logger.error(f"AI initial summary generation failed: {e}")
            return initial_context
    
    async def _save_unified_context(self, customer_id: str, context: Dict[str, Any]):
        """Save unified context to customer metadata"""
        try:
            db = await get_mvp_database()
            
            # Get current customer data (handle GHL contact IDs)
            current_customer = db.client.table("customers").select("*").eq("id", customer_id).execute()
            
            # If not found by UUID, search by GHL contact ID
            if not current_customer.data:
                all_customers = db.client.table("customers").select("*").execute()
                matching_customers = [
                    customer for customer in all_customers.data 
                    if customer.get("metadata", {}).get("ghl_contact_id") == customer_id
                    or customer.get("crm_contacts", {}).get("ghl") == customer_id
                ]
                if matching_customers:
                    current_customer.data = matching_customers
                    customer_id = matching_customers[0]["id"]  # Use the actual UUID
                else:
                    logger.error(f"Customer {customer_id} not found for context save")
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
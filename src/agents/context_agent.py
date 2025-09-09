"""
Context Agent - Maintains conversation context and memory across interactions.
"""
import json
import logging
import time
from typing import Any, Dict, List, Optional

import redis.asyncio as redis
from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.config import get_settings
from ..database.client_mvp import get_mvp_database

logger = logging.getLogger(__name__)


class ContextAgent(BaseAgent):
    """Agent responsible for maintaining conversation context and memory"""
    
    def __init__(self):
        super().__init__("context_agent")
        self.settings = get_settings()
        self.redis_client = None
        self.context_ttl = 86400 * 7  # 7 days
    
    def get_system_prompt(self) -> str:
        return """You are a Context Agent managing conversation memory and context.

Your responsibilities:
1. Maintain conversation context across multiple interactions
2. Store and retrieve relevant conversation history
3. Track customer preferences and communication patterns
4. Manage session state and conversation flow
5. Provide context-aware responses and recommendations

Context types you manage:
- Conversation history (recent messages, topics discussed)
- Customer preferences (communication style, service preferences)
- Interaction patterns (frequency, channel preferences, response times)
- Business context (appointment history, service usage)
- Relationship context (customer tier, satisfaction level)

Key capabilities:
1. Short-term memory: Current conversation session
2. Medium-term memory: Recent interactions (days/weeks)
3. Long-term memory: Customer profile and history
4. Cross-channel context: Maintain context when switching channels
5. Context summarization: Distill key information efficiently

Always ensure:
1. Context relevance and accuracy
2. Privacy compliance for stored information
3. Efficient context retrieval and updates
4. Graceful handling of context gaps
5. Context-aware personalization"""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process context management and memory operations"""
        start_time = time.time()
        
        try:
            logger.info(f"Context agent processing for customer {state['customer_id']}")
            
            # Initialize Redis connection if needed
            await self._ensure_redis_connection()
            
            # Retrieve existing context
            existing_context = await self._retrieve_context(state)
            self._add_action(state, "context_retrieved", {
                "has_existing_context": bool(existing_context),
                "context_age_hours": existing_context.get("age_hours", 0)
            })
            
            # Update context with current interaction
            updated_context = await self._update_context(state, existing_context)
            
            # Store updated context
            await self._store_context(state, updated_context)
            
            # Generate context-aware insights
            context_insights = await self._generate_context_insights(updated_context, state)
            
            # Create context-enhanced response
            enhanced_response = await self._enhance_with_context(state, updated_context, context_insights)
            
            # Update state with context information
            updates = {
                "conversation_context": updated_context,
                "context_insights": context_insights,
                "response": enhanced_response,
                "context_metadata": {
                    "context_quality": self._assess_context_quality(updated_context),
                    "personalization_level": context_insights.get("personalization_level", "basic"),
                    "context_updated": True
                }
            }
            
            # Record metrics
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time, {
                "context_size": len(str(updated_context)),
                "has_history": bool(existing_context)
            })
            await self._record_interaction(
                state=state,
                request_data={
                    "message": state.get("current_message", ""),
                    "context_request": True
                },
                response_data={
                    "context_updated": True,
                    "insights": context_insights,
                    "response": enhanced_response
                },
                processing_time_ms=processing_time,
                success=True
            )
            
            logger.info(f"Context processing completed for customer {state['customer_id']}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Context agent error for customer {state['customer_id']}: {e}")
            self._add_error(state, f"Context processing failed: {str(e)}")
            
            # Provide basic response without context enhancement
            fallback_response = self._generate_fallback_response(state)
            
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"message": state.get("current_message", "")},
                response_data={"error": str(e), "fallback": True},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            return self._update_state(state, {
                "response": fallback_response,
                "context_error": str(e)
            })
    
    async def _ensure_redis_connection(self) -> None:
        """Ensure Redis connection is available"""
        if not self.redis_client:
            try:
                self.redis_client = redis.from_url(
                    self.settings.redis_url,
                    decode_responses=True,
                    max_connections=self.settings.redis_max_connections
                )
                # Test connection
                await self.redis_client.ping()
                logger.info("Redis connection established")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                self.redis_client = None
                raise
    
    async def _retrieve_context(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve existing conversation context"""
        
        customer_id = state["customer_id"]
        channel = state.get("channel", "voice")
        
        context = {}
        
        try:
            if self.redis_client:
                # Get session context (current conversation)
                session_key = f"session:{customer_id}:{channel}"
                session_data = await self.redis_client.get(session_key)
                
                if session_data:
                    context["session"] = json.loads(session_data)
                
                # Get conversation history
                history_key = f"history:{customer_id}"
                history_data = await self.redis_client.get(history_key)
                
                if history_data:
                    context["history"] = json.loads(history_data)
                
                # Get customer preferences
                prefs_key = f"preferences:{customer_id}"
                prefs_data = await self.redis_client.get(prefs_key)
                
                if prefs_data:
                    context["preferences"] = json.loads(prefs_data)
            
            # Supplement with database context
            db_context = await self._get_database_context(state)
            context.update(db_context)
            
        except Exception as e:
            logger.error(f"Error retrieving context: {e}")
        
        return context
    
    async def _get_database_context(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Get context from database"""
        
        try:
            db = await get_mvp_database()
            customer_id = state["customer_id"]
            channel = state.get("channel", "voice")
            
            # Get conversation state
            conversation_state = await db.get_conversation_state(customer_id, channel)
            
            db_context = {}
            if conversation_state:
                db_context["database"] = {
                    "conversation_state": conversation_state.dict(),
                    "last_activity": conversation_state.last_activity,
                    "context": conversation_state.context or {}
                }
            
            return db_context
            
        except Exception as e:
            logger.error(f"Error getting database context: {e}")
            return {}
    
    async def _update_context(
        self, 
        state: Dict[str, Any], 
        existing_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update context with current interaction"""
        
        current_time = time.time()
        customer_id = state["customer_id"]
        channel = state.get("channel", "voice")
        
        # Start with existing context
        updated_context = existing_context.copy()
        
        # Update session context
        session = updated_context.get("session", {})
        session.update({
            "customer_id": customer_id,
            "channel": channel,
            "start_time": session.get("start_time", current_time),
            "last_update": current_time,
            "message_count": session.get("message_count", 0) + 1,
            "current_intent": state.get("intent"),
            "current_sentiment": state.get("sentiment"),
            "agents_used": list(set(session.get("agents_used", []) + state.get("agent_history", []))),
            "topics_discussed": self._extract_topics(state, session.get("topics_discussed", []))
        })
        
        # Add current message to conversation flow
        messages = session.get("messages", [])
        messages.append({
            "timestamp": current_time,
            "message": state.get("current_message", ""),
            "intent": state.get("intent"),
            "sentiment": state.get("sentiment"),
            "agent": state.get("current_agent")
        })
        
        # Keep only recent messages (last 20)
        session["messages"] = messages[-20:]
        updated_context["session"] = session
        
        # Update conversation history
        history = updated_context.get("history", {})
        history.update({
            "total_interactions": history.get("total_interactions", 0) + 1,
            "channels_used": list(set(history.get("channels_used", []) + [channel])),
            "last_interaction": current_time,
            "intents_history": history.get("intents_history", []) + [state.get("intent")],
            "sentiment_history": history.get("sentiment_history", []) + [state.get("sentiment")]
        })
        
        # Keep recent intents and sentiments (last 50)
        history["intents_history"] = history["intents_history"][-50:]
        history["sentiment_history"] = history["sentiment_history"][-50:]
        updated_context["history"] = history
        
        # Update customer preferences
        preferences = updated_context.get("preferences", {})
        preferences = self._update_preferences(preferences, state)
        updated_context["preferences"] = preferences
        
        # Add current state information
        updated_context["current_state"] = {
            "customer_data": state.get("customer_data", {}),
            "journey_stage": state.get("journey_stage"),
            "priority_level": state.get("priority_level", 3),
            "ghl_synced": bool(state.get("ghl_data")),
            "appointment_related": state.get("intent") == "appointment"
        }
        
        updated_context["updated_at"] = current_time
        return updated_context
    
    def _extract_topics(self, state: Dict[str, Any], existing_topics: List[str]) -> List[str]:
        """Extract topics from current message"""
        
        message = state.get("current_message", "").lower()
        intent = state.get("intent", "")
        
        # Topic keywords
        topic_keywords = {
            "appointment": ["appointment", "schedule", "booking", "meeting"],
            "service": ["service", "repair", "fix", "maintenance"],
            "billing": ["bill", "payment", "charge", "cost", "price"],
            "support": ["help", "support", "assistance", "problem"],
            "consultation": ["consultation", "discuss", "advice", "guidance"],
            "emergency": ["emergency", "urgent", "crisis", "immediate"]
        }
        
        topics = existing_topics.copy()
        
        # Add intent as topic
        if intent and intent not in topics:
            topics.append(intent)
        
        # Extract topics from message
        for topic, keywords in topic_keywords.items():
            if any(keyword in message for keyword in keywords):
                if topic not in topics:
                    topics.append(topic)
        
        # Keep only recent topics (last 10)
        return topics[-10:]
    
    def _update_preferences(self, preferences: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
        """Update customer preferences based on current interaction"""
        
        channel = state.get("channel", "voice")
        current_time = time.time()
        
        # Update channel preferences
        channel_usage = preferences.get("channel_usage", {})
        channel_usage[channel] = channel_usage.get(channel, 0) + 1
        preferences["channel_usage"] = channel_usage
        
        # Determine preferred channel
        most_used_channel = max(channel_usage.items(), key=lambda x: x[1])[0]
        preferences["preferred_channel"] = most_used_channel
        
        # Update communication timing
        hour = time.localtime(current_time).tm_hour
        time_preferences = preferences.get("time_preferences", {})
        time_preferences[str(hour)] = time_preferences.get(str(hour), 0) + 1
        preferences["time_preferences"] = time_preferences
        
        # Update response style preferences based on sentiment
        sentiment = state.get("sentiment", "neutral")
        if sentiment == "positive":
            preferences["positive_interactions"] = preferences.get("positive_interactions", 0) + 1
        elif sentiment == "negative":
            preferences["negative_interactions"] = preferences.get("negative_interactions", 0) + 1
        
        preferences["last_updated"] = current_time
        return preferences
    
    async def _store_context(self, state: Dict[str, Any], context: Dict[str, Any]) -> None:
        """Store updated context in Redis and database"""
        
        customer_id = state["customer_id"]
        channel = state.get("channel", "voice")
        
        try:
            if self.redis_client:
                # Store session context
                session_key = f"session:{customer_id}:{channel}"
                await self.redis_client.setex(
                    session_key,
                    3600,  # 1 hour TTL for session
                    json.dumps(context.get("session", {}))
                )
                
                # Store conversation history
                history_key = f"history:{customer_id}"
                await self.redis_client.setex(
                    history_key,
                    self.context_ttl,  # 7 days TTL
                    json.dumps(context.get("history", {}))
                )
                
                # Store preferences
                prefs_key = f"preferences:{customer_id}"
                await self.redis_client.setex(
                    prefs_key,
                    self.context_ttl * 4,  # 28 days TTL
                    json.dumps(context.get("preferences", {}))
                )
            
            # Update database conversation state
            await self._update_database_context(state, context)
            
        except Exception as e:
            logger.error(f"Error storing context: {e}")
    
    async def _update_database_context(self, state: Dict[str, Any], context: Dict[str, Any]) -> None:
        """Update conversation state in database"""
        
        try:
            from ..database.models_mvp import ConversationStateCreate, ConversationStateUpdate
            
            db = await get_mvp_database()
            customer_id = state["customer_id"]
            channel = state.get("channel", "voice")
            
            # Create or update conversation state
            conversation_data = ConversationStateCreate(
                customer_id=customer_id,
                channel=channel,
                current_agent=state.get("current_agent"),
                state_data=context.get("current_state", {}),
                context=context,
                last_message=state.get("current_message", ""),
                last_activity=time.time()
            )
            
            await db.upsert_conversation_state(conversation_data)
            
        except Exception as e:
            logger.error(f"Error updating database context: {e}")
    
    async def _generate_context_insights(
        self, 
        context: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate insights based on conversation context"""
        
        insights = {
            "personalization_level": "basic",
            "conversation_quality": "good",
            "customer_familiarity": "new",
            "engagement_level": "medium",
            "context_richness": "medium"
        }
        
        session = context.get("session", {})
        history = context.get("history", {})
        preferences = context.get("preferences", {})
        
        # Assess customer familiarity
        total_interactions = history.get("total_interactions", 0)
        if total_interactions > 10:
            insights["customer_familiarity"] = "returning"
        elif total_interactions > 3:
            insights["customer_familiarity"] = "known"
        
        # Assess engagement level
        message_count = session.get("message_count", 0)
        if message_count > 5:
            insights["engagement_level"] = "high"
        elif message_count < 2:
            insights["engagement_level"] = "low"
        
        # Determine personalization level
        if preferences and history.get("total_interactions", 0) > 5:
            insights["personalization_level"] = "high"
        elif preferences:
            insights["personalization_level"] = "medium"
        
        # Assess context richness
        context_score = 0
        if session.get("topics_discussed"):
            context_score += 1
        if history.get("intents_history"):
            context_score += 1
        if preferences.get("preferred_channel"):
            context_score += 1
        if context.get("current_state", {}).get("customer_data"):
            context_score += 1
        
        if context_score >= 3:
            insights["context_richness"] = "high"
        elif context_score <= 1:
            insights["context_richness"] = "low"
        
        # Add specific recommendations
        insights["recommendations"] = self._generate_recommendations(context, state)
        
        return insights
    
    def _generate_recommendations(self, context: Dict[str, Any], state: Dict[str, Any]) -> List[str]:
        """Generate context-based recommendations"""
        
        recommendations = []
        
        session = context.get("session", {})
        history = context.get("history", {})
        preferences = context.get("preferences", {})
        
        # Recommend based on conversation length
        if session.get("message_count", 0) > 8:
            recommendations.append("Consider scheduling a follow-up call for detailed discussion")
        
        # Recommend based on topic patterns
        topics = session.get("topics_discussed", [])
        if "appointment" in topics and "service" in topics:
            recommendations.append("Proactively offer appointment booking")
        
        # Recommend based on sentiment history
        recent_sentiments = history.get("sentiment_history", [])[-5:]
        if recent_sentiments.count("negative") >= 2:
            recommendations.append("Consider escalating to human agent or manager")
        
        # Recommend based on channel preferences
        preferred_channel = preferences.get("preferred_channel")
        current_channel = state.get("channel")
        if preferred_channel and preferred_channel != current_channel:
            recommendations.append(f"Consider offering {preferred_channel} communication option")
        
        return recommendations
    
    def _assess_context_quality(self, context: Dict[str, Any]) -> str:
        """Assess overall context quality"""
        
        quality_score = 0
        
        # Check session completeness
        session = context.get("session", {})
        if session.get("topics_discussed"):
            quality_score += 1
        if session.get("messages"):
            quality_score += 1
        
        # Check history richness
        history = context.get("history", {})
        if history.get("total_interactions", 0) > 0:
            quality_score += 1
        
        # Check preferences availability
        preferences = context.get("preferences", {})
        if preferences.get("preferred_channel"):
            quality_score += 1
        
        # Check current state information
        current_state = context.get("current_state", {})
        if current_state.get("customer_data"):
            quality_score += 1
        
        if quality_score >= 4:
            return "high"
        elif quality_score >= 2:
            return "medium"
        else:
            return "low"
    
    async def _enhance_with_context(
        self,
        state: Dict[str, Any],
        context: Dict[str, Any],
        insights: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Enhance response with context-aware personalization"""
        
        # Get base response from state or generate basic one
        base_response = state.get("response", {})
        if not isinstance(base_response, dict):
            base_response = {"message": "Thank you for contacting us. How can I help you today?"}
        
        enhanced_response = base_response.copy()
        enhanced_response["agent"] = self.agent_type
        
        # Add personalization based on context
        personalization = self._generate_personalization(context, insights, state)
        if personalization:
            enhanced_response["personalization"] = personalization
            
            # Modify message with personalization
            current_message = enhanced_response.get("message", "")
            if personalization.get("greeting_style"):
                current_message = f"{personalization['greeting_style']} {current_message}"
            
            enhanced_response["message"] = current_message
        
        # Add context metadata
        enhanced_response["context_aware"] = True
        enhanced_response["personalization_level"] = insights.get("personalization_level")
        enhanced_response["customer_familiarity"] = insights.get("customer_familiarity")
        
        # Add recommendations if appropriate
        recommendations = insights.get("recommendations", [])
        if recommendations:
            enhanced_response["agent_recommendations"] = recommendations
        
        return enhanced_response
    
    def _generate_personalization(
        self,
        context: Dict[str, Any],
        insights: Dict[str, Any],
        state: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Generate personalization based on context"""
        
        personalization = {}
        
        preferences = context.get("preferences", {})
        session = context.get("session", {})
        customer_data = state.get("customer_data", {})
        
        # Personalized greeting
        familiarity = insights.get("customer_familiarity", "new")
        if familiarity == "returning":
            if customer_data.get("first_name"):
                personalization["greeting_style"] = f"Hello again, {customer_data['first_name']}!"
            else:
                personalization["greeting_style"] = "Welcome back!"
        elif familiarity == "known":
            personalization["greeting_style"] = "Good to hear from you again."
        
        # Communication style preferences
        positive_interactions = preferences.get("positive_interactions", 0)
        negative_interactions = preferences.get("negative_interactions", 0)
        
        if negative_interactions > positive_interactions:
            personalization["communication_style"] = "extra_careful"
        elif positive_interactions > 2:
            personalization["communication_style"] = "friendly"
        else:
            personalization["communication_style"] = "professional"
        
        # Channel preferences
        preferred_channel = preferences.get("preferred_channel")
        current_channel = state.get("channel")
        
        if preferred_channel and preferred_channel != current_channel:
            personalization["channel_suggestion"] = preferred_channel
        
        return personalization if personalization else None
    
    def _generate_fallback_response(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Generate fallback response when context processing fails"""
        
        return {
            "message": "Thank you for contacting us. I'm here to help you with your request.",
            "agent": self.agent_type,
            "context_aware": False,
            "fallback": True
        }
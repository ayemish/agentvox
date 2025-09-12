"""
Master Orchestrator Agent - Entry point for all requests.
Handles initial routing and coordination between agents.
"""
import logging
import time
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage

from .base_agent import BaseAgent
from ..core.ai_reasoning import get_ai_reasoning, ResponseFormat
from ..core.unified_context import get_unified_context_manager

logger = logging.getLogger(__name__)


class MasterOrchestrator(BaseAgent):
    """Master orchestrator agent that coordinates all other agents"""
    
    def __init__(self):
        super().__init__("master_orchestrator")
        self.context_manager = get_unified_context_manager()
    
    def get_system_prompt(self) -> str:
        return """You are the Master Orchestrator for a multiagent voice processing system.

Your role is to:
1. Analyze incoming requests and determine appropriate routing
2. Coordinate between different specialized agents
3. Ensure proper request handling and response quality
4. Handle high-level decision making and prioritization

You have access to the following agents:
- Voice Processing Agent: Handles voice transcription and analysis
- Emergency Agent: Handles urgent/emergency situations
- Appointment Agent: Manages appointment booking and scheduling
- Customer Journey Agent: Manages customer lifecycle and sales processes
- GHL Integration Agent: Handles GoHighLevel CRM operations
- Communication Agent: Manages SMS, email, and other communications
- Data Agent: Handles customer data retrieval and management
- Context Agent: Maintains conversation context and memory

Always prioritize:
1. Emergency situations (route to Emergency Agent immediately)
2. Clear customer intent (route to appropriate specialized agent)
3. Data consistency and quality
4. Customer experience and satisfaction

Respond with clear, actionable routing decisions."""
    
    async def process(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Process initial request and set up routing"""
        start_time = time.time()
        
        try:
            logger.info(f"Master orchestrator processing request for customer {state['customer_id']}")
            
            # Initialize processing
            self._add_action(state, "initialize_request", {
                "customer_id": state["customer_id"],
                "channel": state["channel"],
                "message_length": len(state.get("current_message", ""))
            })
            
            # Quick emergency check
            if await self._check_emergency(state):
                logger.warning(f"Emergency detected for customer {state['customer_id']}")
                state["is_emergency"] = True
                state["priority_level"] = 5
                self._add_action(state, "emergency_detected")
                return self._update_state(state, {"next_agent": "emergency"})
            
            # Analyze request and set initial routing
            analysis = await self._analyze_request(state)
            
            # Update state with analysis
            updates = {
                "intent": analysis["intent"],
                "priority_level": analysis["priority"],
                "requires_followup": analysis["requires_followup"],
                "conversation_context": {
                    **state.get("conversation_context", {}),
                    "initial_intent": analysis["intent"],
                    "orchestrator_analysis": analysis
                }
            }
            
            # UNIFIED CONTEXT: Load cross-channel context for customer
            unified_context_summary = ""
            database_customer_id = None
            
            # First get the actual database customer UUID from CRM Integration Agent
            if state.get("customer_id"):
                try:
                    logger.info(f"Mapping GHL contact {state['customer_id']} to database customer")
                    # This will happen after CRM agent enriches contact data
                    # For now, skip unified context loading in first pass
                    updates["unified_context"] = ""  # Will update after we have DB customer ID
                except Exception as e:
                    logger.warning(f"⚠️ Failed to load unified context: {e}")
            
            # LANGRAPH BEST PRACTICE: Enrich state with contact data FIRST
            # Always call CRM Integration Agent first to populate contact_data in state
            logger.info("Enriching state with contact data via CRM Integration Agent")
            crm_response = await self._execute_agent("crm_integration", state, {
                **updates,
                "task": "get_contact_data"  # Specific task for contact data enrichment
            })
            
            if crm_response and crm_response.get("contact_data"):
                updates["contact_data"] = crm_response["contact_data"]
                logger.info("✅ Contact data enriched in state")
            else:
                logger.warning("⚠️ Failed to enrich contact data, proceeding without it")
            
            # Now determine target agent based on analysis
            target_agent = None
            if state.get("source") == "vapi_call_ended":
                # Handle completed voice calls - route to CRM for post-call processing
                target_agent = "crm_integration"
                updates["task"] = "post_call_followup"
            elif analysis["intent"] == "emergency":
                target_agent = "emergency"
                updates["is_emergency"] = True
            elif analysis["intent"] in ["contact_info_update", "address_update"]:
                # Route contact/address updates to specialized AI agent
                target_agent = "contact_update"
            elif analysis["intent"] == "appointment":
                target_agent = "appointment"
            elif state["channel"] == "voice":
                target_agent = "voice_processing"
            else:
                target_agent = "communication"
            
            updates["next_agent"] = target_agent
            self._add_action(state, "request_analyzed", analysis)
            
            # Execute the target agent (which now has enriched contact data in state)
            agent_response = await self._execute_agent(target_agent, state, updates)
            if agent_response:
                updates.update(agent_response)
            
            # Check if the agent wants to hand off to another agent
            next_agent = updates.get("next_agent")
            if next_agent and next_agent != target_agent and next_agent not in ["response", "end"]:
                logger.info(f"Agent {target_agent} requested handoff to {next_agent}")
                
                # Execute the next agent in the chain
                next_agent_response = await self._execute_agent(next_agent, state, updates)
                if next_agent_response:
                    updates.update(next_agent_response)
                    
                logger.info(f"Completed agent chain: {target_agent} → {next_agent}")
            
            # Record processing time
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_metric("processing_time_ms", processing_time)
            await self._record_interaction(
                state=state,
                request_data={"message": state.get("current_message", "")},
                response_data=analysis,
                processing_time_ms=processing_time,
                success=True
            )
            
            # UPDATE UNIFIED CONTEXT: After processing, update context with new interaction
            if state.get("customer_id") and target_agent:
                try:
                    interaction_data = {
                        "channel": state.get("channel", "unknown"),
                        "message": state.get("current_message", ""),
                        "response": updates.get("response", {}).get("content", ""),
                        "intent": updates.get("intent", ""),
                        "urgency": updates.get("urgency_level", "normal"),
                        "agent_used": target_agent,
                        "outcome": updates.get("outcome", "")
                    }
                    
                    await self.context_manager.update_unified_context(
                        state["customer_id"], 
                        interaction_data
                    )
                    logger.info("✅ Unified context updated after interaction")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to update unified context: {e}")
            
            logger.info(f"Master orchestrator executed {target_agent} for customer {state['customer_id']}")
            return self._update_state(state, updates)
            
        except Exception as e:
            logger.error(f"Master orchestrator error for customer {state['customer_id']}: {e}")
            self._add_error(state, str(e))
            
            # Record error
            processing_time = int((time.time() - start_time) * 1000)
            await self._record_interaction(
                state=state,
                request_data={"message": state.get("current_message", "")},
                response_data={"error": str(e)},
                processing_time_ms=processing_time,
                success=False,
                error_message=str(e)
            )
            
            # Default to communication agent on error
            return self._update_state(state, {
                "next_agent": "communication",
                "intent": "error_recovery"
            })
    
    async def _check_emergency(self, state: Dict[str, Any]) -> bool:
        """Quick emergency check using consolidated analysis"""
        message = state.get("current_message", "")
        
        try:
            ai_reasoning = get_ai_reasoning()
            
            # Use minimal format for quick emergency check
            analysis = await ai_reasoning.analyze_message(
                message=message,
                context={
                    "customer_data": state.get("customer_data", {}),
                    "industry": state.get("industry", "general")
                },
                response_format=ResponseFormat.MINIMAL,  # Fast response
                analyses_needed={"emergency"}  # Only need emergency assessment
            )
            
            # Consider urgent or life-threatening as emergency
            is_emergency = analysis.emergency.level.value in ["life_threatening", "urgent"]
            
            logger.info(f"Quick emergency check: {analysis.emergency.level.value} (confidence: {analysis.emergency.confidence})")
            
            return is_emergency
            
        except Exception as e:
            logger.warning(f"Emergency check failed: {e}")
            # Simple fallback - assume not emergency to avoid false positives
            return state.get("priority_level", 3) >= 5
    
    async def _analyze_request(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """AI-powered request analysis using consolidated tool"""
        message = state.get("current_message", "")
        channel = state.get("channel", "")
        
        try:
            # Load recent conversation history for context-aware analysis
            conversation_history = await self._load_conversation_history(state)
            
            ai_reasoning = get_ai_reasoning()
            
            # Use the ONE comprehensive analysis tool with conversation history
            analysis = await ai_reasoning.analyze_message(
                message=message,
                context={
                    "conversation_history": conversation_history,
                    "customer_data": state.get("customer_data", {}),
                    "industry": state.get("industry", "general"),
                    "channel": channel,
                    "recent_context": state.get("conversation_context", [])
                },
                response_format=ResponseFormat.STANDARD  # Balanced detail level
            )
            
            # Convert emergency level to priority score
            priority_map = {
                "life_threatening": 5,
                "urgent": 4,
                "high_priority": 3,
                "routine": 2
            }
            priority = priority_map.get(analysis.emergency.level.value, 2)
            
            return {
                # Core routing data
                "intent": analysis.intent.primary_intent.value,
                "secondary_intents": [intent.value for intent in analysis.intent.secondary_intents],
                "priority": priority,
                "urgency_level": analysis.intent.urgency_level,
                "requires_followup": analysis.requires_action,
                
                # Sentiment and emotion
                "sentiment": analysis.sentiment.sentiment,
                "emotion": analysis.sentiment.emotion,
                "emotional_intensity": analysis.sentiment.intensity,
                
                # Extracted data
                "entities": analysis.entities,
                "key_phrases": analysis.key_phrases,
                
                # Emergency assessment
                "emergency_assessment": {
                    "level": analysis.emergency.level.value,
                    "confidence": analysis.emergency.confidence,
                    "reasoning": analysis.emergency.reasoning,
                    "requires_immediate_response": analysis.emergency.requires_immediate_response
                },
                
                # Routing hints
                "suggested_agent": analysis.suggested_agent,
                "routing_confidence": analysis.routing_confidence,
                "action_type": analysis.action_type,
                
                # Context and summary
                "channel": channel,
                "confidence": analysis.intent.confidence,
                "ai_reasoning": analysis.intent.reasoning,
                "one_line_summary": analysis.one_line_summary,
                "customer_goal": analysis.customer_goal,
                "context_references": analysis.context_references
            }
            
        except Exception as e:
            logger.warning(f"AI request analysis failed, using minimal fallback: {e}")
            # Minimal fallback
            return {
                "intent": "general_inquiry",
                "priority": 2,
                "requires_followup": True,
                "sentiment": "neutral",
                "entities": {},
                "channel": channel,
                "error": str(e),
                "one_line_summary": f"Failed to analyze: {message[:50]}..."
            }
    
    def _determine_priority(self, message: str, intent: str, channel: str) -> int:
        """Determine request priority (1-5, 5 being highest)"""
        
        # Emergency is always highest priority
        if intent == "emergency":
            return 5
        
        message_lower = message.lower()
        
        # High priority indicators
        high_priority_keywords = ["urgent", "asap", "immediately", "now", "today"]
        if any(keyword in message_lower for keyword in high_priority_keywords):
            return 4
        
        # Medium-high priority for appointments and complaints
        if intent in ["appointment", "complaint"]:
            return 3
        
        # Voice calls generally higher priority than text
        if channel == "voice":
            return 3
        
        # Default priority
        return 2
    
    def _requires_followup(self, message: str, intent: str) -> bool:
        """Determine if request will require followup"""
        
        # These intents typically require followup
        followup_intents = ["appointment", "complaint", "complex_inquiry"]
        if intent in followup_intents:
            return True
        
        # Complex questions often need followup
        message_lower = message.lower()
        complex_indicators = ["how do i", "what should i", "can you help", "multiple", "several"]
        if any(indicator in message_lower for indicator in complex_indicators):
            return True
        
        return False
    
    def _assess_complexity(self, message: str, intent: str) -> str:
        """Assess the complexity of the request"""
        
        # High complexity intents
        if intent in ["emergency", "complaint", "complex_inquiry"]:
            return "high"
        
        # Check message length and question words
        question_words = ["what", "how", "why", "when", "where", "which"]
        question_count = sum(1 for word in question_words if word in message.lower())
        
        if len(message) > 200 or question_count >= 3:
            return "high"
        elif len(message) > 100 or question_count >= 2:
            return "medium"
        else:
            return "low"
    
    
    async def _execute_agent(self, agent_name: str, state: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the specified agent and return its response"""
        try:
            logger.info(f"Executing agent: {agent_name}")
            
            # Import and instantiate the appropriate agent
            if agent_name == "communication":
                from .communication_agent import CommunicationAgent
                agent = CommunicationAgent("plumbing", "tennessee_standard")
            elif agent_name == "crm_integration":
                from .crm_integration_agent import CRMIntegrationAgent
                agent = CRMIntegrationAgent("plumbing", "tennessee_standard")
            elif agent_name == "emergency":
                from .emergency_agent import EmergencyAgent
                agent = EmergencyAgent("plumbing", "tennessee_standard")
            elif agent_name == "appointment":
                from .appointment_agent import AppointmentAgent
                agent = AppointmentAgent("plumbing", "tennessee_standard")
            elif agent_name == "voice_processing":
                from .voice_processing_agent import VoiceProcessingAgent
                agent = VoiceProcessingAgent("plumbing", "tennessee_standard")
            elif agent_name == "data":
                from .data_agent import DataAgent
                agent = DataAgent("plumbing", "tennessee_standard")
            elif agent_name == "customer_journey":
                from .customer_journey_agent import CustomerJourneyAgent
                agent = CustomerJourneyAgent("plumbing", "tennessee_standard")
            elif agent_name == "universal_voice":
                from .universal_voice_agent import UniversalVoiceAgent
                agent = UniversalVoiceAgent("plumbing", "tennessee_standard")
            elif agent_name == "context":
                from .context_agent import ContextAgent
                agent = ContextAgent("plumbing", "tennessee_standard")
            elif agent_name == "contact_update":
                from .contact_update_agent import ContactUpdateAgent
                agent = ContactUpdateAgent("plumbing", "tennessee_standard")
            else:
                logger.warning(f"Unknown agent: {agent_name}, falling back to communication")
                from .communication_agent import CommunicationAgent
                agent = CommunicationAgent("plumbing", "tennessee_standard")
            
            # Merge updates into state for agent processing
            agent_state = {**state, **updates}
            
            # Process with the agent
            agent_result = await agent.process(agent_state)
            
            # Return the full agent result (including next_agent and other fields)
            if agent_result:
                # Ensure we have a proper response structure for webhook processing
                if "response" in agent_result:
                    response = agent_result["response"]
                    
                    if isinstance(response, dict) and "message" in response:
                        # Response already in correct format - update the agent result
                        agent_result["response"] = {
                            "content": response["message"],
                            "agent": agent_name,
                            "channel": response.get("channel", state.get("channel")),
                            "strategy": response.get("strategy"),
                            "delivery_status": response.get("delivery_status")
                        }
                    elif isinstance(response, str):
                        # Simple string response - format it properly
                        agent_result["response"] = {
                            "content": response,
                            "agent": agent_name,
                            "channel": state.get("channel")
                        }
                    else:
                        # Response in unexpected format
                        message = str(response) if response else "I understand your message and will help you with that."
                        agent_result["response"] = {
                            "content": message,
                            "agent": agent_name,
                            "channel": state.get("channel")
                        }
                
                # Return the full agent result (preserves next_agent, etc.)
                return agent_result
            else:
                # Agent didn't return a result
                logger.warning(f"Agent {agent_name} did not return expected response format")
                return {
                    "response": {
                        "content": "I've received your message and will help you with that.",
                        "agent": agent_name,
                        "channel": state.get("channel")
                    }
                }
                
        except Exception as e:
            logger.error(f"Failed to execute agent {agent_name}: {e}")
            return {
                "response": {
                    "content": "I understand your message and will assist you shortly.",
                    "agent": "fallback",
                    "channel": state.get("channel"),
                    "error": str(e)
                }
            }
    
    # Fallback methods for when AI reasoning fails
    def _determine_priority_fallback(self, message: str, intent: str, channel: str) -> int:
        """Fallback priority determination using keywords"""
        message_lower = message.lower()
        
        # High priority keywords
        high_priority_keywords = ["urgent", "asap", "immediately", "now", "today"]
        if any(keyword in message_lower for keyword in high_priority_keywords):
            return 4
        
        # Emergency intents get highest priority
        if intent == "emergency":
            return 5
        
        # Appointments and complaints get medium priority
        if intent in ["appointment_booking", "complaint"]:
            return 3
        
        # Default priority
        return 2
    
    def _requires_followup_fallback(self, message: str, intent: str) -> bool:
        """Fallback followup determination"""
        followup_intents = ["appointment_booking", "complaint", "service_inquiry", "contact_info_update", "emergency"]
        return intent in followup_intents
    
    def _assess_complexity_fallback(self, message: str, intent: str) -> str:
        """Fallback complexity assessment"""
        message_lower = message.lower()
        
        # Complex indicators
        complex_indicators = ["how do i", "what should i", "can you help", "multiple", "several"]
        if any(indicator in message_lower for indicator in complex_indicators):
            return "complex"
        
        # Simple question words indicate moderate complexity
        question_words = ["what", "how", "why", "when", "where", "which"]
        if any(word in message_lower for word in question_words):
            return "moderate"
        
        return "simple"
    
    async def _load_conversation_history(self, state: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Load recent conversation history for context-aware AI reasoning"""
        try:
            # Get customer identifier
            customer_id = state.get("customer_id")
            customer_phone = state.get("customer_phone", state.get("phone"))
            
            if not customer_id and not customer_phone:
                logger.warning("No customer identifier for conversation history loading")
                return []
            
            # Try to get conversation history from database
            from ..database.client_mvp import get_mvp_database
            
            db = await get_mvp_database()
            
            # First try to find customer by phone if we don't have customer_id
            if not customer_id and customer_phone:
                # Clean phone number (remove +1 if present)
                clean_phone = customer_phone.replace("+1", "").replace(" ", "").replace("-", "")
                customer = await db.get_customer_by_phone("plumbing", clean_phone)
                if customer:
                    customer_id = str(customer.id)
            
            if not customer_id:
                logger.info("Customer not found in database, using empty conversation history")
                return []
            
            # Get recent conversations for this customer
            conversations = await db.get_customer_conversations(
                customer_id=customer_id,
                channel=state.get("channel"),
                limit=3  # Last 3 conversations for context
            )
            
            if not conversations:
                logger.info(f"No conversation history found for customer {customer_id}")
                return []
            
            # Get messages for the most recent conversation
            latest_conversation = conversations[0]
            messages = await db.get_conversation_messages(
                conversation_id=latest_conversation.id,
                limit=10  # Last 10 messages for context
            )
            
            if not messages:
                logger.info(f"No messages found for conversation {latest_conversation.id}")
                return []
            
            # Format messages for AI reasoning context
            conversation_history = []
            for message in messages:
                conversation_history.append({
                    "timestamp": message.created_at.isoformat(),
                    "direction": message.direction,
                    "sender": message.sender_type,
                    "content": message.content,
                    "content_type": message.content_type
                })
            
            logger.info(f"Loaded {len(conversation_history)} messages from conversation history for customer {customer_id}")
            return conversation_history
            
        except Exception as e:
            logger.error(f"Failed to load conversation history: {e}")
            return []
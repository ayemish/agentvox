"""
Centralized AI reasoning service for intelligent decision making across all agents.

This service replaces hard-coded pattern matching with LLM-powered understanding
to handle natural language variations and context awareness.
"""
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Literal, Union, Set
from enum import Enum
from pydantic import BaseModel, Field

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser

from .config import get_settings
from .langsmith_config import LangSmithTracer
from .llm_factory import get_llm_for_agent

logger = logging.getLogger(__name__)


class EmergencyLevel(str, Enum):
    """Emergency severity levels"""
    LIFE_THREATENING = "life_threatening"
    URGENT = "urgent" 
    HIGH_PRIORITY = "high_priority"
    ROUTINE = "routine"


class IntentType(str, Enum):
    """Customer intent categories"""
    EMERGENCY = "emergency"
    APPOINTMENT_BOOKING = "appointment_booking"
    APPOINTMENT_INQUIRY = "appointment_inquiry"
    APPOINTMENT_CHANGE = "appointment_change"
    CONTACT_INFO_REQUEST = "contact_info_request"
    CONTACT_INFO_UPDATE = "contact_info_update"
    SERVICE_INQUIRY = "service_inquiry"
    PRICING_INQUIRY = "pricing_inquiry"
    BUSINESS_INFO = "business_info"
    COMPLAINT = "complaint"
    GENERAL_INQUIRY = "general_inquiry"


class ServiceCategory(str, Enum):
    """Service categories for different industries"""
    # Plumbing
    DRAIN_CLEANING = "drain_cleaning"
    PIPE_REPAIR = "pipe_repair"
    TOILET_REPAIR = "toilet_repair"
    WATER_HEATER = "water_heater"
    EMERGENCY_PLUMBING = "emergency_plumbing"
    
    # HVAC
    AC_REPAIR = "ac_repair"
    HEATING_REPAIR = "heating_repair"
    HVAC_MAINTENANCE = "hvac_maintenance"
    DUCT_WORK = "duct_work"
    
    # General
    GENERAL_SERVICE = "general_service"
    CONSULTATION = "consultation"


class EmergencyAssessment(BaseModel):
    """Assessment of emergency situation"""
    level: EmergencyLevel = Field(description="Severity level of the emergency")
    requires_immediate_response: bool = Field(description="Whether immediate human intervention is needed")
    emergency_type: Optional[str] = Field(description="Type of emergency (medical, safety, service, etc.)")
    confidence: float = Field(description="Confidence level (0.0-1.0)")
    reasoning: str = Field(description="Why this assessment was made")


class IntentAnalysis(BaseModel):
    """Analysis of customer intent"""
    primary_intent: IntentType = Field(description="Main customer intent")
    secondary_intents: List[IntentType] = Field(description="Additional intents identified")
    confidence: float = Field(description="Confidence level (0.0-1.0)")
    key_entities: Dict[str, Any] = Field(description="Important entities extracted (names, dates, addresses, etc.)")
    urgency_level: str = Field(description="Urgency level: low, medium, high, critical")
    reasoning: str = Field(description="Explanation of the analysis")


class ServiceQualification(BaseModel):
    """Service qualification and categorization"""
    service_category: ServiceCategory = Field(description="Primary service category")
    symptoms: List[str] = Field(description="Symptoms or issues described")
    severity: str = Field(description="Severity level: low, medium, high, critical")
    estimated_urgency: str = Field(description="Time sensitivity: routine, same_day, urgent, emergency")
    location_type: Optional[str] = Field(description="Where the issue is located")
    confidence: float = Field(description="Confidence level (0.0-1.0)")
    reasoning: str = Field(description="Why this qualification was made")


class ContextualUpdate(BaseModel):
    """Contextual information update analysis"""
    update_type: str = Field(description="Type of update requested (address, phone, email, etc.)")
    has_new_value: bool = Field(description="Whether new value was provided in the message")
    partial_info: Dict[str, Any] = Field(description="Any partial information provided")
    requires_clarification: bool = Field(description="Whether follow-up questions are needed")
    suggested_questions: List[str] = Field(description="Questions to ask for missing information")
    confidence: float = Field(description="Confidence level (0.0-1.0)")


class ResponseFormat(str, Enum):
    """Response format options for tool outputs"""
    MINIMAL = "minimal"      # Just the essentials
    STANDARD = "standard"    # Normal detail level
    FULL = "full"           # Everything available


class SentimentAnalysis(BaseModel):
    """Detailed sentiment analysis"""
    sentiment: Literal["positive", "negative", "neutral"] = Field(description="Overall sentiment")
    emotion: Optional[str] = Field(description="Primary emotion detected (happy, frustrated, anxious, etc.)")
    intensity: float = Field(description="Emotional intensity (0.0-1.0)")
    indicators: List[str] = Field(description="Key phrases indicating sentiment")
    confidence: float = Field(description="Confidence level (0.0-1.0)")
    reasoning: str = Field(description="Explanation of the sentiment analysis")


class MessageAnalysis(BaseModel):
    """Comprehensive message analysis combining all aspects"""
    # Core analysis
    intent: IntentAnalysis = Field(description="Intent analysis results")
    sentiment: SentimentAnalysis = Field(description="Sentiment analysis results")
    emergency: EmergencyAssessment = Field(description="Emergency assessment results")
    
    # Extracted data
    entities: Dict[str, Any] = Field(description="Extracted entities (names, dates, phones, etc.)")
    key_phrases: List[str] = Field(description="Important phrases from message")
    
    # Context understanding
    requires_action: bool = Field(description="Whether immediate action is needed")
    action_type: Optional[str] = Field(description="Type of action needed")
    context_references: List[str] = Field(description="References to previous context")
    
    # Routing hints
    suggested_agent: Optional[str] = Field(description="Best agent to handle this")
    routing_confidence: float = Field(description="Confidence in routing suggestion")
    
    # Summary
    one_line_summary: str = Field(description="One line summary of the message")
    customer_goal: str = Field(description="What the customer wants to achieve")


class AIReasoning:
    """Centralized AI reasoning service for intelligent decision making"""
    
    def __init__(self):
        self.settings = get_settings()
        # Use the best model for AI reasoning
        self.llm = get_llm_for_agent("ai_reasoning", temperature=0.1)
        self._analysis_cache = {}  # Simple cache for repeated analyses
        
    async def assess_emergency(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        industry: str = "general"
    ) -> EmergencyAssessment:
        """
        Assess if a message indicates an emergency situation and determine severity.
        
        This replaces hard-coded keyword matching with AI understanding of:
        - Implicit distress signals
        - Context clues about severity
        - Industry-specific emergency criteria
        """
        system_prompt = f"""You are an expert emergency assessment specialist for {industry} service companies.
        
        Your job is to analyze customer messages and determine if they indicate an emergency situation.
        
        Consider these factors:
        1. Life/safety threats (medical, gas leaks, electrical hazards, flooding)
        2. Property damage severity and progression
        3. Service disruption impact (no water, no heat in winter, etc.)
        4. Emotional distress indicators in language
        5. Urgency implied by context and tone
        6. Industry-specific emergency criteria
        
        Emergency Levels:
        - LIFE_THREATENING: Immediate danger to life/safety, call 911
        - URGENT: Major service failure causing significant problems, respond within hours
        - HIGH_PRIORITY: Important issue that should be addressed today/tomorrow
        - ROUTINE: Standard service request, normal scheduling
        
        Context: {context if context else 'No additional context provided'}
        
        Analyze the customer message and provide a structured assessment."""
        
        parser = PydanticOutputParser(pydantic_object=EmergencyAssessment)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}\n\n{parser.get_format_instructions()}")
        ]
        
        with LangSmithTracer(
            operation_name="emergency_assessment",
            agent_name="ai_reasoning",
            tags=["emergency", "assessment", industry]
        ) as tracer:
            tracer.add_metadata("message_length", len(message))
            tracer.add_metadata("industry", industry)
            
            response = await self.llm.ainvoke(messages)
            result = parser.parse(response.content)
            
            tracer.add_metadata("emergency_level", result.level.value)
            tracer.add_metadata("confidence", result.confidence)
            
            logger.info(f"Emergency assessment: {result.level.value} (confidence: {result.confidence})")
            return result
    
    async def analyze_intent(
        self,
        message: str,
        conversation_history: Optional[List[str]] = None,
        customer_context: Optional[Dict[str, Any]] = None,
        industry: str = "general"
    ) -> IntentAnalysis:
        """
        Analyze customer intent using AI understanding instead of keyword matching.
        
        This handles natural language variations like:
        - "I need to switch my appointment" -> appointment_change
        - "What address do you have?" -> contact_info_request  
        - "I moved recently" -> contact_info_update (implied)
        """
        system_prompt = f"""You are an expert customer communication analyst for {industry} service companies.
        
        Analyze customer messages to understand their intent, handling natural language variations and context.
        
        Available intent types:
        - EMERGENCY: Life/safety/urgent service issues
        - APPOINTMENT_BOOKING: Want to schedule new appointment
        - APPOINTMENT_INQUIRY: Asking about existing appointments
        - APPOINTMENT_CHANGE: Want to reschedule/cancel appointments
        - CONTACT_INFO_REQUEST: Want to know what info you have on file
        - CONTACT_INFO_UPDATE: Want to change their contact information
        - SERVICE_INQUIRY: Asking about services offered
        - PRICING_INQUIRY: Asking about costs/estimates
        - BUSINESS_INFO: Hours, location, general business questions
        - COMPLAINT: Problem with service/experience
        - GENERAL_INQUIRY: Other questions/conversations
        
        Consider:
        1. Explicit statements and implicit meanings
        2. Conversation context and flow
        3. Customer's current situation/needs
        4. Industry-specific terminology
        5. Multiple intents in one message
        
        Conversation history: {conversation_history if conversation_history else 'No previous conversation'}
        Customer context: {customer_context if customer_context else 'No customer context available'}"""
        
        parser = PydanticOutputParser(pydantic_object=IntentAnalysis)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}\n\n{parser.get_format_instructions()}")
        ]
        
        with LangSmithTracer(
            operation_name="intent_analysis", 
            agent_name="ai_reasoning",
            tags=["intent", "nlp", industry]
        ) as tracer:
            tracer.add_metadata("message_length", len(message))
            tracer.add_metadata("has_history", bool(conversation_history))
            
            response = await self.llm.ainvoke(messages)
            result = parser.parse(response.content)
            
            tracer.add_metadata("primary_intent", result.primary_intent.value)
            tracer.add_metadata("confidence", result.confidence)
            
            logger.info(f"Intent analysis: {result.primary_intent.value} (confidence: {result.confidence})")
            return result
    
    async def qualify_service_request(
        self,
        message: str,
        industry: str,
        customer_context: Optional[Dict[str, Any]] = None
    ) -> ServiceQualification:
        """
        Qualify and categorize service requests using industry expertise.
        
        This replaces hard-coded symptom/category matching with AI understanding of:
        - Technical problem descriptions
        - Severity assessment based on symptoms
        - Service category classification
        - Urgency determination
        """
        system_prompt = f"""You are an expert {industry} technician and service advisor.
        
        Analyze customer descriptions of problems/needs and provide professional service qualification.
        
        For {industry} services, consider:
        1. Technical symptoms and their implications
        2. Safety hazards and risks
        3. Damage progression potential
        4. Customer impact and disruption level
        5. Seasonal/environmental factors
        6. Industry-standard service categories
        
        Service Categories Available:
        {[cat.value for cat in ServiceCategory]}
        
        Severity Levels:
        - CRITICAL: Safety hazard, major damage, complete system failure
        - HIGH: Significant problems, substantial impact, progressive damage
        - MEDIUM: Noticeable issues, inconvenience, should be addressed soon
        - LOW: Minor problems, cosmetic issues, routine maintenance
        
        Customer context: {customer_context if customer_context else 'No customer context available'}"""
        
        parser = PydanticOutputParser(pydantic_object=ServiceQualification)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer description: {message}\n\n{parser.get_format_instructions()}")
        ]
        
        with LangSmithTracer(
            operation_name="service_qualification",
            agent_name="ai_reasoning", 
            tags=["service", "qualification", industry]
        ) as tracer:
            tracer.add_metadata("industry", industry)
            
            response = await self.llm.ainvoke(messages)
            result = parser.parse(response.content)
            
            tracer.add_metadata("service_category", result.service_category.value)
            tracer.add_metadata("severity", result.severity)
            
            logger.info(f"Service qualification: {result.service_category.value}, severity: {result.severity}")
            return result
    
    async def analyze_contextual_update(
        self,
        message: str,
        current_contact_data: Optional[Dict[str, Any]] = None,
        conversation_context: Optional[List[str]] = None
    ) -> ContextualUpdate:
        """
        Analyze requests to update contact information, handling partial/contextual updates.
        
        This handles cases like:
        - "Please update my address" (no new address provided)
        - "I moved recently" (implies address change)
        - "Change it to 9507" (contextual reference to previous conversation)
        """
        system_prompt = """You are an expert at understanding customer requests to update their contact information.
        
        Analyze messages to determine:
        1. What type of information they want to update
        2. Whether they provided the new value
        3. Any partial information given
        4. What follow-up questions are needed
        
        Handle contextual references like:
        - "Change it to..." (referring to previous conversation)
        - "My new address is..." vs "Please update my address"
        - "I moved" (implies address change needed)
        - Partial information like zip codes, street numbers, etc.
        
        Update types: address, phone, email, name, emergency_contact
        
        Current contact data: {current_contact_data if current_contact_data else 'No current data available'}
        Conversation context: {conversation_context if conversation_context else 'No previous conversation'}"""
        
        parser = PydanticOutputParser(pydantic_object=ContextualUpdate)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}\n\n{parser.get_format_instructions()}")
        ]
        
        with LangSmithTracer(
            operation_name="contextual_update_analysis",
            agent_name="ai_reasoning",
            tags=["contact", "update", "context"]
        ) as tracer:
            response = await self.llm.ainvoke(messages)
            result = parser.parse(response.content)
            
            tracer.add_metadata("update_type", result.update_type)
            tracer.add_metadata("has_new_value", result.has_new_value)
            
            logger.info(f"Contextual update: {result.update_type}, has_value: {result.has_new_value}")
            return result
    
    async def extract_entities(
        self,
        message: str,
        entity_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Extract structured entities using AI instead of regex patterns.
        
        This handles natural language expressions like:
        - "next Tuesday at 3" -> date and time
        - "my number is five-five-five..." -> phone number
        - "around downtown" -> location
        """
        default_entities = ["phone", "email", "address", "name", "date", "time", "location", "price"]
        entities_to_extract = entity_types or default_entities
        
        system_prompt = f"""Extract structured entities from customer messages.
        
        Extract these entity types: {entities_to_extract}
        
        Handle natural language variations:
        - Dates: "next Tuesday", "tomorrow", "the 15th", etc.
        - Times: "around 3", "3ish", "afternoon", etc. 
        - Phone numbers: spelled out, formatted differently
        - Addresses: partial addresses, references to landmarks
        - Names: first/last, nicknames, business names
        
        Return as JSON object with entity types as keys and extracted values as values.
        If entity not found, don't include the key."""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Message: {message}\n\nReturn extracted entities as JSON:")
        ]
        
        with LangSmithTracer(
            operation_name="entity_extraction",
            agent_name="ai_reasoning", 
            tags=["entities", "nlp"]
        ) as tracer:
            response = await self.llm.ainvoke(messages)
            
            try:
                import json
                entities = json.loads(response.content)
                tracer.add_metadata("entities_found", list(entities.keys()))
                return entities
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse entity extraction response: {response.content}")
                return {}
    
    async def analyze_message(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        response_format: ResponseFormat = ResponseFormat.STANDARD,
        analyses_needed: Optional[Set[str]] = None
    ) -> MessageAnalysis:
        """
        Comprehensive message analysis - the ONE tool to understand everything.
        
        This consolidates:
        - Intent classification
        - Sentiment analysis
        - Emergency detection
        - Entity extraction
        - Context understanding
        - Routing suggestions
        
        Args:
            message: The customer message to analyze
            context: Optional context (conversation history, customer data, etc.)
            response_format: How much detail to include in response
            analyses_needed: Specific analyses to perform (defaults to all)
        
        Returns:
            MessageAnalysis with all insights about the message
        """
        # Check cache for recent identical requests
        cache_key = f"{message}:{response_format.value}"
        if cache_key in self._analysis_cache:
            cached_result, timestamp = self._analysis_cache[cache_key]
            if (datetime.now() - timestamp).seconds < 60:  # 1 minute cache
                logger.info("Returning cached message analysis")
                return cached_result
        
        # Default to all analyses if not specified
        if analyses_needed is None:
            analyses_needed = {"intent", "sentiment", "emergency", "entities", "routing"}
        
        system_prompt = f"""You are an expert conversation analyst for a service company.

        IMPORTANT: You must return a complete JSON structure with ALL required fields.
        
        Available intent types:
        - EMERGENCY, APPOINTMENT_BOOKING, APPOINTMENT_INQUIRY, APPOINTMENT_CHANGE
        - CONTACT_INFO_REQUEST, CONTACT_INFO_UPDATE, SERVICE_INQUIRY, PRICING_INQUIRY
        - BUSINESS_INFO, COMPLAINT, GENERAL_INQUIRY
        
        Available emergency levels: LIFE_THREATENING, URGENT, HIGH_PRIORITY, ROUTINE
        
        Analyze this customer message for: {', '.join(analyses_needed)}
        
        Context: {json.dumps(context) if context else 'None'}
        
        You MUST provide ALL fields required by the JSON schema, even if some are empty/null.
        Be especially careful to include all nested objects with their required fields."""
        
        parser = PydanticOutputParser(pydantic_object=MessageAnalysis)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}\n\n{parser.get_format_instructions()}")
        ]
        
        with LangSmithTracer(
            operation_name="comprehensive_message_analysis",
            agent_name="ai_reasoning",
            tags=["analysis", "consolidated", response_format.value]
        ) as tracer:
            tracer.add_metadata("message_length", len(message))
            tracer.add_metadata("response_format", response_format.value)
            tracer.add_metadata("analyses_requested", list(analyses_needed))
            
            response = await self.llm.ainvoke(messages)
            
            try:
                result = parser.parse(response.content)
                
                # Apply response format filtering
                if response_format == ResponseFormat.MINIMAL:
                    # Strip down to essentials
                    result.entities = {k: v for k, v in result.entities.items() if k in ["phone", "email", "name"]}
                    result.key_phrases = result.key_phrases[:3]
                    result.context_references = []
                    result.intent.secondary_intents = []
                    result.sentiment.indicators = []
                elif response_format == ResponseFormat.STANDARD:
                    # Moderate detail
                    result.key_phrases = result.key_phrases[:5]
                    result.intent.secondary_intents = result.intent.secondary_intents[:2]
                
                # Cache the result
                self._analysis_cache[cache_key] = (result, datetime.now())
                
                # Clean old cache entries (keep last 100)
                if len(self._analysis_cache) > 100:
                    oldest_keys = sorted(self._analysis_cache.keys(), 
                                       key=lambda k: self._analysis_cache[k][1])[:20]
                    for key in oldest_keys:
                        del self._analysis_cache[key]
                
                tracer.add_metadata("primary_intent", result.intent.primary_intent.value)
                tracer.add_metadata("sentiment", result.sentiment.sentiment)
                tracer.add_metadata("emergency_level", result.emergency.level.value)
                tracer.add_metadata("suggested_agent", result.suggested_agent)
                
                logger.info(f"Message analysis complete: {result.one_line_summary}")
                return result
                
            except Exception as e:
                logger.error(f"Failed to parse comprehensive analysis: {e}")
                logger.error(f"LLM Response was: {response.content[:500]}...")
                
                # Try to extract partial information from the failed response
                try:
                    result = self._parse_partial_response(response.content, message, analyses_needed)
                    tracer.add_metadata("parsing_mode", "partial_recovery")
                    logger.info(f"Recovered partial analysis: {result.intent.primary_intent.value}")
                    return result
                except Exception as e2:
                    logger.error(f"Partial parsing also failed: {e2}")
                    tracer.add_metadata("parsing_mode", "fallback")
                    return self._create_minimal_analysis(message)
    
    def _parse_partial_response(self, response_content: str, message: str, analyses_needed: Set[str]) -> MessageAnalysis:
        """Try to extract useful information from partially structured response"""
        import re
        
        # Try to extract JSON from response
        json_match = re.search(r'\{.*\}', response_content, re.DOTALL)
        if json_match:
            try:
                partial_data = json.loads(json_match.group())
                
                # Extract intent
                intent_str = partial_data.get("primary_intent", "GENERAL_INQUIRY")
                try:
                    primary_intent = IntentType(intent_str.upper())
                except ValueError:
                    primary_intent = IntentType.GENERAL_INQUIRY
                
                # Extract sentiment 
                sentiment_str = partial_data.get("sentiment", "neutral")
                if sentiment_str not in ["positive", "negative", "neutral"]:
                    sentiment_str = "neutral"
                
                # Extract emergency level
                emergency_str = partial_data.get("emergency_level", "ROUTINE")
                try:
                    emergency_level = EmergencyLevel(emergency_str.upper())
                except ValueError:
                    emergency_level = EmergencyLevel.ROUTINE
                
                # Extract entities
                entities = partial_data.get("entities", {})
                if not isinstance(entities, dict):
                    entities = {}
                
                return MessageAnalysis(
                    intent=IntentAnalysis(
                        primary_intent=primary_intent,
                        secondary_intents=[],
                        confidence=partial_data.get("confidence", 0.7),
                        key_entities=partial_data.get("key_entities", entities),
                        urgency_level=partial_data.get("urgency", "medium"),
                        reasoning=partial_data.get("reasoning", f"Partial analysis of: {message[:50]}...")
                    ),
                    sentiment=SentimentAnalysis(
                        sentiment=sentiment_str,
                        emotion=partial_data.get("emotion"),
                        intensity=0.5,
                        indicators=[],
                        confidence=0.7,
                        reasoning=f"Partial sentiment analysis of message"
                    ),
                    emergency=EmergencyAssessment(
                        level=emergency_level,
                        requires_immediate_response=emergency_level in [EmergencyLevel.LIFE_THREATENING, EmergencyLevel.URGENT],
                        emergency_type=None,
                        confidence=0.7,
                        reasoning=f"Emergency assessment based on partial data"
                    ),
                    entities=entities,
                    key_phrases=partial_data.get("key_phrases", []),
                    requires_action=True,
                    action_type=partial_data.get("action_type", "response_needed"),
                    context_references=[],
                    suggested_agent=partial_data.get("suggested_agent", "communication"),
                    routing_confidence=0.6,
                    one_line_summary=partial_data.get("summary", f"Partial analysis: {message[:50]}..."),
                    customer_goal=partial_data.get("customer_goal", "seeking assistance")
                )
                
            except json.JSONDecodeError:
                pass
        
        # If JSON extraction fails, fall back to text analysis
        return self._create_text_based_analysis(message)
    
    def _create_text_based_analysis(self, message: str) -> MessageAnalysis:
        """Create analysis using simple text patterns when structured parsing fails"""
        message_lower = message.lower()
        
        # Simple intent detection
        if any(word in message_lower for word in ["emergency", "urgent", "flooding", "burst", "gas", "leak"]):
            primary_intent = IntentType.EMERGENCY
            emergency_level = EmergencyLevel.URGENT
        elif any(word in message_lower for word in ["appointment", "schedule", "book"]):
            primary_intent = IntentType.APPOINTMENT_BOOKING
            emergency_level = EmergencyLevel.ROUTINE
        elif any(word in message_lower for word in ["price", "cost", "rate", "how much"]):
            primary_intent = IntentType.PRICING_INQUIRY
            emergency_level = EmergencyLevel.ROUTINE
        else:
            primary_intent = IntentType.GENERAL_INQUIRY
            emergency_level = EmergencyLevel.ROUTINE
        
        # Simple sentiment detection
        if any(word in message_lower for word in ["great", "excellent", "thank", "good", "happy"]):
            sentiment = "positive"
        elif any(word in message_lower for word in ["terrible", "awful", "angry", "frustrated", "mad"]):
            sentiment = "negative"
        else:
            sentiment = "neutral"
            
        return MessageAnalysis(
            intent=IntentAnalysis(
                primary_intent=primary_intent,
                secondary_intents=[],
                confidence=0.6,
                key_entities={},
                urgency_level="medium" if primary_intent == IntentType.EMERGENCY else "low",
                reasoning=f"Text-based analysis of: {message[:50]}..."
            ),
            sentiment=SentimentAnalysis(
                sentiment=sentiment,
                emotion=None,
                intensity=0.5,
                indicators=[],
                confidence=0.6,
                reasoning="Text-based sentiment analysis"
            ),
            emergency=EmergencyAssessment(
                level=emergency_level,
                requires_immediate_response=emergency_level == EmergencyLevel.URGENT,
                emergency_type=None,
                confidence=0.6,
                reasoning="Text-based emergency assessment"
            ),
            entities={},
            key_phrases=[],
            requires_action=True,
            action_type="response_needed",
            context_references=[],
            suggested_agent="communication" if primary_intent != IntentType.EMERGENCY else "emergency",
            routing_confidence=0.5,
            one_line_summary=f"Text analysis: {primary_intent.value} request",
            customer_goal="seeking assistance"
        )

    def _create_minimal_analysis(self, message: str) -> MessageAnalysis:
        """Create minimal analysis when comprehensive analysis fails"""
        return MessageAnalysis(
            intent=IntentAnalysis(
                primary_intent=IntentType.GENERAL_INQUIRY,
                secondary_intents=[],
                confidence=0.1,
                key_entities={},
                urgency_level="low",
                reasoning="Fallback analysis due to error"
            ),
            sentiment=SentimentAnalysis(
                sentiment="neutral",
                emotion=None,
                intensity=0.5,
                indicators=[],
                confidence=0.1,
                reasoning="Unable to analyze sentiment - defaulting to neutral"
            ),
            emergency=EmergencyAssessment(
                level=EmergencyLevel.ROUTINE,
                requires_immediate_response=False,
                emergency_type=None,
                confidence=0.1,
                reasoning="Unable to assess - defaulting to routine"
            ),
            entities={},
            key_phrases=[],
            requires_action=True,
            action_type="general_response",
            context_references=[],
            suggested_agent="communication",
            routing_confidence=0.1,
            one_line_summary=f"Customer message: {message[:50]}...",
            customer_goal="Unable to determine"
        )


# Global instance
_ai_reasoning = None

def get_ai_reasoning() -> AIReasoning:
    """Get global AI reasoning instance"""
    global _ai_reasoning
    if _ai_reasoning is None:
        _ai_reasoning = AIReasoning()
    return _ai_reasoning
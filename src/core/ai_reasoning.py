"""
Centralized AI reasoning service for intelligent decision making across all agents.

This service replaces hard-coded pattern matching with LLM-powered understanding
to handle natural language variations and context awareness.
"""
import asyncio
import logging
from typing import Dict, List, Any, Optional, Literal, Union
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


class AIReasoning:
    """Centralized AI reasoning service for intelligent decision making"""
    
    def __init__(self):
        self.settings = get_settings()
        # Use the best model for AI reasoning
        self.llm = get_llm_for_agent("ai_reasoning", temperature=0.1)
        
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


# Global instance
_ai_reasoning = None

def get_ai_reasoning() -> AIReasoning:
    """Get global AI reasoning instance"""
    global _ai_reasoning
    if _ai_reasoning is None:
        _ai_reasoning = AIReasoning()
    return _ai_reasoning
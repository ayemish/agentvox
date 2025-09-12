"""
Unified AI Service for all agents using structured outputs
Eliminates JSON parsing and provides consistent AI capabilities across agents
"""
import logging
from typing import Optional, Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from .ai_response_models import (
    ContactUpdate, AddressUpdate, IntentClassification, 
    CustomerInformationRequest, MessageAnalysisComplete
)
from .config import get_settings

logger = logging.getLogger(__name__)


class UnifiedAIService:
    """Centralized AI service providing structured outputs for all agents"""
    
    def __init__(self):
        self.settings = get_settings()
        self.llm = ChatOpenAI(
            model="gpt-4o-mini", 
            temperature=0.1,
            api_key=self.settings.openai_api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={"HTTP-Referer": "https://voice-agent-platform.com"}
        )
    
    async def analyze_contact_update(self, message: str, customer_data: Dict = None, conversation_history: List = None) -> ContactUpdate:
        """Structured contact update analysis for Communication Agent"""
        system_prompt = """You are an AI that analyzes customer messages for contact information updates.
        
Extract ALL contact information that needs updating from the message.

Guidelines:
- For addresses: Extract street, city, state (2-letter code), and ZIP
- For phones: Validate format and completeness  
- For emails: Check valid email format
- For names: Extract first and last name separately
- Set needs_more_info=True if any information is incomplete or unclear
- Provide helpful response_message when more info is needed
- Set confidence based on clarity of the request

Context awareness:
- Consider conversation history for partial updates
- Use current customer data to fill in missing information
- Understand references like "change my zip to 12345" (keep other address parts)
"""
        
        context_info = ""
        if customer_data:
            context_info += f"\nCurrent customer data: {customer_data}"
        if conversation_history:
            recent = conversation_history[-3:]  # Last 3 messages
            context_info += f"\nRecent conversation: {recent}"
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}{context_info}")
        ]
        
        try:
            structured_llm = self.llm.with_structured_output(ContactUpdate)
            result = await structured_llm.ainvoke(messages)
            logger.info(f"✅ Structured contact update: {result.action} (confidence: {result.confidence})")
            return result
        except Exception as e:
            logger.error(f"Contact update analysis failed: {e}")
            return ContactUpdate(
                action="no_update",
                needs_more_info=True,
                response_message="I'd be happy to help update your information. Please let me know what you'd like to change.",
                confidence=0.0
            )
    
    async def classify_message_intent(self, message: str, conversation_history: List = None, customer_data: Dict = None) -> IntentClassification:
        """Structured intent classification for Master Orchestrator"""
        system_prompt = """You are an expert at classifying customer message intents.
        
Classify the primary intent and provide routing guidance.

Common intents:
- contact_info_update: Customer wants to update their contact information
- address_update: Specifically updating address (subset of contact_info_update)
- appointment_booking: Scheduling new appointments
- appointment_reschedule: Changing existing appointments
- appointment_cancel: Canceling appointments
- emergency: Urgent service needed immediately
- service_inquiry: Questions about services
- billing_inquiry: Questions about charges/payments
- general_inquiry: General questions
- complaint: Problems or dissatisfaction
- information_request: Customer asking for their current information

Set requires_action=True if customer expects us to DO something.
Suggest the best agent: communication, appointment, crm_integration, emergency.
Include context_references for things like "my last appointment" or "the estimate you sent".
"""
        
        context_info = ""
        if conversation_history:
            context_info += f"\nConversation context: {conversation_history[-5:]}"
        if customer_data:
            context_info += f"\nCustomer: {customer_data.get('name', 'Unknown')}, Phone: {customer_data.get('phone', 'N/A')}"
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}{context_info}")
        ]
        
        try:
            structured_llm = self.llm.with_structured_output(IntentClassification)
            result = await structured_llm.ainvoke(messages)
            logger.info(f"✅ Intent classification: {result.primary_intent} -> {result.suggested_agent} (confidence: {result.confidence})")
            return result
        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            return IntentClassification(
                primary_intent="general_inquiry",
                confidence=0.5,
                requires_action=True,
                suggested_agent="communication"
            )
    
    async def analyze_information_request(self, message: str, customer_data: Dict = None) -> CustomerInformationRequest:
        """Structured analysis of customer information requests"""
        system_prompt = """You are an AI that detects when customers are asking for their information.
        
Identify what information the customer is requesting.

Information types:
- address: Current address on file
- phone: Phone number on file  
- email: Email address on file
- appointments: Upcoming or past appointments
- billing: Account balance, recent charges
- services: Services they've used or are eligible for
- account: General account information

Provide helpful response message and specific questions if needed.
"""
        
        context_info = ""
        if customer_data:
            context_info += f"\nAvailable customer data: {list(customer_data.keys())}"
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}{context_info}")
        ]
        
        try:
            structured_llm = self.llm.with_structured_output(CustomerInformationRequest)
            result = await structured_llm.ainvoke(messages)
            logger.info(f"✅ Information request: requesting={result.requesting_info}, types={result.info_types}")
            return result
        except Exception as e:
            logger.error(f"Information request analysis failed: {e}")
            return CustomerInformationRequest(
                requesting_info=False,
                response_message="I can help you with information about your account. What would you like to know?"
            )
    
    async def generate_response(self, 
                              message: str,
                              intent: str,
                              customer_data: Dict = None,
                              context_info: str = None,
                              response_type: str = "helpful") -> str:
        """Generate contextual response based on intent and customer data"""
        system_prompt = f"""You are a helpful customer service AI generating {response_type} responses.
        
Guidelines:
- Be professional but friendly
- Use customer's name if available
- Reference context when appropriate
- Keep responses concise but complete
- For address updates, confirm what was updated
- For appointments, provide helpful next steps
- For emergencies, show urgency and clear action

Intent: {intent}
Response type: {response_type}
"""
        
        context_str = ""
        if customer_data:
            name = customer_data.get('first_name', customer_data.get('name', ''))
            if name:
                context_str += f"\nCustomer name: {name}"
        
        if context_info:
            context_str += f"\nContext: {context_info}"
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Customer message: {message}{context_str}\n\nGenerate a helpful response:")
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            logger.info(f"✅ Generated response for intent '{intent}': {response.content[:100]}...")
            return response.content
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            return "Thank you for contacting us. I'm here to help you with your request."


# Global instance
_unified_ai_service = None


def get_unified_ai_service() -> UnifiedAIService:
    """Get global unified AI service instance"""
    global _unified_ai_service
    if _unified_ai_service is None:
        _unified_ai_service = UnifiedAIService()
    return _unified_ai_service
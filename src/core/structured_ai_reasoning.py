"""
Structured AI Reasoning Service using Pydantic models
Eliminates JSON parsing and provides type-safe AI responses
"""
import logging
from typing import Optional, Dict, Any, Type, TypeVar
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from .ai_response_models import (
    AddressUpdate, ContactUpdate, MessageAnalysisComplete, 
    IntentClassification, CustomerInformationRequest, ContactUpdateAction
)
from .config import get_settings

logger = logging.getLogger(__name__)

T = TypeVar('T')


class StructuredAIReasoning:
    """AI reasoning service that returns structured Pydantic objects"""
    
    def __init__(self):
        self.settings = get_settings()
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.1,
            api_key=self.settings.openai_api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={"HTTP-Referer": "https://voice-agent-platform.com"}
        )
    
    async def analyze_contact_update(self, message: str, context: Dict[str, Any] = None) -> ContactUpdate:
        """Analyze message for contact update requests using structured output"""
        try:
            system_prompt = """You are an AI that analyzes customer messages for contact information update requests.
            
Extract structured contact update information from the customer message.

Guidelines:
- If the message contains address information, extract all components
- For phone numbers, ensure proper format
- For emails, validate format
- Set action to the appropriate ContactUpdateAction enum value
- Set needs_more_info to True if information is incomplete or unclear
- Provide a helpful response_message for the customer

Examples:
- "Update my address to 123 Main St, Springfield, VA 22150" → extract full address
- "Change my phone to 555-1234" → needs_more_info=True (incomplete phone)
- "My email is john@example.com" → extract email
- "Where do I live?" → action=NO_UPDATE, this is an information request
"""
            
            context_info = ""
            if context:
                current_address = context.get("current_address", "")
                if current_address:
                    context_info = f"\nCustomer's current address: {current_address}"
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Customer message: {message}{context_info}")
            ]
            
            # Use structured output with Pydantic model
            structured_llm = self.llm.with_structured_output(ContactUpdate)
            result = await structured_llm.ainvoke(messages)
            
            logger.info(f"Structured contact update analysis: action={result.action}, needs_more_info={result.needs_more_info}")
            return result
            
        except Exception as e:
            logger.error(f"Structured contact update analysis failed: {e}")
            # Return safe fallback
            return ContactUpdate(
                action=ContactUpdateAction.NO_UPDATE,
                needs_more_info=True,
                response_message="I'd be happy to help update your contact information. Please let me know what you'd like to change.",
                confidence=0.0
            )
    
    async def analyze_address_update(self, message: str, current_address: str = None) -> AddressUpdate:
        """Analyze message specifically for address updates using structured output"""
        try:
            system_prompt = """You are an AI that extracts address information from customer messages.
            
Extract structured address components from the customer message.

Guidelines:
- Extract street address (address1), city, state, and postal_code separately
- State should be 2-letter abbreviation (convert full names: "Virginia" → "VA")
- Postal code should be 5 digits or 5+4 format
- Set action to UPDATE_ADDRESS if valid address components found
- Set needs_more_info to True if address is incomplete
- Provide helpful response_message

Examples:
- "123 Main Street, Springfield, Virginia 22150" → address1="123 Main Street", city="Springfield", state="VA", postal_code="22150"
- "Update to 456 Oak Ave" → needs_more_info=True (missing city/state/zip)
- "I moved to Dallas" → needs_more_info=True (missing full address)
"""
            
            context_info = ""
            if current_address:
                context_info = f"\nCustomer's current address: {current_address}"
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Customer message: {message}{context_info}")
            ]
            
            # Use structured output with Pydantic model
            structured_llm = self.llm.with_structured_output(AddressUpdate)
            result = await structured_llm.ainvoke(messages)
            
            logger.info(f"Structured address analysis: action={result.action}, components={result.address1}, {result.city}, {result.state} {result.postal_code}")
            return result
            
        except Exception as e:
            logger.error(f"Structured address analysis failed: {e}")
            # Return safe fallback
            return AddressUpdate(
                action=ContactUpdateAction.NEEDS_MORE_INFO,
                needs_more_info=True,
                response_message="I can help you update your address! Please provide your complete address including street, city, state, and ZIP code.",
            )
    
    async def classify_intent(self, message: str, conversation_context: list = None) -> IntentClassification:
        """Classify customer message intent using structured output"""
        try:
            system_prompt = """You are an AI that classifies customer message intents.
            
Classify the primary intent of the customer message.

Common intents:
- contact_info_update: Customer wants to update their information
- address_update: Specifically updating address
- appointment_booking: Scheduling appointments
- appointment_reschedule: Changing existing appointments  
- emergency: Urgent service needed
- general_inquiry: General questions
- complaint: Issues or problems
- information_request: Asking for their current information

Set requires_action to True if the customer expects us to do something.
Suggest the best agent to handle this intent.
"""
            
            context_str = ""
            if conversation_context:
                recent_messages = conversation_context[-3:]  # Last 3 messages for context
                context_str = f"\nRecent conversation: {recent_messages}"
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Customer message: {message}{context_str}")
            ]
            
            # Use structured output
            structured_llm = self.llm.with_structured_output(IntentClassification)
            result = await structured_llm.ainvoke(messages)
            
            logger.info(f"Structured intent classification: {result.primary_intent} (confidence: {result.confidence})")
            return result
            
        except Exception as e:
            logger.error(f"Structured intent classification failed: {e}")
            return IntentClassification(
                primary_intent="general_inquiry",
                confidence=0.5,
                requires_action=False,
                suggested_agent="communication"
            )


# Global instance
_structured_ai = None


def get_structured_ai_reasoning() -> StructuredAIReasoning:
    """Get global structured AI reasoning instance"""
    global _structured_ai
    if _structured_ai is None:
        _structured_ai = StructuredAIReasoning()
    return _structured_ai
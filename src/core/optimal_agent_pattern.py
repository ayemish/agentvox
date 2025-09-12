"""
Optimal LangGraph Agent Pattern
Single responsibility, structured inputs/outputs, proper error handling
"""
from typing import Dict, Any
import logging
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

from .optimal_state import OptimalAgentState, CustomerData, ContactUpdate, MessageToSend
from .unified_ai_service import get_unified_ai_service

logger = logging.getLogger(__name__)


class OptimalBaseAgent:
    """Base pattern for LangGraph agents with best practices"""
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.ai_service = get_unified_ai_service()
    
    async def __call__(self, state: OptimalAgentState) -> OptimalAgentState:
        """Main agent entry point"""
        try:
            logger.info(f"🔄 {self.agent_name} processing customer {state['customer_id']}")
            
            # Validate inputs
            if not self._validate_inputs(state):
                state["errors"].append(f"{self.agent_name}: Invalid inputs")
                return state
            
            # Process with specific agent logic
            updated_state = await self._process(state)
            
            # Validate outputs
            self._validate_outputs(updated_state)
            
            logger.info(f"✅ {self.agent_name} completed successfully")
            return updated_state
            
        except Exception as e:
            logger.error(f"❌ {self.agent_name} failed: {e}")
            state["errors"].append(f"{self.agent_name}: {str(e)}")
            return state
    
    def _validate_inputs(self, state: OptimalAgentState) -> bool:
        """Validate required inputs for this agent"""
        return True  # Override in subclasses
    
    def _validate_outputs(self, state: OptimalAgentState) -> bool:
        """Validate outputs after processing"""
        return True  # Override in subclasses
    
    async def _process(self, state: OptimalAgentState) -> OptimalAgentState:
        """Agent-specific processing logic"""
        raise NotImplementedError("Each agent must implement _process")


# Example: Message Analysis Agent
class MessageAnalysisAgent(OptimalBaseAgent):
    """Analyzes incoming messages for intent and extracts data"""
    
    def __init__(self):
        super().__init__("message_analysis")
    
    def _validate_inputs(self, state: OptimalAgentState) -> bool:
        return bool(state.get("current_message"))
    
    async def _process(self, state: OptimalAgentState) -> OptimalAgentState:
        message = state["current_message"]
        customer_data = state.get("customer_data")
        conversation_history = state.get("conversation_history", [])
        
        # Use structured AI service (no JSON parsing!)
        intent_result = await self.ai_service.classify_message_intent(
            message=message.content,
            conversation_history=[msg.model_dump() for msg in conversation_history],
            customer_data=customer_data.model_dump() if customer_data else None
        )
        
        # Extract contact updates if relevant
        contact_update = None
        if intent_result.primary_intent in ["contact_info_update", "address_update"]:
            contact_analysis = await self.ai_service.analyze_contact_update(
                message=message.content,
                customer_data=customer_data.model_dump() if customer_data else None,
                conversation_history=[msg.model_dump() for msg in conversation_history]
            )
            
            if not contact_analysis.needs_more_info:
                contact_update = ContactUpdate(
                    field_updates={
                        k: v for k, v in contact_analysis.model_dump().items() 
                        if v is not None and k not in ['action', 'needs_more_info', 'response_message', 'confidence']
                    },
                    needs_crm_sync=True,
                    confidence=contact_analysis.confidence
                )
        
        # Update state
        state["intent"] = intent_result.primary_intent
        state["contact_updates"] = contact_update
        
        # Determine next action
        if contact_update and contact_update.needs_crm_sync:
            state["next_action"] = "sync_crm"
        else:
            state["next_action"] = "send_message"
            
        return state


# Example: CRM Sync Agent  
class CRMSyncAgent(OptimalBaseAgent):
    """Handles all CRM operations"""
    
    def __init__(self):
        super().__init__("crm_sync")
    
    def _validate_inputs(self, state: OptimalAgentState) -> bool:
        return bool(state.get("customer_data")) and bool(state.get("contact_updates"))
    
    async def _process(self, state: OptimalAgentState) -> OptimalAgentState:
        customer_data = state["customer_data"]
        contact_updates = state["contact_updates"]
        
        if not contact_updates or not contact_updates.needs_crm_sync:
            state["next_action"] = "send_message"
            return state
        
        try:
            # Use Fast Function Handler for CRM updates
            from ..services.vapi.fast_function_handlers import FastFunctionHandlers
            handler = FastFunctionHandlers()
            
            # Prepare update parameters
            update_params = {"phone": customer_data.phone}
            update_params.update(contact_updates.field_updates)
            
            # Execute CRM update
            result = await handler.handle_update_contact_info_fast(update_params, "agent-update")
            
            # Record operation
            from .optimal_state import CRMOperation
            crm_op = CRMOperation(
                operation_type="update_contact",
                data=update_params,
                success=result.get("success", False),
                error=result.get("error") if not result.get("success") else None
            )
            
            state["crm_operations"].append(crm_op)
            
            # Generate success/failure message
            if result.get("success"):
                response_content = f"✅ I've successfully updated your contact information."
                if "address1" in contact_updates.field_updates:
                    address_parts = [
                        contact_updates.field_updates.get("address1", ""),
                        contact_updates.field_updates.get("city", ""),
                        contact_updates.field_updates.get("state", ""),
                        contact_updates.field_updates.get("postal_code", "")
                    ]
                    full_address = ", ".join(filter(None, address_parts))
                    response_content = f"✅ I've successfully updated your address to {full_address}."
            else:
                response_content = f"❌ I wasn't able to update your information: {result.get('error', 'Unknown error')}. Please try again."
            
            # Queue response message
            message_to_send = MessageToSend(
                recipient=customer_data.phone,
                content=response_content,
                channel=state["channel"]
            )
            state["messages_to_send"].append(message_to_send)
            
        except Exception as e:
            logger.error(f"CRM sync failed: {e}")
            state["errors"].append(f"CRM sync failed: {str(e)}")
            
            # Queue error message
            error_message = MessageToSend(
                recipient=customer_data.phone,
                content="I had trouble updating your information. Please try again or contact us directly.",
                channel=state["channel"]
            )
            state["messages_to_send"].append(error_message)
        
        state["next_action"] = "send_message"
        return state


# Example: Message Sending Agent
class MessageSendingAgent(OptimalBaseAgent):
    """Handles all outbound messaging"""
    
    def __init__(self):
        super().__init__("message_sending")
    
    def _validate_inputs(self, state: OptimalAgentState) -> bool:
        return len(state.get("messages_to_send", [])) > 0
    
    async def _process(self, state: OptimalAgentState) -> OptimalAgentState:
        messages_to_send = state["messages_to_send"]
        
        for message in messages_to_send:
            try:
                # Use GHL integration to send message
                from ..integrations.ghl_integration import GHLIntegration
                from ..core.crm_config import get_crm_config
                
                ghl_config = get_crm_config("ghl", "tennessee_standard")
                ghl_integration = GHLIntegration(ghl_config)
                
                await ghl_integration.authenticate()
                
                # Find contact by phone to get contact ID
                contacts = await ghl_integration.search_contacts({"phone": message.recipient})
                if contacts:
                    contact_id = contacts[0]["id"]
                    await ghl_integration.send_message(contact_id, message.content)
                    logger.info(f"✅ Message sent to {message.recipient}: {message.content[:50]}...")
                else:
                    logger.warning(f"Contact not found for {message.recipient}")
                    
            except Exception as e:
                logger.error(f"Failed to send message to {message.recipient}: {e}")
                state["errors"].append(f"Message send failed: {str(e)}")
        
        state["next_action"] = "complete"
        state["completed"] = True
        return state
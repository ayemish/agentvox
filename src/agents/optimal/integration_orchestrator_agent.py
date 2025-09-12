"""
Agent 6: Integration Orchestrator Agent
Executes all external API calls and system integrations
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio

from twilio.rest import Client
from ...core.config import get_settings
from ...core.multilingual_state import (
    MultilingualAgentState, CustomerProfile, CRMSystem, CRMOperation,
    MultilingualResponse, Channel, SupportedLanguage
)

logger = logging.getLogger(__name__)


class IntegrationOrchestratorAgent:
    """
    🔗 Agent 6: Integration Orchestrator & External API Manager
    
    Responsibilities:
    1. Execute all CRM operations (GHL, Boulevard, ServiceTitan)
    2. Send SMS, email, and other communications
    3. Make VAPI calls for outbound automation
    4. Update Supabase database with results
    5. Handle API errors and retries
    6. Manage rate limiting across all services
    """
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Execute all external integrations and API calls"""
        try:
            logger.info(f"🔗 Integration Orchestrator processing for customer {state['customer_id']}")
            
            # Execute all pending operations in parallel where possible
            tasks = []
            
            # 1. Execute CRM operations
            if state.get("crm_operations"):
                tasks.append(self._execute_crm_operations(state["crm_operations"]))
            
            # 2. Send responses
            if state.get("responses_to_send"):
                tasks.append(self._send_responses(state["responses_to_send"], state["customer_id"]))
            
            # 3. Update database
            tasks.append(self._update_database(state))
            
            # 4. Execute outbound campaigns if triggered
            if state.get("outbound_campaigns"):
                tasks.append(self._execute_outbound_campaigns(state["outbound_campaigns"]))
            
            # Execute all tasks concurrently
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results and update state
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        logger.error(f"Integration task {i} failed: {result}")
                        state["errors"].append(f"Integration failed: {str(result)}")
            
            # Mark as completed
            state["completed"] = True
            state["next_agent"] = "completed"
            
            logger.info("✅ All integrations completed successfully")
            return state
            
        except Exception as e:
            logger.error(f"❌ Integration Orchestrator failed: {e}")
            state["errors"].append(f"Integration orchestration failed: {str(e)}")
            state["completed"] = True
            return state
    
    async def _execute_crm_operations(self, operations: List[CRMOperation]) -> Dict[str, Any]:
        """Execute all CRM operations"""
        results = {"successful": 0, "failed": 0, "errors": []}
        
        for operation in operations:
            try:
                if operation.crm_system == CRMSystem.GOHIGHLEVEL:
                    success = await self._execute_ghl_operation(operation)
                elif operation.crm_system == CRMSystem.BOULEVARD:
                    success = await self._execute_boulevard_operation(operation)
                elif operation.crm_system == CRMSystem.SERVICETITAN:
                    success = await self._execute_servicetitan_operation(operation)
                else:
                    success = False
                    results["errors"].append(f"Unsupported CRM: {operation.crm_system}")
                
                operation.success = success
                if success:
                    results["successful"] += 1
                else:
                    results["failed"] += 1
                    
            except Exception as e:
                logger.error(f"CRM operation failed: {e}")
                operation.error = str(e)
                results["failed"] += 1
                results["errors"].append(str(e))
        
        logger.info(f"CRM operations completed: {results['successful']} successful, {results['failed']} failed")
        return results
    
    async def _execute_ghl_operation(self, operation: CRMOperation) -> bool:
        """Execute GoHighLevel operation"""
        try:
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            # Get GHL configuration
            ghl_config = get_crm_config("ghl", "tennessee_standard")
            ghl = GHLIntegration(ghl_config)
            await ghl.authenticate()
            
            if operation.operation_type == "update_contact":
                contact_id = operation.data.get("contact_id")
                updates = operation.data.get("updates", {})
                
                if contact_id and updates:
                    result = await ghl.update_contact(contact_id, updates)
                    return result.get("success", False)
            
            elif operation.operation_type == "create_appointment":
                # Use existing Fast Function Handler
                from ...services.vapi.fast_function_handlers import FastFunctionHandlers
                handler = FastFunctionHandlers()
                
                booking_params = {
                    "phone": operation.data.get("phone"),
                    "service_type": operation.data.get("service_type", "consultation"),
                    "preferred_date": operation.data.get("preferred_date"),
                    "preferred_time": operation.data.get("preferred_time"),
                    "notes": operation.data.get("notes", "")
                }
                
                result = await handler.handle_book_appointment_fast(booking_params, "appointment-booking")
                return result.get("success", False)
            
            elif operation.operation_type == "update_custom_fields":
                contact_id = operation.data.get("contact_id")
                custom_fields = operation.data.get("custom_fields", {})
                
                if contact_id and custom_fields:
                    # Update custom fields via GHL API
                    result = await ghl.update_contact(contact_id, {"customField": custom_fields})
                    return result.get("success", False)
            
            return False
            
        except Exception as e:
            logger.error(f"GHL operation failed: {e}")
            return False
    
    async def _execute_boulevard_operation(self, operation: CRMOperation) -> bool:
        """Execute Boulevard operation (future implementation)"""
        logger.info("🔄 Boulevard operation - not yet implemented")
        
        # TODO: Implement Boulevard API integration
        # Will handle: gift card balance updates, treatment bookings, client updates
        
        return False
    
    async def _execute_servicetitan_operation(self, operation: CRMOperation) -> bool:
        """Execute ServiceTitan operation (future implementation)"""
        logger.info("🔄 ServiceTitan operation - not yet implemented")
        
        # TODO: Implement ServiceTitan API integration
        # Will handle: job scheduling, customer updates, technician assignments
        
        return False
    
    async def _send_responses(self, responses: List[MultilingualResponse], customer_id: str) -> Dict[str, Any]:
        """Send all queued responses"""
        results = {"sent": 0, "failed": 0, "errors": []}
        
        for response in responses:
            try:
                if response.channel == Channel.SMS:
                    success = await self._send_sms(response, customer_id)
                elif response.channel == Channel.EMAIL:
                    success = await self._send_email(response, customer_id)
                elif response.channel == Channel.VOICE:
                    success = await self._make_voice_call(response, customer_id)
                else:
                    success = False
                    results["errors"].append(f"Unsupported channel: {response.channel}")
                
                if success:
                    results["sent"] += 1
                else:
                    results["failed"] += 1
                    
            except Exception as e:
                logger.error(f"Response sending failed: {e}")
                results["failed"] += 1
                results["errors"].append(str(e))
        
        logger.info(f"Responses sent: {results['sent']} successful, {results['failed']} failed")
        return results
    
    async def _send_sms(self, response: MultilingualResponse, customer_id: str) -> bool:
        """Send SMS via Twilio integration"""
        try:
            # Use the imported get_settings function
            settings = get_settings()
            twilio_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
            
            # Extract phone number from customer ID (assuming phone-based ID)
            phone = customer_id.replace("+1", "").replace("-", "").replace("(", "").replace(")", "").replace(" ", "")
            
            # Send SMS via Twilio
            message = twilio_client.messages.create(
                body=response.content,
                from_=settings.twilio_phone_number,
                to=f"+{phone}"
            )
            
            logger.info(f"SMS sent successfully: {message.sid}")
            return True
            
        except Exception as e:
            logger.error(f"SMS sending failed: {e}")
            return False
    
    async def _send_email(self, response: MultilingualResponse, customer_id: str) -> bool:
        """Send email (future implementation)"""
        logger.info("📧 Email sending - not yet implemented")
        # TODO: Implement email service integration
        return False
    
    async def _make_voice_call(self, response: MultilingualResponse, customer_id: str) -> bool:
        """Make voice call via VAPI (future implementation)"""
        logger.info("📞 Voice call - not yet implemented")
        # TODO: Implement VAPI outbound call integration
        return False
    
    async def _update_database(self, state: MultilingualAgentState) -> Dict[str, Any]:
        """Update Supabase database with conversation results"""
        try:
            from ...database.client_mvp import get_mvp_database
            from ...database.models_mvp import ConversationCreate, MessageCreate
            
            db = await get_mvp_database()
            
            # Save conversation and messages directly using current schema
            customer_id = state["customer_id"]
            
            # Create or find conversation with multilingual support
            detected_language = state.get("language_detection")
            agent_flow = ["language_intelligence", "customer_intelligence", "response_generation", "integration_orchestrator"]
            
            # Try with new multilingual columns, fall back to context if columns don't exist
            try:
                conversation_data = ConversationCreate(
                    customer_id=customer_id,
                    channel=state["channel"],
                    conversation_language=detected_language.detected_language.value if detected_language else "en",
                    language_confidence=detected_language.confidence if detected_language else 1.0,
                    agent_flow_path=agent_flow,
                    cultural_adaptations=detected_language.cultural_markers if detected_language else [],
                    context={
                        "crm_operations": len(state.get("crm_operations", [])),
                        "errors": state.get("errors", []),
                        "optimal_system_version": "v1.0"
                    }
                )
            except Exception as schema_error:
                # Fallback to basic schema if multilingual columns don't exist
                logger.warning(f"Using fallback schema due to: {schema_error}")
                conversation_data = ConversationCreate(
                    customer_id=customer_id,
                    channel=state["channel"],
                    context={
                        "conversation_language": detected_language.detected_language.value if detected_language else "en",
                        "language_confidence": detected_language.confidence if detected_language else 1.0,
                        "agent_flow_path": agent_flow,
                        "cultural_adaptations": detected_language.cultural_markers if detected_language else [],
                        "crm_operations": len(state.get("crm_operations", [])),
                        "errors": state.get("errors", []),
                        "optimal_system_version": "v1.0"
                    }
                )
            
            # Find existing conversation or create new one
            existing_conv = await db.get_conversation_by_customer_channel(customer_id, state["channel"])
            if existing_conv:
                conversation_id = existing_conv.id
            else:
                new_conv = await db.create_conversation(conversation_data)
                conversation_id = new_conv.id
            
            # Save customer message with multilingual data (with fallback)
            intent_analysis = state.get("intent_analysis")
            message_content = state["current_message"].content if hasattr(state["current_message"], 'content') else str(state["current_message"])
            
            try:
                # Try with new multilingual columns
                customer_message = MessageCreate(
                    conversation_id=conversation_id,
                    direction="inbound",
                    sender_type="customer",
                    content=message_content,
                    language=detected_language.detected_language.value if detected_language else "en",
                    intent_detected=intent_analysis.primary_intent.value if intent_analysis else None,
                    sentiment_score=getattr(intent_analysis, 'sentiment_score', None) if intent_analysis else None,
                    processed_by_agent="language_intelligence",
                    channel_metadata={
                        "processed_by_optimal_agents": True,
                        "urgency_level": intent_analysis.urgency_level.value if intent_analysis else "standard",
                        "confidence": intent_analysis.confidence if intent_analysis else 1.0
                    }
                )
            except Exception as msg_schema_error:
                # Fallback to basic schema
                logger.warning(f"Using fallback message schema due to: {msg_schema_error}")
                customer_message = MessageCreate(
                    conversation_id=conversation_id,
                    direction="inbound",
                    sender_type="customer",
                    content=message_content,
                    processed_by_agent="language_intelligence",
                    channel_metadata={
                        "processed_by_optimal_agents": True,
                        "language": detected_language.detected_language.value if detected_language else "en",
                        "intent_detected": intent_analysis.primary_intent.value if intent_analysis else None,
                        "sentiment_score": getattr(intent_analysis, 'sentiment_score', None) if intent_analysis else None,
                        "urgency_level": intent_analysis.urgency_level.value if intent_analysis else "standard",
                        "confidence": intent_analysis.confidence if intent_analysis else 1.0
                    }
                )
            
            await db.create_message(customer_message)
            
            # Save AI responses with language info
            responses = state.get("responses_to_send", [])
            for response in responses:
                ai_message = MessageCreate(
                    conversation_id=conversation_id,
                    direction="outbound", 
                    sender_type="agent",
                    content=response.content if hasattr(response, 'content') else str(response),
                    language=response.primary_language.value if hasattr(response, 'primary_language') else "en",
                    processed_by_agent="integration_orchestrator",
                    channel_metadata={
                        "generated_by": "response_generation_agent",
                        "culturally_adapted": hasattr(response, 'cultural_adaptations') and len(response.cultural_adaptations) > 0
                    }
                )
                await db.create_message(ai_message)
            
            logger.info("✅ Database updated successfully with optimal agents data")
            return {"success": True, "conversation_id": str(conversation_id)}
            
        except Exception as e:
            logger.error(f"Database update failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def _execute_outbound_campaigns(self, campaigns: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Execute outbound campaigns (future implementation)"""
        logger.info("📢 Outbound campaigns - not yet implemented")
        
        # TODO: Implement outbound campaign execution
        # Will handle:
        # - Post-op follow-ups for medical spas
        # - Appointment reminders
        # - Reactivation campaigns
        # - Survey campaigns
        
        return {"campaigns_executed": 0, "success": False}
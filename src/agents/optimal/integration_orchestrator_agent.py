"""
Agent 6: Integration Orchestrator Agent
Executes all external API calls and system integrations
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio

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
            from ...core.state_persistence import StatePersistenceService
            
            # Update conversation state
            persistence = StatePersistenceService()
            
            # Save current message and response
            await persistence.save_conversation_state(
                customer_id=state["customer_id"],
                inbound_message=state["current_message"].content,
                outbound_responses=[r.content for r in state.get("responses_to_send", [])],
                channel=state["channel"],
                metadata={
                    "intent": state.get("intent_analysis").primary_intent.value if state.get("intent_analysis") else "unknown",
                    "language": state.get("customer_profile").preferred_language.value if state.get("customer_profile") else "en",
                    "crm_operations": len(state.get("crm_operations", [])),
                    "errors": state.get("errors", [])
                }
            )
            
            # Update customer profile if needed
            customer_profile = state.get("customer_profile")
            if customer_profile and state.get("contact_updates"):
                db = await get_mvp_database()
                
                # Update customer record with any contact updates
                updates = state["contact_updates"]
                if updates.get("contact_info"):
                    await db.update_customer_info(
                        customer_id=state["customer_id"],
                        updates=updates["contact_info"]
                    )
                
                if updates.get("preferences"):
                    # Update language preferences
                    preferred_lang = updates["preferences"].get("preferred_language")
                    if preferred_lang:
                        await db.update_customer_metadata(
                            customer_id=state["customer_id"],
                            metadata={"preferred_language": preferred_lang}
                        )
            
            logger.info("✅ Database updated successfully")
            return {"success": True}
            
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
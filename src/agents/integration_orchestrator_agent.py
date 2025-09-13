"""
Agent 6: Integration Orchestrator Agent
Executes all external API calls and system integrations
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio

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
    
    def __init__(self):
        self._current_state = None
    
    async def __call__(self, state: MultilingualAgentState) -> MultilingualAgentState:
        """Execute all external integrations and API calls"""
        try:
            logger.info(f"🔗 Integration Orchestrator processing for customer {state['customer_id']}")
            
            # Store current state for access by other methods
            self._current_state = state
            
            # Execute all pending operations in parallel where possible
            tasks = []
            
            # 1. Execute CRM operations
            if state.get("crm_operations"):
                tasks.append(self._execute_crm_operations(state["crm_operations"], state.get("client_id", "tennessee_standard")))
            
            # 2. Send responses
            if state.get("responses_to_send"):
                tasks.append(self._send_responses(state["responses_to_send"], state["customer_id"], state.get("client_id", "tennessee_standard")))
            
            # 3. Process voice call records (transcript + summary notes)
            current_message = state.get("current_message")
            logger.info(f"📞 Voice call check - Channel: {state.get('channel')}, Message type: {type(current_message)}")
            if current_message:
                logger.info(f"📞 Message has metadata: {hasattr(current_message, 'metadata')}")
                if hasattr(current_message, 'metadata'):
                    logger.info(f"📞 Full metadata dict: {current_message.metadata}")
                    logger.info(f"📞 Metadata call_id: {current_message.metadata.get('call_id')}")
                    logger.info(f"📞 Metadata keys: {list(current_message.metadata.keys())}")
            
            if (state.get("channel") == "voice" and 
                current_message and 
                hasattr(current_message, 'metadata') and 
                current_message.metadata.get("call_id")):
                logger.info(f"📞 Adding call record processing task for call_id: {current_message.metadata.get('call_id')}")
                tasks.append(self._process_call_record(state))
            else:
                logger.warning(f"📞 Call record processing skipped - Channel: {state.get('channel')}, Message: {current_message is not None}, Has metadata: {hasattr(current_message, 'metadata') if current_message else False}")
            
            # 4. Update database
            tasks.append(self._update_database(state))
            
            # 5. Execute outbound campaigns if triggered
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
    
    async def _execute_crm_operations(self, operations: List[CRMOperation], client_id: str) -> Dict[str, Any]:
        """Execute all CRM operations"""
        results = {"successful": 0, "failed": 0, "errors": []}
        
        for operation in operations:
            try:
                # Ensure client_id is in operation data
                if not operation.data.get("client_id"):
                    operation.data["client_id"] = client_id
                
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
            
            # Get client_id from operation data or default
            client_id = operation.data.get("client_id", "tennessee_standard")
            
            # Get GHL configuration
            ghl_config = get_crm_config("ghl", client_id)
            
            # Use async context manager to ensure proper cleanup
            async with GHLIntegration(ghl_config) as ghl:
                await ghl.authenticate()
                
                if operation.operation_type == "update_contact":
                    contact_id = operation.data.get("contact_id")
                    updates = operation.data.get("updates", {})
                    
                    # Validate contact_id before attempting operation
                    if not contact_id or contact_id in ["unknown", ""]:
                        logger.error(f"Invalid contact_id '{contact_id}' for update_contact operation")
                        return False
                    
                    if contact_id and updates:
                        result = await ghl.update_contact(contact_id, updates)
                        return result.get("success", False)
                
                elif operation.operation_type == "create_appointment":
                    # Use existing Fast Function Handler
                    from ...services.vapi.fast_function_handlers import FastVAPIFunctionHandler
                    async with FastVAPIFunctionHandler() as handler:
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
                    
                    # Validate contact_id before attempting operation
                    if not contact_id or contact_id in ["unknown", ""]:
                        logger.error(f"Invalid contact_id '{contact_id}' for update_custom_fields operation")
                        return False
                    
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
    
    async def _send_responses(self, responses: List[MultilingualResponse], customer_id: str, client_id: str) -> Dict[str, Any]:
        """Send all queued responses"""
        results = {"sent": 0, "failed": 0, "errors": []}
        
        for response in responses:
            try:
                # Ensure client_id is in response metadata
                if not hasattr(response, 'metadata'):
                    response.metadata = {}
                response.metadata['client_id'] = client_id
                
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
        """Send SMS via GoHighLevel integration"""
        return await self._send_ghl_message(response, customer_id, "SMS")
    
    async def _send_email(self, response: MultilingualResponse, customer_id: str) -> bool:
        """Send email via GoHighLevel integration"""
        return await self._send_ghl_message(response, customer_id, "Email")
    
    async def _make_voice_call(self, response: MultilingualResponse, customer_id: str) -> bool:
        """Make voice call via VAPI (future implementation)"""
        logger.info("📞 Voice call - not yet implemented")
        # TODO: Implement VAPI outbound call integration
        return False
    
    async def _send_ghl_message(self, response: MultilingualResponse, customer_id: str, channel: str) -> bool:
        """Universal message sender via GoHighLevel for all channels"""
        try:
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            # Validate customer_id before attempting to send
            if not customer_id or customer_id in ["unknown", ""]:
                logger.error(f"Invalid customer_id '{customer_id}' - cannot send {channel} message")
                return False
            
            # Get client_id from response metadata or default
            client_id = getattr(response, 'metadata', {}).get('client_id', 'tennessee_standard')
            
            # Get GHL configuration
            ghl_config = get_crm_config("ghl", client_id)
            
            # Use async context manager to ensure proper cleanup
            async with GHLIntegration(ghl_config) as ghl:
                await ghl.authenticate()
                
                # Map channel names to GHL channel types
                ghl_channel_map = {
                    "SMS": "SMS",
                    "Email": "Email", 
                    "VOICE": "Call",
                    "WEBSITE_CHAT": "GMB",  # Website chat through GMB
                    "FACEBOOK_DM": "FB",
                    "INSTAGRAM_DM": "IG",
                    "WEBCHAT": "GMB"
                }
                
                ghl_channel = ghl_channel_map.get(channel.upper(), "SMS")
                
                # Send message via GHL
                result = await ghl.send_message(
                    contact_id=customer_id,
                    message=response.content,
                    channel_type=ghl_channel
                )
                
                if result and result.get("success"):
                    logger.info(f"GHL {channel} sent successfully to contact {customer_id}")
                    return True
                else:
                    logger.error(f"GHL {channel} failed: {result}")
                    return False
            
        except Exception as e:
            logger.error(f"GHL {channel} sending failed: {e}")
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
            
            # Safely extract language info
            if detected_language and hasattr(detected_language, 'detected_language'):
                conv_language = detected_language.detected_language.value
                lang_confidence = detected_language.confidence
                cultural_markers = getattr(detected_language, 'cultural_markers', [])
            elif isinstance(detected_language, dict):
                conv_language = detected_language.get("detected_language", "en")
                lang_confidence = detected_language.get("confidence", 1.0)
                cultural_markers = detected_language.get("cultural_markers", [])
            else:
                conv_language = "en"
                lang_confidence = 1.0
                cultural_markers = []
            
            # Try with new multilingual columns, fall back to context if columns don't exist
            try:
                conversation_data = ConversationCreate(
                    customer_id=customer_id,
                    channel=state["channel"],
                    conversation_language=conv_language,
                    language_confidence=lang_confidence,
                    agent_flow_path=agent_flow,
                    cultural_adaptations=cultural_markers,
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
                        "conversation_language": conv_language,
                        "language_confidence": lang_confidence,
                        "agent_flow_path": agent_flow,
                        "cultural_adaptations": cultural_markers,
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
                    language=conv_language,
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
                        "language": conv_language,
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
    
    async def _process_call_record(self, state: MultilingualAgentState) -> Dict[str, Any]:
        """Process voice call record - create comprehensive call notes in GHL"""
        try:
            logger.info(f"📞 Processing call record for customer {state['customer_id']}")
            
            # Extract call data from state
            current_message = state.get("current_message")
            if current_message and hasattr(current_message, 'metadata'):
                call_id = current_message.metadata.get("call_id", "unknown")
                summary = current_message.metadata.get("summary", "")
                structured_data = current_message.metadata.get("structured_data", {})
                transcript = current_message.content if hasattr(current_message, 'content') else ""
            else:
                call_id = "unknown"
                summary = ""
                structured_data = {}
                transcript = ""
            
            # Get AI analysis from the flow (if available from previous agents)
            ai_reasoning = state.get("analysis_notes", "Post-call processing completed by AI agents")
            
            # Get customer profile information
            customer_profile = state.get("customer_profile")
            if not customer_profile or not customer_profile.ghl_contact_id:
                logger.warning(f"No GHL contact ID found for customer {state['customer_id']}")
                return {"success": False, "reason": "No GHL contact ID found"}
            
            # Create comprehensive call notes in the same format as before
            from datetime import datetime
            call_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            call_notes = f"""=== CALL RECORD - {call_date} ===
Call ID: {call_id}

FLOWBOTS ANALYSIS:
{ai_reasoning}

FLOWBOTS SUMMARY:
{summary}

FULL TRANSCRIPT:
{transcript}

=== END CALL RECORD ===
"""
            
            # Create the note in GHL using context manager
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            # Get client_id from state or default
            client_id = state.get("client_id", "tennessee_standard")
            
            ghl_config = get_crm_config("ghl", client_id)
            
            async with GHLIntegration(ghl_config) as ghl:
                await ghl.authenticate()
                
                # Create the call record note
                result = await ghl.create_contact_note(
                    customer_profile.ghl_contact_id,
                    call_notes
                )
                
                # Also update contact with basic call info
                await ghl.update_contact(
                    customer_profile.ghl_contact_id,
                    {
                        "last_call_date": call_date,
                        "last_call_summary": summary[:200] if summary else "Voice call completed"
                    }
                )
            
            # Generate and send follow-up SMS
            sms_result = await self._send_post_call_sms(state, summary, call_id)
            
            logger.info(f"✅ Call record created successfully for call {call_id}")
            return {
                "success": True,
                "call_id": call_id,
                "note_created": True,
                "contact_updated": True,
                "sms_sent": sms_result.get("success", False),
                "sms_message": sms_result.get("message", "")
            }
            
        except Exception as e:
            logger.error(f"❌ Failed to process call record: {e}")
            return {"success": False, "error": str(e)}
    
    async def _send_post_call_sms(self, state: MultilingualAgentState, summary: str, call_id: str) -> Dict[str, Any]:
        """Generate and send intelligent follow-up SMS based on call outcome"""
        try:
            logger.info(f"📱 Generating post-call SMS for call {call_id}")
            
            # Get customer profile information
            customer_profile = state.get("customer_profile")
            if not customer_profile or not customer_profile.ghl_contact_id:
                logger.warning("No customer profile found for SMS - skipping")
                return {"success": False, "reason": "No customer profile"}
            
            # Extract call information for SMS generation
            current_message = state.get("current_message")
            structured_data = {}
            if current_message and hasattr(current_message, 'metadata'):
                structured_data = current_message.metadata.get("structured_data", {})
            appointment_info = structured_data.get("appointment", {})
            service_request = structured_data.get("service_request", {})
            customer_name = customer_profile.first_name or "there"
            
            # Generate intelligent follow-up message based on call outcome
            from ...core.llm_factory import get_llm_for_agent
            client_id = state.get("client_id", "tennessee_standard")
            llm = get_llm_for_agent("integration_orchestrator", temperature=0.3, client_id=client_id)
            
            # Get client-specific business info for personalized SMS
            from ...core.client_config import get_client_config
            client_config = get_client_config(client_id)
            business_name = client_config.business_name
            business_phone = client_config.phone
            
            # Build context for AI SMS generation with stricter limits
            sms_prompt = f"""Generate a follow-up SMS for {business_name} after this plumbing call.

STRICT REQUIREMENTS:
- MAXIMUM 155 characters (SMS must fit in single message)
- Count every character including spaces
- Professional but concise
- Include next steps based on call outcome

Customer: {customer_name}
Service: {service_request.get('problem_description', 'Plumbing service')}
Summary: {summary[:100]}

Appointment Status:
{f"✓ Scheduled {appointment_info.get('scheduled_date', '')} at {appointment_info.get('scheduled_time', '')}" if appointment_info.get('scheduled_date') else "⏳ Follow-up needed"}

EXAMPLES (all under 155 chars):
- "Hi {customer_name}! Thanks for calling {business_name}. Your drain repair is scheduled Mon 2pm. Questions? {business_phone}"
- "Hi {customer_name}! We'll send estimate for water heater replacement by email today. Call {business_phone} with questions."
- "Hi {customer_name}! Emergency leak repair completed! Invoice emailed. Thanks for choosing {business_name}!"

Generate ONE SMS message under 155 characters:"""

            # Generate SMS using AI with client-specific model/temperature
            from langchain_core.messages import HumanMessage
            response = await llm.ainvoke([HumanMessage(content=sms_prompt)])
            sms_message = response.content.strip().replace('"', '').replace("'", "")
            
            # Clean up any extra formatting
            sms_message = sms_message.replace('\n', ' ').replace('  ', ' ').strip()
            
            # Validate length and provide fallback
            if len(sms_message) > 155:
                # Fallback to simple template if AI generated too long
                logger.warning(f"AI generated SMS too long ({len(sms_message)} chars): {sms_message}")
                
                if appointment_info.get('scheduled_date'):
                    sms_message = f"Hi {customer_name}! {business_name} appt confirmed {appointment_info.get('scheduled_date')} {appointment_info.get('scheduled_time', '')}. Questions? {business_phone}"
                else:
                    sms_message = f"Hi {customer_name}! Thanks for calling {business_name}. We'll follow up soon. Questions? {business_phone}"
                
                # Final safety check
                if len(sms_message) > 155:
                    sms_message = sms_message[:152] + "..."
            
            logger.info(f"Generated SMS: {sms_message}")
            
            # Send SMS via GHL
            from ...integrations.ghl_integration import GHLIntegration
            from ...core.crm_config import get_crm_config
            
            # Get client_id from state or default
            client_id = state.get("client_id", "tennessee_standard")
            
            ghl_config = get_crm_config("ghl", client_id)
            
            async with GHLIntegration(ghl_config) as ghl:
                await ghl.authenticate()
                
                # Send the SMS
                result = await ghl.send_message(
                    contact_id=customer_profile.ghl_contact_id,
                    message=sms_message,
                    channel_type="SMS"
                )
                
                if result and result.get("success"):
                    logger.info(f"✅ Post-call SMS sent successfully to {customer_name}")
                    return {
                        "success": True,
                        "message": sms_message,
                        "contact_id": customer_profile.ghl_contact_id
                    }
                else:
                    logger.error(f"❌ Failed to send post-call SMS: {result}")
                    return {"success": False, "error": "SMS send failed", "message": sms_message}
                    
        except Exception as e:
            logger.error(f"❌ Post-call SMS generation failed: {e}")
            return {"success": False, "error": str(e)}
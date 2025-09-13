"""
VAPI Webhook Endpoints

Handles all incoming webhooks from VAPI including:
- Call started/ended events
- Function calls during conversations
- Real-time call state updates
"""

import logging
from typing import Dict, Any
from datetime import datetime

from fastapi import APIRouter, Request, BackgroundTasks, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks/vapi", tags=["vapi"])


@router.post("/call-started")
async def vapi_call_started(request: Request, background_tasks: BackgroundTasks):
    """Handle VAPI call started webhook"""
    try:
        webhook_data = await request.json()
        call_id = webhook_data.get("call", {}).get("id")
        phone_number = webhook_data.get("call", {}).get("customer", {}).get("number")
        
        logger.info(f"VAPI call started: {call_id} from {phone_number}")
        
        # Auto-lookup caller information for personalized experience
        background_tasks.add_task(auto_lookup_caller_info, call_id, phone_number, webhook_data)
        
        # Initialize call tracking in Supabase
        background_tasks.add_task(initialize_call_tracking, call_id, phone_number, webhook_data)
        
        return {"status": "received", "call_id": call_id}
        
    except Exception as e:
        logger.error(f"VAPI call started webhook failed: {e}")
        return {"status": "error", "message": str(e)}


@router.post("/call-ended")
async def vapi_call_ended(request: Request, background_tasks: BackgroundTasks):
    """Handle VAPI call ended webhook - process transcript and update CRM"""
    try:
        webhook_data = await request.json()
        call_data = webhook_data.get("call", {})
        call_id = call_data.get("id")
        transcript = call_data.get("transcript", "")
        summary = call_data.get("summary", "")
        
        logger.info(f"VAPI call ended: {call_id}")
        logger.info(f"Transcript length: {len(transcript)} characters")
        logger.info(f"Summary length: {len(summary)} characters") 
        logger.info(f"Transcript preview: {transcript[:200]}...")
        
        # Process call completion in background
        background_tasks.add_task(process_completed_call, call_id, transcript, summary, webhook_data)
        
        return {"status": "received", "call_id": call_id}
        
    except Exception as e:
        logger.error(f"VAPI call ended webhook failed: {e}")
        return {"status": "error", "message": str(e)}


@router.post("/function-call")
async def vapi_function_call(request: Request, background_tasks: BackgroundTasks):
    """Handle VAPI function calls - real-time CRM operations during call"""
    import json
    try:
        webhook_data = await request.json()
        
        # Let's log the entire webhook data to see what VAPI is actually sending
        logger.info(f"VAPI webhook received - full data: {webhook_data}")
        
        # VAPI sends tool calls in different formats - check all possibilities
        message = webhook_data.get("message", {})
        tool_calls = []
        
        # Check multiple possible locations for tool calls
        possible_locations = [
            message.get("toolCalls", []),           # Most common format
            message.get("toolCallList", []),        # Alternative format
            webhook_data.get("toolCalls", []),      # Root level
            webhook_data.get("toolCallList", []),   # Root level alternative
        ]
        
        for location in possible_locations:
            if location:
                tool_calls = location
                break
                
        # Also check for toolWithToolCallList format
        if not tool_calls and "toolWithToolCallList" in webhook_data:
            tool_with_calls = webhook_data.get("toolWithToolCallList", [])
            tool_calls = []
            for item in tool_with_calls:
                if "toolCall" in item:
                    tool_calls.append(item["toolCall"])
        
        call_id = webhook_data.get("call", {}).get("id", webhook_data.get("call_id", "unknown"))
        message_type = message.get("type") if message else webhook_data.get("type")
        
        # For end-of-call-report, call_id is nested differently
        if message_type == "end-of-call-report":
            call_id = message.get("call", {}).get("id") or webhook_data.get("call", {}).get("id", call_id)
        
        logger.info(f"VAPI tool-calls webhook: {len(tool_calls)} calls for call {call_id}")
        logger.info(f"Webhook data keys: {list(webhook_data.keys())}")
        logger.info(f"Message keys: {list(message.keys()) if message else 'No message'}")
        logger.info(f"Message type: {message_type}")
        logger.info(f"VAPI webhook processing v2.0 - using results array format")
        
        # Check if this is an end-of-call-report - route to AI agents for processing
        if message_type == "end-of-call-report":
            logger.info(f"Received end-of-call-report for call {call_id} - routing to AI agents")
            # Extract call data for AI processing
            background_tasks.add_task(process_end_of_call_report, call_id, webhook_data)
            return {"status": "received", "message": "end-of-call-report processed"}
        
        # Check if this is other status updates (not function calls)
        if message_type in ["status-update", "speech-update", "transcript"]:
            logger.info(f"Received {message_type} message for call {call_id} - ignoring")
            return {"status": "received", "message": f"{message_type} processed"}
        
        if not tool_calls:
            logger.warning(f"No tool calls found in webhook data - this may be a status update")
            logger.debug(f"Full webhook data: {webhook_data}")
            # Return empty results array for non-function-call messages
            return {"results": []}
        
        # Import client config resolution
        from ...core.client_config import resolve_client_from_assistant_id
        
        # Extract client_id from VAPI assistant metadata
        assistant_id = webhook_data.get("assistant", {}).get("id")
        client_id = resolve_client_from_assistant_id(assistant_id)
        
        # Fallback to tennessee_standard for MVP
        if not client_id:
            logger.warning(f"No client mapping for assistant {assistant_id}, using default")
            client_id = "tennessee_standard"
            
        logger.info(f"Processing webhook for client: {client_id}")
        
        # Import fast function handlers for real-time voice calls
        from ...services.vapi.fast_function_handlers import FastVAPIFunctionHandler
        
        # Use context manager to ensure proper cleanup
        async with FastVAPIFunctionHandler(client_id=client_id) as handler:
            # Handle multiple tool calls (VAPI can send multiple)
            results = []
            for tool_call in tool_calls:
                # VAPI can send tool calls in different formats - handle both
                function_name = None
                arguments = {}
                tool_call_id = tool_call.get("id", "unknown")
                
                # Format 1: tool_call has "function" object with "name" and "arguments"
                if "function" in tool_call:
                    function_data = tool_call.get("function", {})
                    function_name = function_data.get("name")
                    arguments = function_data.get("arguments", {})
                
                # Format 2: tool_call has "name" and "arguments" at root level
                elif "name" in tool_call:
                    function_name = tool_call.get("name")
                    arguments = tool_call.get("arguments", {})
                
                # Parse arguments - could be string or dict
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse arguments: {arguments}")
                        arguments = {}
                
                logger.info(f"Processing function: {function_name} with args: {arguments}")
                
                # Call the function handler
                result = await handler.handle_function_call(function_name, arguments, call_id)
                
                logger.info(f"Function {function_name} returned: {result}")
                
                # Format result for this tool call based on success
                if result.get("success", False):
                    # Successful function call - return the actual data as a single-line string
                    response_data = {k: v for k, v in result.items() if k != "success"}
                    # VAPI requires result to be a string, not an object
                    # Ensure no line breaks in the JSON string (VAPI requirement)
                    result_string = json.dumps(response_data, separators=(',', ':')) if response_data else "Success"
                    tool_result = {
                        "toolCallId": tool_call_id,
                        "result": result_string
                    }
                else:
                    # Failed function call - return error as single-line string
                    error_message = result.get("error", "Function failed")
                    # Ensure error message is a single line (remove any line breaks)
                    error_message = error_message.replace('\n', ' ').replace('\r', ' ')
                    tool_result = {
                        "toolCallId": tool_call_id, 
                        "error": error_message
                    }
                results.append(tool_result)
        
        # Return results in VAPI expected format
        # Always return in the results array format as per VAPI documentation
        return {"results": results}
        
    except Exception as e:
        logger.error(f"VAPI function call webhook failed: {e}")
        # Return error in VAPI format - still return HTTP 200 with error message
        return {"results": [{"toolCallId": "unknown", "error": f"Webhook processing failed: {str(e)}"}]}


# Background task functions
async def initialize_call_tracking(call_id: str, phone_number: str, webhook_data: Dict[str, Any]):
    """Initialize call tracking in database"""
    try:
        from ...database.client_mvp import get_mvp_database
        
        db = await get_mvp_database()
        
        # Create conversation record
        conversation_data = {
            "industry_key": "plumbing",  # Should be determined from VAPI assistant
            "customer_phone": phone_number,
            "channel": "voice",
            "current_phase": "qualification",
            "metadata": {
                "call_id": call_id,
                "vapi_webhook": webhook_data
            }
        }
        
        conversation_id = await db.create_conversation(conversation_data)
        
        logger.info(f"Initialized call tracking: {conversation_id} for call {call_id}")
        
    except Exception as e:
        logger.error(f"Failed to initialize call tracking for {call_id}: {e}")


async def auto_lookup_caller_info(call_id: str, phone_number: str, webhook_data: Dict[str, Any]):
    """Automatically look up caller information and update VAPI assistant with context"""
    try:
        if not phone_number:
            logger.info(f"No phone number available for call {call_id} - skipping auto lookup")
            return
            
        logger.info(f"Auto-looking up caller info for {phone_number} (call: {call_id})")
        
        # Use our fast function handler to lookup contact
        from ...services.vapi.fast_function_handlers import FastVAPIFunctionHandler
        handler = FastVAPIFunctionHandler()
        
        # Look up contact info
        contact_result = await handler.handle_get_contact_info_fast(
            {"phone": phone_number}, 
            call_id
        )
        
        if contact_result.get("success") and contact_result.get("contact", {}).get("found"):
            contact = contact_result["contact"]
            customer_name = f"{contact.get('first_name', '')} {contact.get('last_name', '')}".strip()
            
            logger.info(f"Found existing customer: {customer_name} for call {call_id}")
            
            # Look up their appointments
            appointments_result = await handler.handle_get_customer_appointments_fast(
                {"phone": phone_number},
                call_id
            )
            
            appointments = appointments_result.get("appointments", []) if appointments_result.get("success") else []
            
            # Build comprehensive caller context
            upcoming_appointment_info = ""
            if appointments:
                next_apt = appointments[0]  # Most recent upcoming
                upcoming_appointment_info = f"Upcoming appointment: {next_apt.get('service', 'Service')} on {next_apt.get('date')} at {next_apt.get('time')}"
            
            context_info = {
                "customer_name": customer_name,
                "is_existing_customer": True,
                "appointment_count": len(appointments),
                "customer_email": contact.get("email", ""),
                "last_service": contact.get("last_service", ""),
                "phone_number": phone_number,
                "upcoming_appointment_info": upcoming_appointment_info,
                "greeting_suggestion": f"Hi {customer_name.split()[0] if customer_name else 'there'}! Thanks for calling TN Standard."
            }
            
            logger.info(f"🎯 CALLER CONTEXT for {call_id}: {context_info}")
            
            # Store caller context in a way the AI can access it
            # For now, log it comprehensively so it's available for debugging
            
        else:
            logger.info(f"New customer calling from {phone_number} (call: {call_id})")
            
    except Exception as e:
        logger.error(f"Failed to auto-lookup caller info for {call_id}: {e}")


async def process_completed_call(call_id: str, transcript: str, summary: str, webhook_data: Dict[str, Any]):
    """Process completed call - route through optimal AI agent team for processing"""
    try:
        from ...core.optimal_langraph_flow import get_optimal_langraph_flow
        from ...core.multilingual_state import MultilingualAgentState
        from ...database.client_mvp import get_mvp_database
        
        db = await get_mvp_database()
        
        # Extract phone number from webhook data
        phone_number = webhook_data.get("call", {}).get("customer", {}).get("number", "")
        
        # Create proper MultilingualMessage object
        from ...core.multilingual_state import MultilingualMessage, MessageDirection, Channel, SupportedLanguage
        from datetime import datetime
        
        current_message = MultilingualMessage(
            content=transcript,
            detected_language=SupportedLanguage.ENGLISH,
            direction=MessageDirection.INBOUND,
            timestamp=datetime.now(),
            channel=Channel.VOICE,
            metadata={
                "call_id": call_id,
                "summary": summary
            }
        )
        
        # Create initial state for optimal flow with all required fields
        initial_state = MultilingualAgentState({
            # Required fields
            'customer_id': f"phone_{phone_number.replace('+', '').replace('-', '')}",
            'current_message': current_message,
            'channel': 'voice',
            
            # Optional fields with defaults
            'customer_profile': None,
            'conversation_history': [],
            'industry_catalog': None,
            'intent_analysis': None,
            'language_detection': None,
            'appointment_request': None,
            'contact_updates': None,
            'payment_operations': None,
            'crm_operations': [],
            'outbound_campaigns': [],
            'responses_to_send': [],
            'next_agent': 'language_intelligence',
            'completed': False,
            'requires_human_escalation': False,
            'errors': []
        })
        
        # Get optimal flow and process
        flow = get_optimal_langraph_flow()
        result = await flow.process_webhook({
            "call_id": call_id,
            "transcript": transcript,
            "summary": summary,
            "phone_number": phone_number,
            "channel": "voice"
        })
        
        logger.info(f"Processed completed call through optimal AI agents: {call_id}")
        
    except Exception as e:
        logger.error(f"Failed to process completed call {call_id}: {e}")


async def process_end_of_call_report(call_id: str, webhook_data: Dict[str, Any]):
    """Process end-of-call-report from VAPI - route to AI agents for post-call follow-up"""
    try:
        logger.info(f"Processing end-of-call-report for call {call_id}")
        
        # Import client config resolution
        from ...core.client_config import resolve_client_from_assistant_id
        
        # Extract client_id from VAPI assistant metadata
        assistant_id = webhook_data.get("assistant", {}).get("id") or webhook_data.get("message", {}).get("assistant", {}).get("id")
        client_id = resolve_client_from_assistant_id(assistant_id)
        
        # Fallback to tennessee_standard for MVP
        if not client_id:
            logger.warning(f"No client mapping for assistant {assistant_id}, using default")
            client_id = "tennessee_standard"
            
        logger.info(f"Processing end-of-call report for client: {client_id}")
        
        # Extract key data from the end-of-call-report 
        # Data can be at root level OR in message section - check both
        message = webhook_data.get("message", {})
        
        transcript = message.get("transcript") or webhook_data.get("transcript", "")
        summary = message.get("summary") or webhook_data.get("summary", "")
        analysis = message.get("analysis", {}) or webhook_data.get("analysis", {})
        structured_data = analysis.get("structuredData", {})
        
        # Ensure we have the most reliable call ID from the data itself
        actual_call_id = message.get("call", {}).get("id") or webhook_data.get("call", {}).get("id")
        logger.info(f"🔍 Call ID debug - Param: {call_id}, Extracted: {actual_call_id}")
        if actual_call_id:
            call_id = actual_call_id
        logger.info(f"🔍 Final call_id being used: {call_id}")
        
        # Extract customer information
        customer_info = structured_data.get("customer", {})
        phone_number = customer_info.get("phone", "").replace(" ", "")  # Remove spaces from phone
        
        # Extract GHL contact ID from the conversation tool call results
        # This is more reliable than using AI agents for simple extraction
        ghl_contact_id = None
        artifact_messages = webhook_data.get("message", {}).get("artifact", {}).get("messages", [])
        
        for msg in artifact_messages:
            if msg.get("role") == "tool_call_result":
                tool_name = msg.get("name")
                if tool_name in ["get_contact_info", "create_lead"]:
                    try:
                        import json
                        result = json.loads(msg.get("result", "{}"))
                        
                        # For get_contact_info - look for existing contact
                        if tool_name == "get_contact_info" and result.get("contact", {}).get("found"):
                            ghl_contact_id = result["contact"].get("ghl_contact_id")
                            logger.info(f"Found existing GHL contact ID from get_contact_info: {ghl_contact_id}")
                            break
                        
                        # For create_lead - look for newly created contact
                        elif tool_name == "create_lead" and result.get("contact_id"):
                            ghl_contact_id = result.get("contact_id")
                            logger.info(f"Found new GHL contact ID from create_lead: {ghl_contact_id}")
                            break
                            
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse tool call result: {e}")
                        continue
        
        # Fallback: If no GHL contact ID found, try looking up by phone using our fast handlers
        if not ghl_contact_id and phone_number:
            try:
                from ...services.vapi.fast_function_handlers import FastVAPIFunctionHandler
                async with FastVAPIFunctionHandler() as handler:
                    contact_result = await handler.handle_get_contact_info_fast(
                        {"phone": phone_number}, 
                        call_id
                    )
                    if contact_result.get("success") and contact_result.get("contact", {}).get("found"):
                        ghl_contact_id = contact_result["contact"].get("ghl_contact_id")
                        logger.info(f"Fallback: Found GHL contact ID via fast handler: {ghl_contact_id}")
            except Exception as e:
                logger.error(f"Fallback contact lookup failed: {e}")
        
        logger.info(f"End-of-call report - Call ID: {call_id}, Phone: {phone_number}, GHL ID: {ghl_contact_id}")
        logger.info(f"Transcript length: {len(transcript)} chars, Summary: {summary[:100]}...")
        
        # Route through optimal flow for post-call processing
        from ...core.optimal_langraph_flow import get_optimal_langraph_flow
        from ...core.multilingual_state import MultilingualAgentState
        
        # Create proper MultilingualMessage object
        from ...core.multilingual_state import MultilingualMessage, MessageDirection, Channel, SupportedLanguage
        from datetime import datetime
        
        # Create metadata for MultilingualMessage
        message_metadata = {
            "call_id": call_id,
            "summary": summary,
            "structured_data": structured_data
        }
        logger.info(f"🔍 Creating MultilingualMessage with metadata: {message_metadata}")
        
        current_message = MultilingualMessage(
            content=transcript,
            detected_language=SupportedLanguage.ENGLISH,
            direction=MessageDirection.INBOUND,
            timestamp=datetime.now(),
            channel=Channel.VOICE,
            metadata=message_metadata
        )
        
        logger.info(f"🔍 MultilingualMessage created - metadata check: {current_message.metadata.get('call_id')}")
        
        # Create initial state for optimal flow with all required fields
        initial_state = MultilingualAgentState({
            # Required fields
            'customer_id': f"phone_{phone_number.replace('+', '').replace('-', '')}" if phone_number else f"call_{call_id}",
            'current_message': current_message,
            'channel': 'voice',
            'client_id': client_id,  # Pass client_id to agents
            
            # Optional fields with defaults
            'customer_profile': None,
            'conversation_history': [],
            'industry_catalog': None,
            'intent_analysis': None,
            'language_detection': None,
            'appointment_request': None,
            'contact_updates': None,
            'payment_operations': None,
            'crm_operations': [],
            'outbound_campaigns': [],
            'responses_to_send': [],
            'next_agent': 'language_intelligence',
            'completed': False,
            'requires_human_escalation': False,
            'errors': []
        })
        
        # Process through optimal flow
        flow = get_optimal_langraph_flow()
        
        # Prepare webhook data with proper contact_id for optimal flow
        webhook_payload = {
            "call_id": call_id,
            "transcript": transcript,
            "summary": summary,
            "phone_number": phone_number,
            "channel": "voice",
            "structured_data": structured_data,
            "message": {"body": summary},  # Use summary as message body for processing
            "current_message": current_message,  # Pass the MultilingualMessage with preserved metadata
            "metadata": message_metadata  # Also pass metadata separately as fallback
        }
        
        # Use GHL contact ID if available, otherwise fallback to phone-based ID
        if ghl_contact_id:
            webhook_payload["contact_id"] = ghl_contact_id
        else:
            webhook_payload["contact_id"] = f"phone_{phone_number.replace('+', '').replace('-', '')}" if phone_number else f"call_{call_id}"
        
        result = await flow.process_webhook(webhook_payload)
        
        if result.get("success"):
            logger.info(f"Post-call follow-up completed for {call_id}: {result.get('actions_taken', [])}")
            
            # Update unified context after successful call processing
            await update_unified_context_for_voice_call(phone_number, {
                "call_id": call_id,
                "transcript": transcript,
                "summary": summary,
                "channel": "voice",
                "timestamp": datetime.utcnow().isoformat(),
                "structured_data": structured_data,
                "outcome": "completed"
            })
        else:
            logger.error(f"Post-call follow-up failed for {call_id}: {result.get('error')}")
        
    except Exception as e:
        logger.error(f"Failed to process end-of-call-report for {call_id}: {e}")


async def update_unified_context_for_voice_call(phone_number: str, call_data: Dict[str, Any]):
    """Update unified context after voice call completion"""
    try:
        if not phone_number:
            logger.warning("Cannot update unified context - no phone number provided")
            return
            
        from ...core.unified_context import UnifiedContextManager
        from ...database.client_mvp import get_mvp_database
        
        # Find customer by phone number
        db = await get_mvp_database()
        customer = await db.get_customer_by_phone("plumbing", phone_number.replace("+1", ""))
        
        if not customer:
            logger.warning(f"Customer not found for phone {phone_number} - cannot update unified context")
            return
            
        # Initialize unified context manager
        context_manager = UnifiedContextManager()
        
        # Prepare interaction data for context update
        interaction_data = {
            "channel": "voice",
            "type": "call_completed",
            "timestamp": call_data.get("timestamp"),
            "content": call_data.get("summary", ""),
            "metadata": {
                "call_id": call_data.get("call_id"),
                "transcript_length": len(call_data.get("transcript", "")),
                "structured_data": call_data.get("structured_data", {}),
                "outcome": call_data.get("outcome", "completed")
            }
        }
        
        # Update unified context
        updated_context = await context_manager.update_unified_context(
            customer.id, 
            interaction_data
        )
        
        logger.info(f"Updated unified context for customer {customer.id} after voice call {call_data.get('call_id')}")
        
    except Exception as e:
        logger.error(f"Failed to update unified context for voice call: {e}")

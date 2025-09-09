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
    try:
        webhook_data = await request.json()
        
        # VAPI sends tool-calls in message.toolCalls format
        message = webhook_data.get("message", {})
        tool_calls = message.get("toolCalls", [])
        call_id = webhook_data.get("call", {}).get("id", webhook_data.get("call_id", "unknown"))
        
        logger.info(f"VAPI tool-calls webhook: {len(tool_calls)} calls for call {call_id}")
        logger.info(f"Webhook data keys: {list(webhook_data.keys())}")
        logger.info(f"VAPI webhook processing v2.0 - using results array format")
        
        # Check if this is an end-of-call-report - route to AI agents for processing
        message_type = message.get("type")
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
            logger.error(f"No tool calls found in webhook data: {webhook_data}")
            return {"error": "No tool calls found"}
        
        # Import fast function handlers for real-time voice calls
        from ...services.vapi.fast_function_handlers import FastVAPIFunctionHandler
        handler = FastVAPIFunctionHandler()
        
        # Handle multiple tool calls (VAPI can send multiple)
        results = []
        for tool_call in tool_calls:
            function_data = tool_call.get("function", {})
            function_name = function_data.get("name")
            
            # Parse arguments - could be string or dict
            arguments = function_data.get("arguments", {})
            if isinstance(arguments, str):
                import json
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
                # Successful function call - return the actual data
                response_data = {k: v for k, v in result.items() if k != "success"}
                tool_result = {
                    "toolCallId": tool_call.get("id"),
                    "result": response_data
                }
            else:
                # Failed function call - return error
                tool_result = {
                    "toolCallId": tool_call.get("id"), 
                    "error": result.get("error", "Function failed")
                }
            results.append(tool_result)
        
        # Return results in VAPI expected format
        # Always return in the results array format as per VAPI documentation
        return {"results": results}
        
    except Exception as e:
        logger.error(f"VAPI function call webhook failed: {e}")
        return {"error": f"Webhook processing failed: {str(e)}"}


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


async def process_completed_call(call_id: str, transcript: str, summary: str, webhook_data: Dict[str, Any]):
    """Process completed call - route through AI agent team for processing"""
    try:
        from ...agents.master_orchestrator import MasterOrchestrator
        from ...database.client_mvp import get_mvp_database
        
        db = await get_mvp_database()
        
        # Prepare state for AI agent processing
        state = {
            "call_id": call_id,
            "transcript": transcript,
            "summary": summary,
            "duration": webhook_data.get("call", {}).get("duration", 0),
            "outcome": webhook_data.get("call", {}).get("outcome", "completed"),
            "raw_webhook_data": webhook_data,
            "source": "vapi_call_ended",
            "industry_key": "plumbing",  # Should be determined from call context
            "channel": "voice"
        }
        
        # Route through Master Orchestrator for AI agent processing
        orchestrator = MasterOrchestrator()
        result = await orchestrator.process(state)
        
        logger.info(f"Processed completed call through AI agents: {call_id}")
        
    except Exception as e:
        logger.error(f"Failed to process completed call {call_id}: {e}")


async def process_end_of_call_report(call_id: str, webhook_data: Dict[str, Any]):
    """Process end-of-call-report from VAPI - route to AI agents for post-call follow-up"""
    try:
        logger.info(f"Processing end-of-call-report for call {call_id}")
        
        # Extract key data from the end-of-call-report 
        # For end-of-call-report, data is at the root level, not in message
        transcript = webhook_data.get("transcript", "")
        summary = webhook_data.get("summary", "")
        analysis = webhook_data.get("analysis", {})
        structured_data = analysis.get("structuredData", {})
        
        # Extract customer information
        customer_info = structured_data.get("customer", {})
        phone_number = customer_info.get("phone", "").replace(" ", "")  # Remove spaces from phone
        
        logger.info(f"End-of-call report - Call ID: {call_id}, Phone: {phone_number}")
        logger.info(f"Transcript length: {len(transcript)} chars, Summary: {summary[:100]}...")
        
        # Route to CRM Integration Agent for post-call processing
        from ...agents.crm_integration_agent import CRMIntegrationAgent
        
        # Create CRM integration agent for Tennessee Standard
        crm_agent = CRMIntegrationAgent("plumbing", "tennessee_standard")
        
        # Prepare state for post-call processing
        state = {
            "call_id": call_id,
            "transcript": transcript,
            "summary": summary,
            "phone_number": phone_number,
            "customer_data": customer_info,
            "structured_data": structured_data,
            "raw_webhook_data": webhook_data,
            "source": "vapi_call_ended",
            "channel": "voice",
            "industry_key": "plumbing",
            "client_id": "tennessee_standard"
        }
        
        # Process post-call follow-up through CRM agent
        result = await crm_agent.handle_post_call_followup(state)
        
        if result.get("success"):
            logger.info(f"Post-call follow-up completed for {call_id}: {result.get('actions_taken', [])}")
        else:
            logger.error(f"Post-call follow-up failed for {call_id}: {result.get('error')}")
        
    except Exception as e:
        logger.error(f"Failed to process end-of-call-report for {call_id}: {e}")

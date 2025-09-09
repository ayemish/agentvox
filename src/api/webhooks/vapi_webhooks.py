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
        
        # Process call completion in background
        background_tasks.add_task(process_completed_call, call_id, transcript, summary, webhook_data)
        
        return {"status": "received", "call_id": call_id}
        
    except Exception as e:
        logger.error(f"VAPI call ended webhook failed: {e}")
        return {"status": "error", "message": str(e)}


@router.post("/function-call")
async def vapi_function_call(request: Request):
    """Handle VAPI function calls - real-time CRM operations during call"""
    try:
        webhook_data = await request.json()
        function_call = webhook_data.get("functionCall", {})
        function_name = function_call.get("name")
        parameters = function_call.get("parameters", {})
        call_id = webhook_data.get("call", {}).get("id")
        
        logger.info(f"VAPI function call: {function_name} for call {call_id}")
        
        # Import fast function handlers for real-time voice calls
        from ...services.vapi.fast_function_handlers import FastVAPIFunctionHandler
        
        handler = FastVAPIFunctionHandler()
        result = await handler.handle_function_call(function_name, parameters, call_id)
        
        # VAPI expects specific response format for function calls
        # The response should be returned as 'result' field with the actual data
        if result.get("success", False):
            # Remove success field from result and return the actual data
            response_data = {k: v for k, v in result.items() if k != "success"}
            return {"result": response_data}
        else:
            # For errors, return error message
            return {"error": result.get("error", "Function failed")}
        
    except Exception as e:
        logger.error(f"VAPI function call webhook failed: {e}")
        return {"result": {"success": False, "error": str(e)}}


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

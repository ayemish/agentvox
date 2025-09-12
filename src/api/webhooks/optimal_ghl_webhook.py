"""
Optimal GHL Webhook Handler using LangGraph best practices
Replaces the current webhook with structured, type-safe processing
"""
import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, BackgroundTasks

from ...core.optimal_langraph_flow import get_optimal_langraph_flow

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks/ghl-optimal", tags=["ghl-optimal"])


@router.post("/")
async def optimal_ghl_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Optimal GHL webhook handler using LangGraph best practices
    
    Benefits over current system:
    - Type-safe structured state
    - No JSON parsing failures  
    - Single responsibility agents
    - Proper error handling
    - Complete audit trail
    - Database persistence
    """
    try:
        webhook_data = await request.json()
        
        logger.info(f"🎯 Optimal webhook received for contact {webhook_data.get('contact_id')}")
        
        # Validate required fields
        if not webhook_data.get("contact_id"):
            return {"status": "error", "message": "Missing contact ID"}
        
        message_body = webhook_data.get("message", {}).get("body", "")
        if not message_body:
            return {"status": "ignored", "message": "No message content"}
        
        # Process through optimal LangGraph flow
        flow = get_optimal_langraph_flow()
        background_tasks.add_task(flow.process_webhook, webhook_data)
        
        # Return immediate response to GHL
        return {
            "status": "received",
            "message": "Processing with optimal flow",
            "contact_id": webhook_data.get("contact_id")
        }
        
    except Exception as e:
        logger.error(f"Optimal webhook processing failed: {e}")
        return {
            "status": "error", 
            "message": "Webhook processing failed",
            "error": str(e)
        }
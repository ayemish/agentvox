"""
GoHighLevel Webhook Endpoints

Handles all incoming webhooks from GHL including:
- Inbound messages (SMS, Email, Chat, Social)
- Contact updates
- Appointment changes
- Multi-channel message routing
"""

import logging
from typing import Dict, Any

from fastapi import APIRouter, Request, BackgroundTasks, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ghl"])


@router.get("/webhooks/ghl/test")
async def test_ghl_endpoint():
    """Test endpoint to verify logging is working"""
    print("🔥 TEST ENDPOINT CALLED - PRINT WORKS!")
    logger.info("🔥 TEST ENDPOINT CALLED - LOGGER WORKS!")
    return {"status": "test successful", "message": "Check logs for output"}


@router.post("/webhooks/ghl")
async def handle_ghl_webhook(request: Request, background_tasks: BackgroundTasks):
    """Handle incoming GHL webhooks for all channels"""
    try:
        # Get raw webhook data
        webhook_data = await request.json()
        
        # Debug: Log the full webhook data structure  
        logger.info(f"🔍 GHL WEBHOOK DEBUG: Full data received: {webhook_data}")
        
        # Extract data from actual GHL webhook format
        contact_id = webhook_data.get("contact_id")
        message_data = webhook_data.get("message", {})
        message_body = message_data.get("body", "")
        message_type = webhook_data.get("customData", {}).get("messageType", "SMS")
        
        # Determine event type based on message presence
        event_type = "InboundMessage" if message_body else "unknown"
        
        logger.info(f"📨 Received GHL webhook: {event_type} from contact {contact_id}")
        
        # Only process inbound message events
        if event_type not in ["InboundMessage", "ProviderInboundMessage"]:
            logger.info(f"Ignoring webhook type: {event_type}")
            return {"status": "ignored", "reason": f"Not processing {event_type}"}
        
        if not contact_id:
            logger.error("No contact ID in webhook")
            return {"status": "error", "message": "Missing contact ID"}
        
        if not message_body:
            logger.info("No message content found")
            return {"status": "ignored", "reason": "No message content"}
        
        
        # Extract additional contact info from GHL payload
        contact_name = webhook_data.get("full_name", "")
        contact_phone = webhook_data.get("phone", "")
        contact_email = webhook_data.get("email", "")
        first_name = webhook_data.get("first_name", "")
        last_name = webhook_data.get("last_name", "")
        location_id = webhook_data.get("location", {}).get("id", "")
        
        # Map message type to channel
        channel_map = {
            "TYPE_EMAIL": "email",
            "TYPE_SMS": "sms", 
            "TYPE_FACEBOOK": "facebook",
            "TYPE_INSTAGRAM": "instagram",
            "TYPE_WHATSAPP": "whatsapp",
            "TYPE_LIVE_CHAT": "webchat"
        }
        detected_channel = channel_map.get(message_type, "sms")
        
        logger.info(f"🎯 Detected channel: {detected_channel} from message_type: {message_type}")
        
        # Build state for AI processing
        state = {
            "customer_id": contact_id,
            "phone_number": contact_phone,
            "current_message": message_body,
            "channel": detected_channel,
            "customer_data": {
                "first_name": first_name,
                "last_name": last_name,
                "full_name": contact_name,
                "email": contact_email,
                "phone": contact_phone
            },
            "webhook_data": webhook_data,  # Preserve full webhook for response
            "location_id": location_id,
            "channel_metadata": {
                "conversation_id": webhook_data.get("conversationId"),
                "message_id": webhook_data.get("messageId"),
                "timestamp": webhook_data.get("dateAdded"),
                "thread_id": webhook_data.get("emailMessageId"),  # For email threading
                "alt_id": webhook_data.get("altId")  # For FB/IG threading
            },
            "urgency": "normal",  # Will be determined by agents
            "conversation_context": {},
            "conversation_id": None  # Will be found/created using GHL conversation ID
        }
        
        # Process with AI agents asynchronously
        background_tasks.add_task(process_ghl_message, state)
        
        # Return immediate response to GHL
        return {
            "status": "received", 
            "message": "Processing message",
            "contact_id": contact_id,
            "channel": detected_channel
        }
        
    except Exception as e:
        logger.error(f"GHL webhook processing failed: {e}")
        return {
            "status": "error",
            "message": "Webhook processing failed",
            "error": str(e)
        }


async def process_ghl_message(state: Dict[str, Any]):
    """Process GHL message through AI agents (background task)"""
    try:
        logger.info(f"Processing GHL message for customer {state['customer_id']}")
        
        # Import agents
        from ...agents.master_orchestrator import MasterOrchestrator
        from ...agents.communication_agent import CommunicationAgent
        
        # Initialize master orchestrator
        orchestrator = MasterOrchestrator()
        
        # Process through agent pipeline
        result = await orchestrator.process(state)
        
        # Get AI response
        ai_response = result.get("response", {}).get("content", "")
        
        if ai_response:
            # Send response through same channel
            comm_agent = CommunicationAgent("plumbing", "tennessee_standard")
            
            response_result = await comm_agent.send_channel_aware_response(
                state=state,
                message=ai_response,
                contact_id=state["customer_id"]
            )
            
            logger.info(f"GHL response sent: {response_result.get('success', False)}")
            
            # Store conversation in Supabase (async)
            await store_conversation_async(state, result, response_result)
        else:
            logger.warning(f"No AI response generated for customer {state['customer_id']}")
        
    except Exception as e:
        logger.error(f"Background GHL message processing failed: {e}")


async def store_conversation_async(state: Dict[str, Any], ai_result: Dict[str, Any], response_result: Dict[str, Any]):
    """Store conversation data in Supabase asynchronously"""
    try:
        from ...database.client_mvp import get_mvp_database
        from ...database.models_mvp import ConversationCreate, MessageCreate
        
        db = await get_mvp_database()
        
        # Get or create conversation using GHL's conversation grouping
        ghl_conversation_id = state["channel_metadata"].get("conversation_id")
        conversation_id = None
        
        if ghl_conversation_id:
            # Try to find existing conversation by GHL conversation ID
            existing_conversation = await db.get_conversation_by_external_id(ghl_conversation_id)
            if existing_conversation:
                conversation_id = existing_conversation.id
                logger.info(f"Found existing conversation {conversation_id} for GHL conversation {ghl_conversation_id}")
        
        if not conversation_id:
            # Create new conversation with GHL conversation ID
            conversation_data = ConversationCreate(
                customer_id=state["customer_id"],  # GHL contact ID as string
                channel=state["channel"],
                external_conversation_id=ghl_conversation_id  # Store GHL conversation ID
            )
            conversation = await db.create_conversation(conversation_data)
            conversation_id = conversation.id
            logger.info(f"Created new conversation {conversation_id} for GHL conversation {ghl_conversation_id} and customer {state['customer_id']}")
        
        # Store customer message
        customer_message = MessageCreate(
            conversation_id=conversation_id,
            sender_type="customer",
            content=state["current_message"],
            channel=state["channel"],
            direction="inbound",
            channel_metadata=state["channel_metadata"]
        )
        await db.create_message(customer_message)
        
        # Store AI response
        if response_result.get("success"):
            ai_message = MessageCreate(
                conversation_id=conversation_id,
                sender_type="agent",
                content=ai_result.get("response", {}).get("content", ""),
                channel=state["channel"],
                direction="outbound",
                channel_metadata={"message_id": response_result.get("message_id")}
            )
            await db.create_message(ai_message)
        
        logger.info(f"Full conversation tracking completed for customer {state['customer_id']}")
        
    except Exception as e:
        logger.error(f"Failed to store conversation: {e}")

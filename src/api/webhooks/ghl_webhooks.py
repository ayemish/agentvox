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
        # Get raw webhook data with better error handling
        try:
            webhook_data = await request.json()
        except Exception as json_error:
            logger.error(f"Failed to parse JSON webhook: {json_error}")
            # Try to get raw body for debugging
            raw_body = await request.body()
            logger.error(f"Raw webhook body (first 200 chars): {raw_body[:200]}")
            return {"status": "error", "message": "Invalid JSON format", "error": str(json_error)}
        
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
            "conversation_id": None  # Will be found/created using customer + channel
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
    """Process GHL message through optimal AI agents (background task)"""
    try:
        logger.info(f"Processing GHL message for customer {state['customer_id']}")
        
        # Import optimal flow
        from ...core.optimal_langraph_flow import get_optimal_langraph_flow
        from ...core.multilingual_state import MultilingualAgentState
        
        # Create initial state for optimal flow with all required fields
        initial_state = MultilingualAgentState({
            # Required fields
            'customer_id': state["customer_id"],
            'current_message': {
                'content': state.get("current_message", ""),
                'direction': 'inbound',
                'timestamp': '2025-01-01T12:00:00Z',
                'channel': state.get("channel", "sms"),
                'language': 'unknown',
                'metadata': state.get("channel_metadata", {})
            },
            'channel': state.get("channel", "sms"),
            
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
        result = await flow.process_webhook({
            "contact_id": state["customer_id"], 
            "message": {"body": state.get("current_message", "")},
            "channel": state.get("channel", "sms"),
            "customer_data": state.get("customer_data", {}),
            "webhook_data": state.get("webhook_data", {})
        })
        
        # Check if processing was successful
        response_success = result.get("success", False)
        logger.info(f"GHL response handled by optimal agents: {response_success}")
        
        # Store conversation in Supabase (async) 
        response_result = {"success": response_success, "message_id": result.get("message_id")}
        await store_conversation_async(state, {
            "response": {"content": result.get("response_text", "")},
            "contact_data": None,
            "database_customer_id": result.get("customer_id")
        }, response_result)
        
    except Exception as e:
        logger.error(f"Background GHL message processing failed: {e}")


async def store_conversation_async(state: Dict[str, Any], ai_result: Dict[str, Any], response_result: Dict[str, Any]):
    """Store conversation data in Supabase asynchronously"""
    try:
        from ...database.client_mvp import get_mvp_database
        from ...database.models_mvp import ConversationCreate, MessageCreate
        
        db = await get_mvp_database()
        
        # Get or create conversation using contact + channel grouping
        ghl_contact_id = state["customer_id"]  # This is GHL contact ID, not database UUID
        channel = state["channel"]
        
        # First, we need to resolve the GHL contact ID to a database customer UUID
        # Check if the AI result has contact_data with the database customer UUID
        database_customer_id = None
        if ai_result.get("contact_data") and hasattr(ai_result["contact_data"], "id"):
            database_customer_id = ai_result["contact_data"].id
        elif ai_result.get("database_customer_id"):
            database_customer_id = ai_result["database_customer_id"]
        
        if not database_customer_id:
            # Fallback: try to find customer by GHL contact ID in crm_contacts field
            try:
                crm_search = db.client.table("customers").select("id").eq("crm_contacts->>ghl", ghl_contact_id).execute()
                if crm_search.data:
                    database_customer_id = crm_search.data[0]["id"]
                    logger.info(f"Found database customer {database_customer_id} for GHL contact {ghl_contact_id}")
                else:
                    logger.warning(f"Could not find database customer for GHL contact {ghl_contact_id}")
                    return  # Skip conversation storage if we can't resolve customer
            except Exception as e:
                logger.error(f"Failed to resolve GHL contact to database customer: {e}")
                return
        
        # Try to find existing conversation for this contact + channel
        existing_conversation = await db.get_conversation_by_customer_channel(str(database_customer_id), channel)
        if existing_conversation:
            conversation_id = existing_conversation.id
            logger.info(f"Found existing {channel} conversation {conversation_id} for database customer {database_customer_id}")
        else:
            # Create new conversation for this contact + channel
            conversation_data = ConversationCreate(
                customer_id=database_customer_id,  # Use database UUID, not GHL contact ID
                channel=channel,
                external_conversation_id=f"{ghl_contact_id}_{channel}"  # Use GHL ID for external reference
            )
            conversation = await db.create_conversation(conversation_data)
            conversation_id = conversation.id
            logger.info(f"Created new {channel} conversation {conversation_id} for database customer {database_customer_id}")
        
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

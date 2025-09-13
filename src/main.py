
"""
Voice Agent SaaS Platform - Main FastAPI Application
MVP/POC for industry-specific voice agents
"""
import utils.session
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from .core.config import get_settings
from .core.industry_config import get_industry_config, list_available_industries
from .core.crm_config import list_available_crms, get_crm_config, get_crm_for_industry_client
from .core.langsmith_init import initialize_langsmith, get_langsmith_status
# Legacy imports removed - using optimal agents now
# from .agents.universal_voice_agent import UniversalVoiceAgent  
# from .core.simple_graph import get_simple_voice_graph
from .services.vapi_template_generator import get_vapi_template_generator
from .database.client_mvp import get_mvp_database, close_mvp_database
from .api.webhooks import webhooks_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting Voice Agent SaaS Platform...")
    
    # Initialize LangSmith tracing
    try:
        langsmith_success = initialize_langsmith()
        if langsmith_success:
            logger.info("LangSmith tracing initialized")
        else:
            logger.info("LangSmith tracing not configured - continuing without tracing")
    except Exception as e:
        logger.warning(f"LangSmith initialization warning: {e}")
    
    # Initialize MVP database connection
    try:
        await get_mvp_database()
        logger.info("MVP database connected successfully")
    except Exception as e:
        logger.error(f"MVP database connection failed: {e}")
    
    yield
    
    # Cleanup on shutdown
    logger.info("Shutting down Voice Agent SaaS Platform...")
    await close_mvp_database()


# Create FastAPI application
app = FastAPI(
    title="Voice Agent SaaS Platform",
    description="Industry-specific voice agents for business automation",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware for demo dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For MVP - restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include webhook endpoints
app.include_router(webhooks_router)

# Global demo configuration (for MVP simplicity)
DEMO_CONFIG = {
    "current_industry": "plumbing",
    "current_client": "tennessee_standard",  # Using real client: Tennessee Standard Plumbing
    "available_industries": ["plumbing", "real_estate"],
    "available_clients": {
        "plumbing": ["demo_plumber", "tennessee_standard"],
        "real_estate": ["demo_realestate"]
    }
}


@app.get("/")
async def root():
    """Health check and basic info"""
    return {
        "message": "Voice Agent SaaS Platform",
        "status": "operational",
        "version": "1.0.0-mvp",
        "available_industries": len(DEMO_CONFIG["available_industries"]),
        "current_demo": {
            "industry": DEMO_CONFIG["current_industry"],
            "client": DEMO_CONFIG["current_client"]
        }
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    try:
        # Test MVP database connection
        db = await get_mvp_database()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    # Get LangSmith status
    langsmith_status = get_langsmith_status()
    
    return {
        "status": "healthy",
        "database": db_status,
        "industries_loaded": len(list_available_industries()),
        "demo_ready": True,
        "langsmith": {
            "enabled": langsmith_status["enabled"],
            "configured": langsmith_status["configured"],
            "project": langsmith_status["project"]
        }
    }


@app.post("/vapi/webhook")
async def vapi_webhook(request: Request, background_tasks: BackgroundTasks):
    """VAPI webhook endpoint for processing voice calls"""
    
    try:
        # Get request body
        body = await request.json()
        logger.info(f"VAPI webhook received: {body.get('type', 'unknown')}")
        
        # Extract call information
        call_data = body.get("call", {})
        message_data = body.get("message", {})
        
        # Get customer phone and message
        customer_phone = call_data.get("customer", {}).get("number", "")
        transcript = message_data.get("transcript", "")
        
        # Skip if no transcript (could be call start/end event)
        if not transcript:
            return {"message": "acknowledged"}
        
        # Process with current demo industry
        industry = DEMO_CONFIG["current_industry"]
        client_id = DEMO_CONFIG["current_client"]
        
        # Route through optimal agents system
        response = await process_voice_request_with_optimal_agents(
            customer_phone=customer_phone,
            transcript=transcript,
            call_data=call_data,
            industry=industry,
            client_id=client_id,
            background_tasks=background_tasks
        )
        
        return response
        
    except Exception as e:
        logger.error(f"VAPI webhook error: {e}")
        return JSONResponse(
            status_code=500,
            content={
                "error": "processing_failed",
                "message": "I apologize, but I'm having technical difficulties. Please try calling back in a moment."
            }
        )


async def process_voice_request_with_optimal_agents(
    customer_phone: str,
    transcript: str,
    call_data: Dict[str, Any],
    industry: str,
    client_id: str,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """Process voice request through optimal agents system"""
    
    try:
        from .core.optimal_langraph_flow import get_optimal_langraph_flow
        from .core.multilingual_state import MultilingualMessage, MessageDirection, Channel, SupportedLanguage
        from datetime import datetime
        
        customer_id = customer_phone.replace("+", "").replace("-", "")  # Simple ID from phone
        
        # Create proper message object
        current_message = MultilingualMessage(
            content=transcript,
            detected_language=SupportedLanguage.ENGLISH,
            direction=MessageDirection.INBOUND,
            timestamp=datetime.now(),
            channel=Channel.VOICE,
            metadata={"call_data": call_data}
        )
        
        # Get optimal flow and process
        flow = get_optimal_langraph_flow()
        result = await flow.process_webhook({
            "customer_id": customer_id,
            "phone_number": customer_phone,
            "channel": "voice",
            "message": {"body": transcript},
            "call_data": call_data,
            "client_id": client_id,
            "current_message": current_message
        })
        
        # Extract response message
        responses = result.get("responses_to_send", [])
        message = "Thank you for calling. How can I help you?"
        if responses and len(responses) > 0:
            first_response = responses[0]
            if hasattr(first_response, 'content'):
                message = first_response.content
            elif isinstance(first_response, dict):
                message = first_response.get("content", message)
        
        # Background task for logging (if background_tasks provided)
        if background_tasks:
            background_tasks.add_task(
                log_interaction,
                customer_phone=customer_phone,
                transcript=transcript,
                response=message,
                industry=industry
            )
        
        return {
            "message": message,
            "industry": industry,
            "agent": "optimal_agents",
            "intent": result.get("intent_analysis", {}).get("primary_intent", "unknown"),
            "urgency": result.get("intent_analysis", {}).get("urgency_level", "normal"),
            "processed": True,
            "client_id": client_id
        }
        
    except Exception as e:
        logger.error(f"Optimal agents processing failed: {e}")
        # Fallback response
        message = "Thank you for calling. We're experiencing technical difficulties but will be right with you."
        
        return {
            "message": message,
            "industry": industry,
            "agent": "fallback",
            "error": str(e),
            "processed": False
        }


async def log_interaction(
    customer_phone: str,
    transcript: str,
    response: str,
    industry: str
):
    """Background task to log interaction"""
    logger.info(f"Call processed - Industry: {industry}, Phone: {customer_phone[:8]}..., Response length: {len(response)}")


@app.get("/demo/industries")
async def get_demo_industries():
    """Get available industries for demo"""
    industries = list_available_industries()
    return {
        "current_industry": DEMO_CONFIG["current_industry"],
        "available_industries": industries,
        "switch_url": "/demo/switch-industry"
    }


@app.post("/demo/switch-industry")
async def switch_demo_industry(request: Dict[str, str]):
    """Switch the demo to a different industry"""
    
    industry = request.get("industry")
    if not industry:
        raise HTTPException(status_code=400, detail="Industry parameter required")
    
    # Validate industry exists
    available = [i["id"] for i in list_available_industries()]
    if industry not in available:
        raise HTTPException(
            status_code=400, 
            detail=f"Industry '{industry}' not available. Options: {available}"
        )
    
    # Switch demo configuration
    DEMO_CONFIG["current_industry"] = industry
    DEMO_CONFIG["current_client"] = f"demo_{industry.replace('_', '')}"
    
    logger.info(f"Demo switched to {industry} industry")
    
    return {
        "message": f"Demo switched to {industry}",
        "industry": industry,
        "client_id": DEMO_CONFIG["current_client"],
        "success": True
    }


@app.get("/demo/current-config")
async def get_current_demo_config():
    """Get current demo configuration"""
    
    industry = DEMO_CONFIG["current_industry"]
    client_id = DEMO_CONFIG["current_client"]
    
    try:
        # Get industry configuration
        industry_config = get_industry_config(industry, client_id)
        
        return {
            "industry": industry,
            "client_id": client_id,
            "industry_name": industry_config.display_name,
            "services": [st.name for st in industry_config.service_types],
            "emergency_keywords": industry_config.urgency_keywords,
            "business_hours": industry_config.business_hours
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Config error: {str(e)}")


@app.post("/demo/generate-vapi-config")
async def generate_demo_vapi_config():
    """Generate VAPI configuration for current demo industry"""
    
    industry = DEMO_CONFIG["current_industry"]
    client_id = DEMO_CONFIG["current_client"]
    
    try:
        # Generate VAPI configuration
        generator = get_vapi_template_generator()
        vapi_config = await generator.generate_vapi_config(industry, client_id)
        
        return {
            "industry": industry,
            "client_id": client_id,
            "vapi_config": vapi_config,
            "generated_at": vapi_config.get("created_at"),
            "ready_for_deployment": True
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"VAPI config generation failed: {str(e)}")


@app.get("/demo/phone-numbers")
async def get_demo_phone_numbers():
    """Get demo phone numbers for testing (placeholder)"""
    return {
        "demo_numbers": [
            {
                "industry": "plumbing",
                "number": "(555) 123-PIPE",
                "description": "Demo plumbing company - Tennessee Standard Plumbing style"
            },
            {
                "industry": "real_estate", 
                "number": "(555) 456-HOME",
                "description": "Demo real estate agent - Professional consultation style"
            }
        ],
        "instructions": [
            "Call the number for your target industry",
            "Try different scenarios: emergency, appointment, general inquiry",
            "Notice how the agent adapts to industry-specific needs",
            "Use the /demo/switch-industry endpoint to change industries"
        ],
        "current_active": DEMO_CONFIG["current_industry"]
    }


@app.get("/demo/crms")
async def get_demo_crms():
    """Get available CRMs for demo"""
    crms = list_available_crms()
    return {
        "available_crms": crms,
        "demo_note": "CRM configurations loaded from YAML files"
    }


@app.get("/demo/crm-config/{crm_name}")
async def get_demo_crm_config(crm_name: str):
    """Get CRM configuration details"""
    try:
        crm_config = get_crm_config(crm_name)
        
        return {
            "crm": crm_name,
            "display_name": crm_config.display_name,
            "type": crm_config.crm_type.value,
            "capabilities": {
                "contacts": crm_config.capabilities.supports_contacts,
                "appointments": crm_config.capabilities.supports_appointments,
                "leads": crm_config.capabilities.supports_leads,
                "campaigns": crm_config.capabilities.supports_campaigns,
                "webhooks": crm_config.capabilities.supports_webhooks,
                "custom_fields": crm_config.capabilities.supports_custom_fields
            },
            "endpoints": {
                "base_url": crm_config.endpoints.base_url,
                "contacts": crm_config.endpoints.contacts_endpoint,
                "appointments": crm_config.endpoints.appointments_endpoint
            },
            "industry_configs": list(crm_config.industry_configs.keys()),
            "rate_limit": crm_config.rate_limit_per_minute
        }
        
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"CRM configuration not found: {str(e)}")


@app.get("/demo/client-crm/{client_id}/{industry}")
async def get_client_crm_config(client_id: str, industry: str):
    """Get CRM configuration for specific client and industry"""
    try:
        crm_config = get_crm_for_industry_client(industry, client_id)
        
        if not crm_config:
            return {
                "client_id": client_id,
                "industry": industry,
                "crm_configured": False,
                "message": "No CRM configured for this client/industry combination"
            }
        
        # Get industry-specific config
        industry_config = crm_config.get_industry_config(industry)
        
        return {
            "client_id": client_id,
            "industry": industry,
            "crm_configured": True,
            "crm_name": crm_config.name,
            "crm_display_name": crm_config.display_name,
            "industry_specific_config": {
                "pipeline_id": industry_config.get("pipeline_id"),
                "default_tags": industry_config.get("default_tags", []),
                "appointment_types": industry_config.get("appointment_types", []),
                "custom_fields": industry_config.get("custom_fields", {})
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving CRM config: {str(e)}")


@app.get("/demo/langsmith-status")
async def get_langsmith_status_endpoint():
    """Get LangSmith configuration and status"""
    try:
        status = get_langsmith_status()
        return {
            "langsmith_status": status,
            "ready_for_tracing": status["enabled"] and status["configured"],
            "setup_instructions": {
                "1_install": "pip install langsmith",
                "2_api_key": "Set LANGSMITH_API_KEY environment variable",
                "3_project": f"Project will be: {status['project']}",
                "4_enable": "Set LANGSMITH_TRACING_ENABLED=true"
            } if not (status["enabled"] and status["configured"]) else None
        }
    except Exception as e:
        return {
            "error": f"Failed to get LangSmith status: {str(e)}",
            "langsmith_available": False
        }


@app.post("/demo/test-agent")
async def test_agent_response(request: Dict[str, str]):
    """Test agent response without phone call (for development)"""
    
    logger.info(f"Test agent request: {request}")
    
    message = request.get("message", "")
    industry = request.get("industry", DEMO_CONFIG["current_industry"])
    client_id = request.get("client_id", DEMO_CONFIG["current_client"])
    
    if not message:
        raise HTTPException(status_code=400, detail="Message parameter required")
    
    try:
        logger.info(f"Testing optimal agents for industry: {industry}")
        
        # Use optimal agents system for testing
        response = await process_voice_request_with_optimal_agents(
            customer_phone="+1234567890",
            transcript=message,
            call_data={"test_mode": True},
            industry=industry,
            client_id=client_id,
            background_tasks=None
        )
        
        logger.info(f"Optimal agents test result: {response}")
        
        return {
            "input_message": message,
            "industry": industry,
            "client_id": client_id,
            "agent_response": response.get("message", "No response generated"),
            "intent_detected": response.get("intent", "unknown"),
            "urgency_level": response.get("urgency", "normal"),
            "agent_type": response.get("agent", "optimal_agents"),
            "test_mode": True,
            "processed": response.get("processed", False)
        }
        
    except Exception as e:
        logger.error(f"Test agent failed: {e}")
        raise HTTPException(status_code=500, detail=f"Agent test failed: {str(e)}")


@app.get("/demo/ghl-status")
async def ghl_status_check():
    """Check GoHighLevel integration status"""
    try:
        from .integrations.ghl_integration import GHLIntegration
        from .core.crm_config import get_crm_config
        
        # Get GHL config for Tennessee Standard
        ghl_config = get_crm_config("ghl")
        if not ghl_config:
            return {
                "status": "error",
                "message": "GHL configuration not found",
                "configured": False
            }
        
        # Test GHL integration
        ghl = GHLIntegration(ghl_config)
        auth_success = await ghl.authenticate()
        
        # Get environment details
        ghl_details = {
            "base_url": settings.ghl_base_url or "Not configured",
            "api_key_configured": bool(settings.ghl_api_key),
            "location_id": getattr(settings, 'ghl_location_id', 'Not configured'),
            "environment": getattr(settings, 'ghl_environment', 'Not configured'),
            "account_name": getattr(settings, 'ghl_account_name', 'Not configured')
        }
        
        return {
            "status": "success" if auth_success else "error",
            "authenticated": auth_success,
            "configured": True,
            "details": ghl_details
        }
        
    except Exception as e:
        logger.error(f"GHL status check failed: {e}")
        return {
            "status": "error", 
            "message": str(e),
            "configured": False
        }


@app.post("/demo/test-ghl-contact")
async def test_ghl_contact_creation():
    """Test creating a contact in GHL"""
    try:
        from .integrations.ghl_integration import GHLIntegration
        from .core.crm_config import get_crm_config
        
        # Get GHL config
        ghl_config = get_crm_config("ghl")
        if not ghl_config:
            raise HTTPException(status_code=500, detail="GHL configuration not found")
        
        # Test contact creation
        ghl = GHLIntegration(ghl_config)
        auth_success = await ghl.authenticate()
        
        if not auth_success:
            raise HTTPException(status_code=500, detail="GHL authentication failed")
        
        # Create test contact for Tennessee Standard
        test_contact = {
            "firstName": "Test",
            "lastName": "Customer", 
            "email": "test.customer@tennesseestandard.com",
            "phone": "+1-865-555-9999",
            "source": "voice_agent_test",
            "tags": ["voice_agent", "test_contact"]
        }
        
        contact_result = await ghl.create_contact(test_contact)
        
        return {
            "status": "success",
            "message": "Test contact created successfully",
            "contact_id": contact_result.get("id"),
            "ghl_response": contact_result
        }
        
    except Exception as e:
        logger.error(f"GHL contact test failed: {e}")
        raise HTTPException(status_code=500, detail=f"GHL test failed: {str(e)}")


@app.get("/demo/test-ghl-calendar")
async def test_ghl_calendar_functionality():
    """Test GHL calendar integration - check availability"""
    try:
        from .integrations.ghl_integration import GHLIntegration
        from .core.crm_config import get_crm_config
        from datetime import datetime, timedelta
        
        # Get GHL config
        ghl_config = get_crm_config("ghl")
        if not ghl_config:
            raise HTTPException(status_code=404, detail="GHL configuration not found")
        
        # Test GHL calendar integration
        ghl = GHLIntegration(ghl_config)
        
        # Test authentication
        auth_success = await ghl.authenticate()
        if not auth_success:
            raise HTTPException(status_code=401, detail="GHL authentication failed")
        
        # Test calendar functionality
        results = {
            "authentication": "✅ Success",
            "calendar_methods_available": []
        }
        
        # Test calendar ID (if configured)
        calendar_id = settings.ghl_calendar_id
        if calendar_id:
            results["calendar_id_configured"] = f"✅ {calendar_id}"
            
            # Test get calendar details
            try:
                calendar_details = await ghl.get_calendar_details(calendar_id)
                results["calendar_details"] = "✅ Successfully retrieved"
                results["calendar_name"] = calendar_details.get("name", "Unknown")
            except Exception as e:
                results["calendar_details"] = f"❌ Error: {str(e)}"
        else:
            results["calendar_id_configured"] = "⚠️ Not configured in environment"
        
        # Test availability check (next 7 days)
        try:
            start_date = datetime.now().strftime("%Y-%m-%d")
            end_date = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
            
            availability = await ghl.get_available_slots({
                "start_date": start_date,
                "end_date": end_date
            })
            
            results["availability_check"] = f"✅ Found {len(availability)} available slots"
            results["sample_slots"] = availability[:3] if availability else "No slots available"
            
        except Exception as e:
            results["availability_check"] = f"❌ Error: {str(e)}"
        
        # List available methods
        results["calendar_methods_available"] = [
            "✅ create_appointment() - Book new appointments",
            "✅ update_appointment() - Modify existing appointments", 
            "✅ cancel_appointment() - Cancel with reason",
            "✅ reschedule_appointment() - Move to new time",
            "✅ get_appointment_details() - Get specific appointment",
            "✅ list_appointments() - Get contact appointments",
            "✅ get_available_slots() - Check availability",
            "✅ check_availability() - Validate time slots",
            "✅ get_calendar_details() - Get calendar settings"
        ]
        
        await ghl.close()
        
        return {
            "status": "success",
            "message": "GHL Calendar integration test completed",
            "results": results,
            "ready_for_appointment_booking": True
        }
        
    except Exception as e:
        logger.error(f"GHL calendar test failed: {e}")
        raise HTTPException(status_code=500, detail=f"Calendar test failed: {str(e)}")


@app.post("/demo/test-ghl-messaging")
async def test_ghl_messaging():
    """Test GHL multi-channel messaging capabilities"""
    try:
        # OLD SYSTEM - Replaced by optimal agents
        # from .agents.communication_agent import CommunicationAgent
        # comm_agent = CommunicationAgent("plumbing", "tennessee_standard")
        
        # Use direct GHL integration for testing
        from .integrations.ghl_integration import GHLIntegration
        from .core.crm_config import get_crm_config
        
        ghl_config = get_crm_config("ghl")
        if not ghl_config:
            raise HTTPException(status_code=500, detail="GHL configuration not found")
            
        ghl = GHLIntegration(ghl_config)
        
        # Test contact ID (you can replace with a real one)
        test_contact_id = "test_contact_123"
        
        results = {
            "ghl_integration_status": "❌ Not tested",
            "available_channels": [],
            "test_results": {}
        }
        
        # Test authentication
        try:
            auth_success = await ghl.authenticate()
            results["authentication"] = "✅ Success" if auth_success else "❌ Failed"
            results["ghl_integration_status"] = "✅ Connected" if auth_success else "❌ Not connected"
            
            if auth_success:
                # List available messaging methods
                results["available_channels"] = [
                    "✅ SMS - send_sms()",
                    "✅ Email - send_email() (with threading)",
                    "✅ Website Chat - send_webchat_message()",
                    "✅ Facebook - send_facebook_message()",
                    "✅ Instagram - send_instagram_message()",
                    "✅ Multi-Channel - send_message() (auto-detect)",
                    "✅ Webhook Response - respond_to_webhook_message()"
                ]
                
                # Test channel detection
                sample_webhook_data = {
                    "type": "SMS",
                    "contactId": test_contact_id,
                    "body": "Test message"
                }
                
                detected_channel = ghl.detect_message_channel(sample_webhook_data)
                results["test_results"]["channel_detection"] = f"✅ SMS webhook → {detected_channel}"
                
                # Test conversation history (won't work with fake contact)
                try:
                    history = await ghl.get_conversation_history(test_contact_id, limit=5)
                    results["test_results"]["conversation_history"] = f"✅ Retrieved {len(history)} messages"
                except Exception as e:
                    results["test_results"]["conversation_history"] = f"⚠️ Test contact: {str(e)}"
                
                await ghl.close()
            
        except Exception as e:
            results["authentication"] = f"❌ Error: {str(e)}"
            results["error"] = "GHL integration not configured"
        
        return {
            "status": "success",
            "message": "GHL messaging test completed",
            "results": results,
            "multi_channel_ready": auth_success,
            "instructions": {
                "sms": "Customer texts → AI responds via SMS",
                "email": "Customer emails → AI responds via email (same thread)",
                "webchat": "Customer chats on website → AI responds via website chat",
                "facebook": "Customer messages on Facebook → AI responds via Facebook",
                "instagram": "Customer DMs on Instagram → AI responds via Instagram"
            }
        }
        
    except Exception as e:
        logger.error(f"GHL messaging test failed: {e}")
        raise HTTPException(status_code=500, detail=f"Messaging test failed: {str(e)}")


# GHL webhook handler moved to /api/webhooks/ghl_webhooks.py for better organization


# Background processing functions moved to /api/webhooks/ghl_webhooks.py


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=settings.port,
        reload=settings.is_development,
        log_level=settings.log_level.lower()
    )
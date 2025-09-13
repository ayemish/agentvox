"""
Example: How to integrate client config with your AI agents
This shows how to replace hard-coded client_id references
"""

# ===== EXAMPLE 1: In Fast Function Handlers =====
# BEFORE (hard-coded):
from ...core.crm_config import get_crm_config
ghl_config = get_crm_config("ghl", "tennessee_standard")  # ❌ Hard-coded

# AFTER (dynamic):
from ...core.client_config import get_client_config
client_config = get_client_config(client_id)  # client_id from VAPI webhook
ghl_location_id = client_config.ghl_location_id
ghl_calendar_id = client_config.ghl_calendar_id


# ===== EXAMPLE 2: In Integration Orchestrator Agent =====
# BEFORE (hard-coded):
ghl_config = get_crm_config("ghl", "tennessee_standard")

# AFTER (dynamic):
# Get client_id from state (passed through from webhook)
client_id = state.get("client_id", "tennessee_standard")  # Fallback for safety
client_config = get_client_config(client_id)

# Use for SMS generation
business_phone = client_config.phone
business_name = client_config.business_name


# ===== EXAMPLE 3: In Customer Intelligence Agent =====
# Access knowledge base for intelligent responses
client_id = state.get("client_id")
config = get_client_config(client_id)

# Get FAQ response
pricing_response = config.get_faq_response("pricing")
# Returns: "Our diagnostic fee is $89, which goes toward any repair work..."

# Get service expertise
drain_info = config.get_service_info("drain_cleaning")
# Returns: {"description": "Professional drain cleaning...", "price_range": "$150-$350", ...}


# ===== EXAMPLE 4: In VAPI Webhook Handler =====
# Resolve client from assistant ID
from ...core.client_config import resolve_client_from_assistant_id

@router.post("/function-call")
async def vapi_function_call(request: Request):
    webhook_data = await request.json()
    
    # Get assistant ID from webhook
    assistant_id = webhook_data.get("assistant", {}).get("id")
    
    # Resolve to client_id
    client_id = resolve_client_from_assistant_id(assistant_id)
    if not client_id:
        client_id = "tennessee_standard"  # MVP fallback
    
    # Pass client_id to agents
    state = {
        "client_id": client_id,
        "current_message": message,
        # ... other state
    }


# ===== EXAMPLE 5: Smart SMS Template Usage =====
# In Integration Orchestrator Agent
client_config = get_client_config(client_id)

# Get SMS template
sms_template = client_config.get_sms_template("appointment_confirmation")
# Returns: "Hi {name}! Appt confirmed {date} at {time}..."

# Use business info in SMS
sms_prompt = f"""Generate SMS for {client_config.business_name}:
Business phone: {client_config.phone}
Customer: {customer_name}
Service: {service}

Use this template as guide: {sms_template}
Keep under 160 characters."""


# ===== EXAMPLE 6: Access Emergency Keywords =====
# For emergency detection
emergency_keywords = client_config.get_emergency_keywords()
# Returns: ["emergency", "flooding", "burst pipe", "sewer backup", ...]

if any(keyword in customer_message.lower() for keyword in emergency_keywords):
    # Handle as emergency


# ===== EXAMPLE 7: Business Hours Check =====
business_hours = client_config.business_hours
# Check if currently open, handle after-hours differently
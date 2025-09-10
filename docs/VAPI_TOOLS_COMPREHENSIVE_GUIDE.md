# VAPI Tools Comprehensive Integration Guide

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Tool Creation via VAPI API](#tool-creation-via-vapi-api)
4. [FastAPI Integration](#fastapi-integration)
5. [GoHighLevel (GHL) Integration](#gohighlevel-ghl-integration)
6. [Tool Definitions & Payloads](#tool-definitions--payloads)
7. [Usage Examples](#usage-examples)
8. [Testing & Debugging](#testing--debugging)
9. [Troubleshooting](#troubleshooting)
10. [Best Practices](#best-practices)

## Overview

This guide documents the complete integration between VAPI (Voice AI Platform), our FastAPI backend, and GoHighLevel CRM. The system enables voice agents to perform real-time CRM operations during phone calls.

**🎉 STATUS: All integrations fully tested and working in production!** See [complete working documentation](VAPI_GHL_INTEGRATION_COMPLETE.md) for latest updates.

### System Components
- **VAPI**: Voice AI platform that handles speech-to-text, AI processing, and text-to-speech
- **FastAPI Backend**: Processes VAPI function calls and integrates with CRM
- **GoHighLevel (GHL)**: CRM system for contact management and appointment scheduling
- **Railway**: Hosting platform for our FastAPI application

### Key Features
- Real-time contact creation during voice calls
- Calendar availability checking and appointment booking
- Appointment rescheduling and cancellation
- Lead management and information updates
- Seamless CRM integration with fallback mechanisms

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   VAPI Voice    │    │   FastAPI        │    │   GoHighLevel   │
│     Agent       │    │   Backend        │    │      CRM        │
│                 │    │                  │    │                 │
│ ┌─────────────┐ │    │ ┌──────────────┐ │    │ ┌─────────────┐ │
│ │  Speech AI  │ │───▶│ │   Webhook    │ │───▶│ │  Contacts   │ │
│ │   GPT-4o    │ │    │ │   Handler    │ │    │ │ Appointments│ │
│ │             │ │    │ │              │ │    │ │  Calendar   │ │
│ └─────────────┘ │    │ └──────────────┘ │    │ └─────────────┘ │
│                 │    │                  │    │                 │
│ ┌─────────────┐ │    │ ┌──────────────┐ │    │                 │
│ │ Tool Calls  │ │───▶│ │ Function     │ │    │                 │
│ │             │ │    │ │ Handlers     │ │    │                 │
│ └─────────────┘ │    │ └──────────────┘ │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### Request Flow
1. **Customer speaks** to VAPI voice agent
2. **VAPI processes** speech and determines function to call
3. **VAPI sends webhook** to FastAPI with tool call data
4. **FastAPI processes** the request and calls appropriate handler
5. **Handler interacts** with GHL API or returns fallback data
6. **Response sent back** to VAPI for voice synthesis
7. **VAPI speaks** the result to customer

## Tool Creation via VAPI API

### Prerequisites
- VAPI API Key: `eff515ee-75d9-447c-b445-4c87e32fa4a9`
- FastAPI Server URL: `https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call`

### Creating Tools with curl

```bash
# Example: Creating the get_free_slots tool
curl --location 'https://api.vapi.ai/tool' \
--header 'Content-Type: application/json' \
--header 'Authorization: Bearer eff515ee-75d9-447c-b445-4c87e32fa4a9' \
--data '{
    "type": "function",
    "function": {
        "name": "get_free_slots",
        "description": "Check available appointment slots for scheduling",
        "parameters": {
            "type": "object",
            "properties": {
                "date": {
                    "type": "string",
                    "description": "Date to check availability (YYYY-MM-DD format)"
                },
                "timezone": {
                    "type": "string",
                    "description": "Timezone for availability check",
                    "default": "America/New_York"
                }
            },
            "required": ["date"]
        }
    },
    "server": {
        "url": "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    }
}'
```

### Tool Management Commands

```bash
# List all tools
curl --location 'https://api.vapi.ai/tool' \
--header 'Authorization: Bearer eff515ee-75d9-447c-b445-4c87e32fa4a9'

# Delete a tool
curl -X DELETE 'https://api.vapi.ai/tool/TOOL_ID' \
--header 'Authorization: Bearer eff515ee-75d9-447c-b445-4c87e32fa4a9'

# Get specific tool details
curl --location 'https://api.vapi.ai/tool/TOOL_ID' \
--header 'Authorization: Bearer eff515ee-75d9-447c-b445-4c87e32fa4a9'
```

## FastAPI Integration

### Webhook Handler Structure

The main webhook handler is located in `src/api/webhooks/vapi_webhooks.py`:

```python
@router.post("/function-call")
async def vapi_function_call(request: Request, background_tasks: BackgroundTasks):
    """Handle VAPI function calls - real-time CRM operations during call"""
    try:
        webhook_data = await request.json()
        logger.info(f"VAPI webhook received - full data: {webhook_data}")

        # Extract tool calls from various possible locations in the payload
        message = webhook_data.get("message", {})
        tool_calls = []
        
        possible_locations = [
            message.get("toolCalls", []),
            message.get("toolCallList", []),
            webhook_data.get("toolCalls", []),
            webhook_data.get("toolCallList", []),
        ]
        
        for location in possible_locations:
            if location:
                tool_calls = location
                break
                
        # Handle toolWithToolCallList format
        if not tool_calls and "toolWithToolCallList" in webhook_data:
            tool_with_calls = webhook_data.get("toolWithToolCallList", [])
            tool_calls = []
            for item in tool_with_calls:
                if "toolCall" in item:
                    tool_calls.append(item["toolCall"])

        # Process each tool call
        handler = FastVAPIFunctionHandler()
        results = []
        
        for tool_call in tool_calls:
            function_name = None
            arguments = {}
            tool_call_id = tool_call.get("id", "unknown")
            
            # Extract function name and arguments from different formats
            if "function" in tool_call:
                function_data = tool_call.get("function", {})
                function_name = function_data.get("name")
                arguments = function_data.get("arguments", {})
            elif "name" in tool_call:
                function_name = tool_call.get("name")
                arguments = tool_call.get("arguments", {})
            
            # Handle string-encoded JSON arguments
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse arguments: {arguments}")
                    arguments = {}
            
            # Call the appropriate handler
            result = await handler.handle_function_call(function_name, arguments, call_id)
            results.append({
                "toolCallId": tool_call_id,
                "result": json.dumps(result) if isinstance(result, dict) else str(result)
            })
        
        return {"results": results}
        
    except Exception as e:
        logger.error(f"VAPI webhook error: {e}")
        return {"error": str(e)}
```

### Function Handler Class

The `FastVAPIFunctionHandler` class in `src/services/vapi/fast_function_handlers.py` maps function names to handlers:

```python
class FastVAPIFunctionHandler:
    def __init__(self):
        self.function_map = {
            "get_contact_info": self.handle_get_contact_info_fast,
            "create_lead": self.handle_create_lead_fast,
            "create_contact": self.handle_create_contact_fast,
            "check_availability": self.handle_check_availability_fast,
            "get_free_slots": self.handle_get_free_slots_fast,
            "book_appointment": self.handle_book_appointment_fast,
            "reschedule_appointment": self.handle_reschedule_appointment_fast,
            "cancel_appointment": self.handle_cancel_appointment_fast,
            "update_lead_info": self.handle_update_lead_info_fast
        }
        self._ghl_integration = None  # Lazy loaded

    async def handle_function_call(self, function_name: str, parameters: Dict[str, Any], call_id: str) -> Dict[str, Any]:
        """Route function calls to appropriate handlers"""
        if function_name not in self.function_map:
            return {"success": False, "error": f"Unknown function: {function_name}"}
        
        handler_func = self.function_map[function_name]
        return await handler_func(parameters, call_id)
```

## GoHighLevel (GHL) Integration

### Authentication & Configuration

The GHL integration uses a Personal Integration Token (PIT) for authentication:

```python
# Environment Variables Required
GHL_PIT_TOKEN=pit-5a20c3c2-53ec-46e0-9a65-5da518696691
GHL_LOCATION_ID=nzRSWNuVjRpYxyPoZYx6
GHL_BASE_URL=https://services.leadconnectorhq.com
GHL_CALENDAR_ID=WXx2zpJfOCPuIolzdxZq
```

### GHL API Endpoints Used

| Operation | Method | Endpoint | Purpose |
|-----------|--------|----------|---------|
| Create Contact | POST | `/contacts` | Add new contacts to CRM |
| Get Contacts | GET | `/contacts?locationId={id}` | Search existing contacts |
| Create Appointment | POST | `/calendars/events/appointments` | Schedule appointments |
| Update Appointment | PUT | `/calendars/events/appointments/{id}` | Reschedule appointments |
| Delete Appointment | DELETE | `/calendars/events/{id}` | Cancel appointments |

### Required Headers for GHL API

```python
headers = {
    "Authorization": f"Bearer {pit_token}",
    "Content-Type": "application/json",
    "Version": "2021-07-28"  # Required for GHL API
}
```

### GHL Appointment Creation Format

```python
# Required fields for GHL appointment creation
appointment_data = {
    "calendarId": "WXx2zpJfOCPuIolzdxZq",
    "locationId": "nzRSWNuVjRpYxyPoZYx6", 
    "contactId": "contact_id_from_crm",
    "startTime": "2025-10-01T15:00:00"  # ISO format required
}

# Optional fields
appointment_data.update({
    "endTime": "2025-10-01T16:00:00",
    "title": "Plumbing Service",
    "ignoreFreeSlotValidation": True  # Bypass slot validation
})
```

## Tool Definitions & Payloads

### 1. get_free_slots

**Purpose**: Check available appointment slots for scheduling

**Tool ID**: `14d2bf26-c1ca-4fc7-a780-1e3bac2b3b1b`

**Parameters**:
```json
{
    "date": "2025-10-15",
    "timezone": "America/New_York"
}
```

**Example VAPI Payload**:
```json
{
    "message": {
        "toolCalls": [{
            "id": "slots_123",
            "function": {
                "name": "get_free_slots",
                "arguments": {
                    "date": "2025-10-15",
                    "timezone": "America/New_York"
                }
            }
        }]
    },
    "call": {"id": "call_abc123"}
}
```

**Expected Response**:
```json
{
    "results": [{
        "toolCallId": "slots_123",
        "result": "{\"success\": true, \"available_slots\": [\"9:00 AM\", \"11:00 AM\", \"2:00 PM\"], \"message\": \"3 slots available for 2025-10-15\"}"
    }]
}
```

### 2. create_contact

**Purpose**: Create a new contact in the CRM system

**Tool ID**: `674bcfcf-c956-43b0-ba89-ec090073d96c`

**Parameters**:
```json
{
    "name": "John Smith",
    "phone": "+1-865-555-1234",
    "email": "john.smith@example.com"
}
```

**Example VAPI Payload**:
```json
{
    "message": {
        "toolCalls": [{
            "id": "contact_456",
            "function": {
                "name": "create_contact",
                "arguments": {
                    "name": "John Smith",
                    "phone": "+1-865-555-1234",
                    "email": "john.smith@example.com"
                }
            }
        }]
    },
    "call": {"id": "call_def456"}
}
```

**Expected Response**:
```json
{
    "results": [{
        "toolCallId": "contact_456",
        "result": "{\"success\": true, \"contact_id\": \"WysyU3RXqPcEen4mLxHV\", \"message\": \"Contact created for John\"}"
    }]
}
```

### 3. book_appointment

**Purpose**: Schedule a new appointment for a customer

**Tool ID**: `1b28e72c-aaa5-49db-abf3-eb6c57e1588c`

**Parameters**:
```json
{
    "contact_id": "WysyU3RXqPcEen4mLxHV",
    "date": "2025-10-15",
    "time": "2:00 PM",
    "service": "Plumbing Repair",
    "address": "123 Main St, Nashville, TN",
    "email": "john.smith@example.com"
}
```

**Example VAPI Payload**:
```json
{
    "message": {
        "toolCalls": [{
            "id": "apt_789",
            "function": {
                "name": "book_appointment",
                "arguments": {
                    "contact_id": "WysyU3RXqPcEen4mLxHV",
                    "date": "2025-10-15",
                    "time": "2:00 PM",
                    "service": "Plumbing Repair",
                    "address": "123 Main St, Nashville, TN",
                    "email": "john.smith@example.com"
                }
            }
        }]
    },
    "call": {"id": "call_ghi789"}
}
```

**Expected Response**:
```json
{
    "results": [{
        "toolCallId": "apt_789",
        "result": "{\"success\": true, \"appointment_id\": \"wxoAD3x0D4K8NY1TXj53\", \"message\": \"Appointment booked for 2025-10-15 at 2:00 PM\"}"
    }]
}
```

### 4. reschedule_appointment

**Purpose**: Reschedule an existing appointment to a new date and time

**Tool ID**: `90603852-f8e5-49eb-b140-eb33d88fc8da`

**Parameters**:
```json
{
    "appointment_id": "wxoAD3x0D4K8NY1TXj53",
    "new_date": "2025-10-16",
    "new_time": "3:00 PM",
    "reason": "Customer requested reschedule"
}
```

### 5. cancel_appointment

**Purpose**: Cancel an existing appointment

**Tool ID**: `cde3b4e5-b85d-4a01-bf5f-d3de5ff5530d`

**Parameters**:
```json
{
    "appointment_id": "wxoAD3x0D4K8NY1TXj53",
    "reason": "Customer requested cancellation"
}
```

### 6. create_lead

**Purpose**: Create a new lead for potential customers

**Tool ID**: `73430e27-605c-451b-aade-442db1851b30`

**Parameters**:
```json
{
    "first_name": "Jane",
    "last_name": "Doe",
    "phone": "+1-865-555-9876",
    "email": "jane.doe@example.com",
    "issue": "Clogged drain",
    "urgency": "normal"
}
```

### 7. get_contact_info

**Purpose**: Retrieve contact information from the CRM system

**Tool ID**: `ef871542-2835-4e7e-9cd2-e9a18bc56c66`

**Parameters**:
```json
{
    "phone": "+1-865-555-1234",
    "email": "john.smith@example.com",
    "name": "John Smith"
}
```

### 8. check_availability

**Purpose**: Check if specific time slots are available for appointments

**Tool ID**: `ca021a04-6263-44ea-ad22-013c62ad88dc`

**Parameters**:
```json
{
    "date": "2025-10-15",
    "time": "morning",
    "urgency": "emergency"
}
```

### 9. update_lead_info

**Purpose**: Update existing lead or contact information

**Tool ID**: `dfd4e706-7d50-4598-9038-8254fc993932`

**Parameters**:
```json
{
    "contact_id": "WysyU3RXqPcEen4mLxHV",
    "name": "John Smith Jr.",
    "phone": "+1-865-555-1234",
    "email": "john.smith.jr@example.com",
    "notes": "Prefers morning appointments",
    "issue": "Updated issue description"
}
```

## Usage Examples

### Setting Up a New VAPI Assistant with Tools

1. **Create the assistant** in VAPI dashboard
2. **Add tool IDs** to the assistant configuration:

```json
{
    "model": {
        "model": "gpt-4o-mini",
        "toolIds": [
            "14d2bf26-c1ca-4fc7-a780-1e3bac2b3b1b",
            "674bcfcf-c956-43b0-ba89-ec090073d96c",
            "1b28e72c-aaa5-49db-abf3-eb6c57e1588c",
            "90603852-f8e5-49eb-b140-eb33d88fc8da",
            "cde3b4e5-b85d-4a01-bf5f-d3de5ff5530d",
            "73430e27-605c-451b-aade-442db1851b30",
            "ef871542-2835-4e7e-9cd2-e9a18bc56c66",
            "ca021a04-6263-44ea-ad22-013c62ad88dc",
            "dfd4e706-7d50-4598-9038-8254fc993932"
        ]
    }
}
```

### Typical Call Flow Example

1. **Customer calls**: "Hi, I need a plumber for a leaky faucet"
2. **AI responds**: "I can help you with that. Let me get your information."
3. **AI calls**: `get_contact_info` with caller ID
4. **If new customer**: AI calls `create_contact` or `create_lead`
5. **AI asks**: "When would you like us to come out?"
6. **AI calls**: `get_free_slots` with requested date
7. **AI offers**: "We have availability at 2 PM and 4 PM tomorrow"
8. **Customer chooses**: "2 PM works great"
9. **AI calls**: `book_appointment` with all details
10. **AI confirms**: "Perfect! Your appointment is scheduled for tomorrow at 2 PM"

### Testing Individual Functions

```bash
# Test create_contact
curl -X POST "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call" \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "toolCalls": [{
        "id": "test_contact",
        "function": {
          "name": "create_contact",
          "arguments": "{\"name\":\"Test User\",\"phone\":\"+1-555-123-4567\",\"email\":\"test@example.com\"}"
        }
      }]
    },
    "call": {"id": "test_call"}
  }'

# Test get_free_slots  
curl -X POST "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call" \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "toolCalls": [{
        "id": "test_slots",
        "function": {
          "name": "get_free_slots",
          "arguments": "{\"date\":\"2025-10-15\",\"timezone\":\"America/New_York\"}"
        }
      }]
    },
    "call": {"id": "test_call"}
  }'
```

## Testing & Debugging

### Logging Configuration

The system uses comprehensive logging for debugging:

```python
# Key log points in vapi_webhooks.py
logger.info(f"VAPI webhook received - full data: {webhook_data}")
logger.info(f"Processing function: {function_name} with args: {arguments}")
logger.info(f"Function {function_name} returned: {result}")

# GHL Integration logging
logger.info(f"Creating GHL contact: {contact_data}")
logger.info(f"Created GHL contact: {result.get('id')}")
logger.error(f"Failed to create GHL contact: {response.status} - {error_text}")
```

### Monitoring Tools

1. **Railway Logs**: View real-time application logs
2. **VAPI Dashboard**: Monitor call flows and function calls
3. **GHL Dashboard**: Verify contacts and appointments are created

### Common Debug Commands

```bash
# Check server status
curl -I https://voice-agent-platform-production.up.railway.app/

# Test webhook endpoint
curl -X POST "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call" \
  -H "Content-Type: application/json" \
  -d '{"test": "webhook"}'

# Verify GHL API access
curl -X GET "https://services.leadconnectorhq.com/contacts/?locationId=nzRSWNuVjRpYxyPoZYx6&limit=1" \
  -H "Authorization: Bearer pit-5a20c3c2-53ec-46e0-9a65-5da518696691" \
  -H "Version: 2021-07-28"
```

## Troubleshooting

### Common Issues & Solutions

| Issue | Symptoms | Solution |
|-------|----------|----------|
| **Tool calls not working** | VAPI returns "No tool calls found" | 1. Check webhook URL in tool configuration<br>2. Verify tool IDs in assistant<br>3. Check server accessibility |
| **GHL 403 errors** | "Token does not have access to this location" | 1. Verify PIT token is correct<br>2. Ensure locationId is included in requests<br>3. Check token permissions |
| **Appointment booking fails** | "Slot not available" errors | 1. Use future dates only<br>2. Add `ignoreFreeSlotValidation: true`<br>3. Check calendar ID configuration |
| **JSON parsing errors** | Function arguments not parsed | 1. Ensure arguments are valid JSON<br>2. Check for string vs object format<br>3. Verify parameter names match |
| **Environment variables not loaded** | Settings showing as None | 1. Restart Railway application<br>2. Verify environment variables in Railway<br>3. Check alias mapping in config.py |

### Error Response Formats

```json
// Tool call error
{
    "results": [{
        "toolCallId": "test_123",
        "error": "Function failed: Invalid parameters"
    }]
}

// Webhook error
{
    "error": "No tool calls found in webhook data"
}

// GHL API error  
{
    "success": false,
    "error": "GHL create appointment failed: 403"
}
```

### Debugging Checklist

- [ ] **VAPI Configuration**
  - [ ] Correct webhook URL in tool definitions
  - [ ] Tool IDs added to assistant
  - [ ] API key has proper permissions
  
- [ ] **FastAPI Backend**
  - [ ] Server is running and accessible
  - [ ] Environment variables are set
  - [ ] Logs show incoming webhooks
  
- [ ] **GHL Integration**
  - [ ] PIT token is valid
  - [ ] Location ID and Calendar ID are correct
  - [ ] API calls use proper headers and format

## Best Practices

### Security
1. **Protect API Keys**: Never commit API keys to version control
2. **Use Environment Variables**: Store all sensitive data in environment variables
3. **Validate Inputs**: Always validate and sanitize function parameters
4. **Rate Limiting**: Implement rate limiting for webhook endpoints

### Performance
1. **Async Operations**: Use async/await for all I/O operations
2. **Connection Pooling**: Reuse HTTP connections for GHL API calls
3. **Caching**: Cache frequently accessed data like contact lookups
4. **Error Handling**: Implement comprehensive error handling with fallbacks

### Reliability
1. **Fallback Mechanisms**: Always provide fallback responses when external APIs fail
2. **Retry Logic**: Implement retry logic for transient failures
3. **Health Checks**: Monitor endpoint health and availability
4. **Graceful Degradation**: System should continue functioning even if GHL is unavailable

### Code Organization
1. **Separation of Concerns**: Keep webhook handling, business logic, and API integration separate
2. **Type Hints**: Use Python type hints for better code documentation
3. **Error Messages**: Provide clear, actionable error messages
4. **Logging**: Log all important events and errors for debugging

### Testing
1. **Unit Tests**: Test individual function handlers
2. **Integration Tests**: Test end-to-end webhook flows
3. **Mock External APIs**: Use mocks for testing without hitting real APIs
4. **Load Testing**: Test webhook endpoint under realistic call volumes

---

## Appendix

### Environment Variables Reference

```bash
# VAPI Configuration
VAPI_API_KEY=eff515ee-75d9-447c-b445-4c87e32fa4a9

# GoHighLevel Configuration  
GHL_PIT_TOKEN=pit-5a20c3c2-53ec-46e0-9a65-5da518696691
GHL_LOCATION_ID=nzRSWNuVjRpYxyPoZYx6
GHL_BASE_URL=https://services.leadconnectorhq.com
GHL_CALENDAR_ID=WXx2zpJfOCPuIolzdxZq

# Server Configuration
PORT=8000
HOST=0.0.0.0
```

### Complete Tool IDs List

```bash
# Production Tool IDs (created 2025-09-10)
get_free_slots:         14d2bf26-c1ca-4fc7-a780-1e3bac2b3b1b
create_contact:         674bcfcf-c956-43b0-ba89-ec090073d96c
book_appointment:       1b28e72c-aaa5-49db-abf3-eb6c57e1588c
reschedule_appointment: 90603852-f8e5-49eb-b140-eb33d88fc8da
cancel_appointment:     cde3b4e5-b85d-4a01-bf5f-d3de5ff5530d
create_lead:            73430e27-605c-451b-aade-442db1851b30
get_contact_info:       ef871542-2835-4e7e-9cd2-e9a18bc56c66
check_availability:     ca021a04-6263-44ea-ad22-013c62ad88dc
update_lead_info:       dfd4e706-7d50-4598-9038-8254fc993932
```

### Useful Commands Reference

```bash
# Start FastAPI server locally
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload --log-level debug

# List all VAPI tools
curl --location 'https://api.vapi.ai/tool' \
--header 'Authorization: Bearer eff515ee-75d9-447c-b445-4c87e32fa4a9'

# Test GHL API directly
curl -X POST "https://services.leadconnectorhq.com/calendars/events/appointments" \
  -H "Authorization: Bearer pit-5a20c3c2-53ec-46e0-9a65-5da518696691" \
  -H "Content-Type: application/json" \
  -H "Version: 2021-07-28" \
  -d '{"calendarId":"WXx2zpJfOCPuIolzdxZq","locationId":"nzRSWNuVjRpYxyPoZYx6","contactId":"CONTACT_ID","startTime":"2025-10-15T14:00:00"}'

# Deploy to Railway
git add . && git commit -m "Update tools" && git push origin main
```

This comprehensive guide should serve as the definitive reference for understanding, implementing, and maintaining the VAPI tools integration with GHL and FastAPI.

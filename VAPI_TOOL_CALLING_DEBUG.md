# VAPI Tool Calling Debug Guide

## 🚨 **Current Issues Identified**

### 1. **Wrong Server URL in VAPI Configuration**

**Problem**: Your VAPI assistant configurations have incorrect webhook URLs:

```json
// ❌ WRONG (from config/vapi/tennessee_standard_assistant.json)
"serverUrl": "https://your-domain.com/webhooks/vapi/function-call"

// ❌ WRONG (from config/vapi/eryn_backup.json) 
"server": {"url": "https://stlvaccvefoognpcqkaf.supabase.co/functions/v1/vapi-webhook"}
```

**✅ CORRECT URL should be:**
```
https://YOUR-ACTUAL-DOMAIN.com/webhooks/vapi/function-call
```

### 2. **Missing Dependency Fixed**
- ✅ `pydantic-settings` is now installed in venv

### 3. **Function Handler Ready**
Your `FastVAPIFunctionHandler` already supports:
- ✅ `get_free_slots` - GHL calendar integration
- ✅ `check_availability` - Mock availability  
- ✅ `create_contact` - GHL contact creation
- ✅ `book_appointment` - Appointment booking

## 🎯 **Where VAPI Tool Calls Go**

### **Correct FastAPI Endpoint:**
```
POST /webhooks/vapi/function-call
```

### **Handler Location:**
```
src/api/webhooks/vapi_webhooks.py:66
```

### **Function Router:**
```python
src/services/vapi/fast_function_handlers.py
class FastVAPIFunctionHandler:
    def __init__(self):
        self.function_map = {
            "get_free_slots": self.handle_get_free_slots_fast,  # ← Available slots
            "check_availability": self.handle_check_availability_fast,
            "create_contact": self.handle_create_contact_fast,
            "book_appointment": self.handle_book_appointment_fast,
        }
```

## 🔍 **Debugging Steps**

### **Step 1: Fix VAPI Configuration**
Update your VAPI assistant with correct server URL:

```json
{
  "serverUrl": "https://YOUR-ACTUAL-NGROK-OR-DOMAIN.com/webhooks/vapi/function-call",
  "serverMessages": ["function-call", "tool-calls"]
}
```

### **Step 2: Start Application with Logging**
```bash
# Activate virtual environment
source venv/bin/activate

# Start with debug logging
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --log-level debug --reload
```

### **Step 3: Test Webhook Endpoint**
```bash
# Test endpoint accessibility
curl -X POST http://localhost:8000/webhooks/vapi/function-call \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "toolCalls": [{
        "id": "test_123",
        "function": {
          "name": "get_free_slots",
          "arguments": "{\"calendarId\":\"test\",\"startDate\":\"2025-01-10\",\"endDate\":\"2025-01-17\"}"
        }
      }]
    },
    "call": {"id": "test_call"}
  }'
```

### **Step 4: Check Function Handler**
Test specific function:
```bash
curl -X POST http://localhost:8000/webhooks/vapi/function-call \
  -H "Content-Type: application/json" \
  -d '{
    "message": {
      "toolCalls": [{
        "id": "avail_123", 
        "function": {
          "name": "check_availability",
          "arguments": "{\"date\":\"2025-01-15\",\"time\":\"2:00 PM\"}"
        }
      }]
    },
    "call": {"id": "test_call"}
  }'
```

## 📋 **VAPI Tool Definitions**

### **For Available Slots (GHL Integration):**
```json
{
  "name": "get_free_slots",
  "description": "Get available appointment slots from calendar",
  "parameters": {
    "type": "object",
    "properties": {
      "calendarId": {"type": "string", "description": "Calendar ID"},
      "startDate": {"type": "string", "description": "Start date YYYY-MM-DD"},
      "endDate": {"type": "string", "description": "End date YYYY-MM-DD"},
      "timeZone": {"type": "string", "description": "Timezone (default: America/New_York)"}
    },
    "required": ["calendarId", "startDate", "endDate"]
  }
}
```

### **For Quick Availability Check:**
```json
{
  "name": "check_availability", 
  "description": "Check availability for a specific date/time",
  "parameters": {
    "type": "object",
    "properties": {
      "date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
      "time": {"type": "string", "description": "Preferred time"},
      "service_type": {"type": "string", "description": "Type of service"}
    },
    "required": ["date"]
  }
}
```

## 🐛 **Common Issues & Solutions**

### **Issue 1: No Tool Calls Received**
- ✅ **Check**: VAPI server URL points to your actual domain
- ✅ **Check**: Application is running and accessible
- ✅ **Check**: Tool definitions are in VAPI assistant config

### **Issue 2: Function Not Found**
- ✅ **Check**: Function name matches exactly in `function_map`
- ✅ **Check**: Function handler is implemented
- ✅ **Check**: Arguments are properly formatted JSON

### **Issue 3: GHL Integration Fails**
- ✅ **Check**: GHL credentials configured in environment
- ✅ **Check**: Calendar ID is valid
- ✅ **Check**: GHL authentication succeeds

## 🚀 **Quick Fix Checklist**

1. **[ ]** Update VAPI assistant `serverUrl` to correct domain
2. **[ ]** Start application: `source venv/bin/activate && python3 -m uvicorn src.main:app --reload`  
3. **[ ]** Test webhook: `curl -X POST localhost:8000/webhooks/vapi/function-call`
4. **[ ]** Check logs for function calls being received
5. **[ ]** Verify GHL credentials for `get_free_slots`

## 📊 **Expected Log Output**

When working correctly, you should see:
```
INFO:     VAPI tool-calls webhook: 1 calls for call xyz123
INFO:     Processing function: get_free_slots with args: {'calendarId': 'cal_123', 'startDate': '2025-01-15'}
INFO:     Getting free slots for calendar cal_123 from 2025-01-15 to 2025-01-22
INFO:     Function get_free_slots returned: {'success': True, 'message': 'Available slots retrieved'}
```

## 🔧 **Next Steps**

1. **Update VAPI Configuration** with correct webhook URL
2. **Start Application** with proper logging
3. **Test Function Calls** using curl or VAPI dashboard
4. **Monitor Logs** for debugging information
5. **Verify GHL Integration** for calendar functionality

# VAPI-GHL Troubleshooting Guide

## Quick Diagnostics

### Test Individual Functions
```bash
# Test create lead
curl -X POST "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call" \
  -H "Content-Type: application/json" \
  -d '{"message":{"toolCallList":[{"id":"test","name":"create_lead","arguments":{"first_name":"Test","last_name":"User","phone":"+1-555-0001","email":"test@example.com","plumbing_issue":"Test","urgency":"low"}}]},"call":{"id":"test"}}'

# Test get free slots
curl -X POST "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call" \
  -H "Content-Type: application/json" \
  -d '{"message":{"toolCallList":[{"id":"test","name":"get_free_slots","arguments":{"date":"2025-09-15"}}]},"call":{"id":"test"}}'
```

## Common Issues & Solutions

### 1. **422 Errors on Reschedule**
**Cause**: Missing timezone in datetime format
**Fix**: Ensure datetime includes `-04:00` timezone
```python
new_datetime = parsed_dt.strftime("%Y-%m-%dT%H:%M:%S-04:00")
```

### 2. **Cancel Function Hanging**
**Cause**: No timeout on async requests
**Fix**: Add timeout wrapper
```python
async with asyncio.timeout(10):
    async with session.delete(url, json={}, headers=headers) as response:
```

### 3. **Field Name Errors**
**Cause**: Snake_case vs camelCase mismatch
**Fix**: Use direct GHL format
```python
# Good
{"firstName": "John", "lastName": "Doe"}
# Bad  
{"first_name": "John", "last_name": "Doe"}
```

### 4. **API Version Mismatches**
**Solution**: Use correct versions per endpoint:
- Free Slots: `2021-04-15`
- Book Appointment: `2021-07-28`
- Reschedule: `2021-04-15` 
- Cancel: `2021-04-15`

### 5. **No Available Slots**
**Debug**: Check if date format is correct
```bash
# Working format
startDate=1757545200000&endDate=1757717999000
```

## Environment Check
```bash
echo "GHL_PIT_TOKEN: ${GHL_PIT_TOKEN:0:10}..."
echo "GHL_LOCATION_ID: $GHL_LOCATION_ID"
echo "GHL_CALENDAR_ID: $GHL_CALENDAR_ID"
```

## Direct GHL API Testing
```bash
# Test authentication
curl -H "Authorization: Bearer $GHL_PIT_TOKEN" \
     -H "Version: 2021-04-15" \
     "https://services.leadconnectorhq.com/calendars/$GHL_CALENDAR_ID/free-slots?startDate=1757545200000&endDate=1757717999000"
```

## Logs to Check
- Railway application logs
- VAPI webhook logs  
- GHL API response codes
- Function handler error messages

## Quick Fixes
1. **Redeploy**: Often resolves stale code issues
2. **Check env vars**: Ensure all GHL credentials are set
3. **Verify API versions**: Use correct versions per endpoint
4. **Test direct API**: Isolate if issue is in our code or GHL
5. **Check timeouts**: Add timeouts to prevent hanging

## Emergency Fallback
If all else fails, the system can temporarily use local booking while GHL issues are resolved (though this has been removed in production for data integrity).

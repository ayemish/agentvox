# 🚀 VAPI + GHL Complete Integration Setup Guide

## 📋 Overview

This guide walks you through setting up the complete VAPI → FastAPI → GHL integration for Tennessee Standard Plumbing.

**Architecture:**
```
Customer calls → VAPI Assistant → Function Calls → FastAPI → GHL CRM
                                              ↓
                              Supabase (conversation storage)
```

## ✅ Prerequisites

1. **VAPI Account & API Key**
   - Sign up at [vapi.ai](https://vapi.ai)
   - Get your API key from dashboard
   - Add to `.env`: `VAPI_API_KEY=your_api_key_here`

2. **GHL Account & Integration**
   - GoHighLevel account with API access
   - PIT (Private Integration Token) 
   - Location ID and Calendar ID
   - All GHL credentials in `.env`

3. **Domain for Webhooks**
   - Deployed app with public URL (Heroku, Railway, etc.)
   - SSL certificate (required for webhooks)

## 🔧 Step 1: Environment Setup

Make sure your `.env` file has:

```bash
# VAPI Configuration
VAPI_API_KEY=your_vapi_api_key
VAPI_ASSISTANT_ID=will_be_set_automatically
VAPI_WEBHOOK_SECRET=your_webhook_secret_key

# GHL Configuration  
GHL_PIT_TOKEN=your_ghl_pit_token
GHL_LOCATION_ID=your_location_id
GHL_CALENDAR_ID=your_calendar_id
GHL_ACCOUNT_NAME=tennessee_standard

# Supabase Configuration
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_key

# LangSmith (optional)
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=default
```

## 🤖 Step 2: Configure VAPI Assistant

Run the setup script:

```bash
python3 setup_vapi_integration.py
```

This will:
- ✅ Create/update VAPI assistant with Tennessee Standard configuration
- ✅ Set up function calling endpoints
- ✅ Configure webhook URLs
- ✅ Save assistant ID to .env

### Manual VAPI Dashboard Setup

1. **Go to VAPI Dashboard**
2. **Phone Numbers**: Purchase/import a number
3. **Assign Number**: Link to your Tennessee Standard assistant
4. **Test Call**: Call the number to verify

## 🌐 Step 3: Deploy Your App

Deploy to a platform with SSL:

**Heroku:**
```bash
git add .
git commit -m "Add VAPI integration"
git push heroku main
```

**Railway:**
```bash
railway login
railway link
railway up
```

**Your app needs these endpoints accessible:**
- `POST /webhooks/vapi/function-call`
- `POST /webhooks/vapi/call-started` 
- `POST /webhooks/vapi/call-ended`
- `POST /webhooks/ghl`

## 🔗 Step 4: Update VAPI Webhook URLs

After deployment, update your assistant:

1. **Get your public URL** (e.g., `https://your-app.herokuapp.com`)
2. **Update assistant config:**
   ```bash
   # Edit config/vapi/tennessee_standard_assistant.json
   # Change serverUrl to: https://your-app.herokuapp.com/webhooks/vapi/function-call
   ```
3. **Re-run setup script:**
   ```bash
   python3 setup_vapi_integration.py
   ```

## 📡 Step 5: Configure GHL Webhooks

1. **Go to GHL → Settings → Integrations → Webhooks**
2. **Add New Webhook:**
   - URL: `https://your-app.herokuapp.com/webhooks/ghl`
   - Events: `InboundMessage`, `ProviderInboundMessage`
   - Method: POST
3. **Save & Test**

## 🧪 Step 6: Test Integration

### Local Testing
```bash
# Start your app locally
python3 -m src.main

# Run integration tests
python3 test_vapi_integration.py
```

### Production Testing
```bash
# Test against deployed app
python3 test_vapi_integration.py https://your-app.herokuapp.com
```

### Real Call Testing
1. **Call your VAPI number**
2. **Say:** "Hi, I'm John Smith and my water heater is leaking"
3. **Verify:**
   - Lead created in GHL
   - Appointment booking works
   - Call transcript stored

## 📊 Step 7: Monitor & Debug

### Real-time Monitoring
```bash
# Check logs
heroku logs --tail  # or your platform's log command

# Test specific endpoints
curl -X GET https://your-app.herokuapp.com/demo/ghl-status
curl -X POST https://your-app.herokuapp.com/demo/test-ghl-messaging
```

### Debug Checklist
- ✅ VAPI assistant functions configured
- ✅ Webhook URLs publicly accessible
- ✅ GHL authentication working
- ✅ Database connections active
- ✅ All environment variables set

## 🎯 Complete Call Flow Example

```
1. Customer calls: (865) 555-PIPE
   ↓
2. VAPI: "Hi! This is Tennessee Standard Plumbing..."
   ↓
3. Customer: "Hi, I'm John and my water heater is leaking!"
   ↓
4. VAPI calls: create_lead(name="John", issue="water heater leak", urgency="high")
   ↓
5. FastAPI → GHL: Creates contact with emergency tag
   ↓
6. VAPI: "I've got your information. Let me check our availability..."
   ↓
7. VAPI calls: check_availability(date="2024-01-16")
   ↓ 
8. FastAPI → GHL: Returns available slots
   ↓
9. VAPI: "I can get someone there at 2 PM today. Does that work?"
   ↓
10. Customer: "Perfect!"
    ↓
11. VAPI calls: book_appointment(contact_id="...", datetime="2024-01-16T14:00:00Z")
    ↓
12. FastAPI → GHL: Books appointment, sends confirmation SMS
    ↓
13. VAPI: "Great! You're all set for 2 PM today. Our technician will call 15 minutes before arriving."
    ↓
14. Call ends → transcript stored → follow-up workflows triggered
```

## 🎉 Success! 

Your VAPI + GHL integration is now live! 

### Next Steps:
1. **Monitor real calls** for the first few days
2. **Adjust assistant prompts** based on customer interactions  
3. **Add more CRM integrations** (ServiceTitan, Boulevard)
4. **Scale to more industries** (HVAC, real estate, etc.)

### Support:
- Check logs for webhook debugging
- Test individual endpoints with curl
- Use LangSmith for AI agent tracing
- Monitor GHL contact creation

**Tennessee Standard is now powered by AI! 🚀**

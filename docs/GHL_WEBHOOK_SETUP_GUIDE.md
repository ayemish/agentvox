
# GoHighLevel Webhook Setup Guide

## Overview
This guide will configure GHL to send webhooks to your AI Voice Agent Platform for intelligent message handling and post-call follow-ups.

## Your Platform URLs
- **Production URL**: `https://voice-agent-platform-production.up.railway.app/`
- **Webhook Endpoint**: `https://voice-agent-platform-production.up.railway.app/webhooks/ghl`

## Step-by-Step Setup

### Step 1: Access GHL Webhook Settings
1. Log into your **GoHighLevel** dashboard
2. Navigate to **Settings** → **Integrations** → **Webhooks**
3. Click **"Add Webhook"** or **"Create Webhook"**

### Step 2: Configure Primary Webhook
Fill out the webhook form with these exact details:

**Webhook Configuration:**
- **Name**: `AI Voice Agent Platform`
- **Webhook URL**: `https://voice-agent-platform-production.up.railway.app/webhooks/ghl`
- **Method**: `POST`
- **Status**: `Active` ✅

### Step 3: Select Events to Send

Enable these webhook events (check all that apply to your business):

#### **Required Events:**
- ✅ **Inbound Message** - When customers send SMS messages
- ✅ **Inbound Email** - When customers send emails
- ✅ **Inbound FB Message** - Facebook Messenger messages
- ✅ **Inbound IG Message** - Instagram direct messages
- ✅ **Inbound Chat Message** - Website chat messages
- ✅ **Inbound WhatsApp Message** - WhatsApp messages (if using)
- ✅ **Inbound GMB Message** - Google My Business messages

#### **Optional Events (Recommended):**
- ✅ **Contact Created** - When new contacts are added
- ✅ **Contact Updated** - When contact information changes
- ✅ **Appointment Created** - When appointments are booked
- ✅ **Appointment Updated** - When appointments are modified
- ✅ **Note Added** - When notes are added to contacts

### Step 4: Authentication (Optional but Recommended)
If GHL offers webhook authentication:
- **Secret Key**: Create a secure secret key
- **Signature Validation**: Enable if available

### Step 5: Save and Test

1. Click **"Save Webhook"** or **"Create"**
2. GHL should show the webhook as **Active**

## Testing Your Setup

### Test 1: Send SMS to Your GHL Number
1. **Send a text** to your GHL phone number from your personal phone
2. **Message example**: "Hi, what are your hours?"
3. **Expected result**: You should receive an AI-generated response within seconds

### Test 2: Check Platform Logs
1. **Go to Railway dashboard**: [https://railway.app](https://railway.app)
2. **Open your project**: Voice Agent Platform
3. **View logs** for entries like:
   ```
   GHL webhook received: InboundMessage
   Master orchestrator routed to communication
   AI response sent successfully
   ```

### Test 3: Send Email Test
1. **Send email** to your GHL email address
2. **Expected result**: AI should respond via email thread

## Webhook URL Reference

### Main Webhook (Configure in GHL)
```
https://voice-agent-platform-production.up.railway.app/webhooks/ghl
```

### VAPI Webhooks (Already configured)
```
https://voice-agent-platform-production.up.railway.app/webhooks/vapi/call-started
https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call
https://voice-agent-platform-production.up.railway.app/webhooks/vapi/call-ended
```

## What Each Event Does

| GHL Event | What It Triggers | AI Response |
|-----------|-----------------|-------------|
| **Inbound SMS** | Customer texts your number | AI analyzes and responds via SMS |
| **Inbound Email** | Customer emails you | AI responds in email thread |
| **Facebook Message** | Customer messages FB page | AI responds via Facebook |
| **Instagram DM** | Customer sends IG message | AI responds via Instagram |
| **Website Chat** | Customer uses chat widget | AI responds in chat |
| **Contact Created** | New contact added to GHL | AI can trigger welcome sequence |
| **Appointment Created** | New appointment booked | AI can send confirmation |

## Expected Message Flow

### Inbound Message Flow
```
1. Customer sends message to GHL number/email/social
2. GHL receives message
3. GHL sends webhook to your platform ✉️
4. AI agents analyze message and intent 🤖
5. AI crafts intelligent response 💭
6. Response sent back through GHL 📤
7. Customer receives AI response 👤
```

### Post-Call SMS Flow (Automatic)
```
1. VAPI voice call ends
2. Platform receives call-ended webhook
3. AI analyzes call transcript and outcome 🤖
4. AI decides if follow-up SMS needed 🤔
5. If needed: AI crafts personalized SMS 💭
6. SMS sent through GHL to customer 📱
```

## Troubleshooting

### Webhook Not Receiving Events
1. **Check URL**: Ensure exact URL copied: `https://voice-agent-platform-production.up.railway.app/webhooks/ghl`
2. **Check Events**: Make sure "Inbound Message" is checked
3. **Check Status**: Webhook should be "Active"
4. **Check Platform**: Verify Railway app is running

### Messages Not Getting Responses
1. **Check Railway logs** for webhook receipt
2. **Verify GHL credentials** in your platform environment variables
3. **Test platform directly** by visiting: `https://voice-agent-platform-production.up.railway.app/docs`

### Getting Error Responses
1. Check Railway logs for error details
2. Verify your GHL API permissions include messaging
3. Ensure GHL location ID is correct in environment variables

## Environment Variables Check

Make sure these are set in your Railway environment:
```
GHL_PIT_TOKEN=pit-5a20c3c2-53ec-46e0-9a65-5da518696691
GHL_LOCATION_ID=nzRSWNuVjRpYxyPoZYx6
GHL_BASE_URL=https://services.leadconnectorhq.com
```

## Success Indicators

✅ **Webhook configured and active in GHL**
✅ **Test SMS receives AI response**  
✅ **Railway logs show webhook events**
✅ **AI responses are contextual and helpful**
✅ **Post-call SMS sent automatically after voice calls**

## Support

If you encounter issues:
1. Check Railway deployment logs
2. Verify GHL webhook configuration matches exactly
3. Test with simple SMS first before trying other channels
4. Ensure all environment variables are properly set

Your AI Voice Agent Platform is now ready to handle all customer communications intelligently across every channel!
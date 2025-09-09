# Messaging Flow Documentation

## Overview

The platform handles all messaging through an AI-first approach, with intelligent routing and context-aware responses across multiple channels.

## Messaging Channels Supported

### Inbound (GHL → AI Agents)
- **SMS** - Text messages
- **Email** - Email threads with proper threading
- **Facebook Messenger** - FB DMs and page messages
- **Instagram DMs** - Direct messages
- **Website Chat** - Live chat widget
- **WhatsApp** - WhatsApp messages
- **Google My Business** - Review responses and messages

### Outbound (AI Agents → GHL)
- Same channels as inbound
- AI intelligently chooses channel based on context
- Maintains conversation threading

## Message Flow Architecture

### Inbound Messages
```
Customer Message → GHL → Webhook → Master Orchestrator → Communication Agent → AI Response → GHL → Customer
```

### Post-Call SMS Follow-up
```
VAPI Call Ends → Webhook → Master Orchestrator → CRM Integration Agent → AI Analysis → SMS (if needed) → GHL → Customer
```

## How It Works

### 1. Inbound Message Processing

When a customer sends a message via any channel:

1. **GHL receives message** and sends webhook to `/webhooks/ghl`
2. **Channel detection** - System automatically detects channel type (SMS, email, FB, etc.)
3. **AI routing** - Master Orchestrator analyzes message and routes to appropriate agent
4. **Intelligent response** - Communication Agent crafts contextual response
5. **Channel-aware delivery** - Response sent back through same channel with proper formatting

### 2. Post-Call SMS Follow-up

When a VAPI call ends:

1. **Call analysis** - VAPI provides transcript, summary, and structured data
2. **AI decision making** - CRM Integration Agent analyzes if follow-up is needed:
   ```
   - Was appointment scheduled? → Send confirmation SMS
   - Was it emergency? → Send status update
   - Need callback? → Send callback confirmation
   - General inquiry? → AI decides based on context
   ```
3. **Intelligent SMS generation** - AI crafts appropriate message (under 160 chars)
4. **Execution** - SMS sent through GHL, contact updated with notes

### Example AI Decision Process

The AI analyzes each call and decides:

**Appointment Call Example:**
```json
{
  "send_sms": true,
  "sms_message": "Hi John! Your plumbing appointment is confirmed for Tuesday 3/15 at 2pm. Reply to reschedule.",
  "reasoning": "Customer scheduled appointment, needs confirmation for peace of mind",
  "other_actions": ["schedule_reminder_24h_before"]
}
```

**Emergency Call Example:**
```json
{
  "send_sms": true,
  "sms_message": "Emergency team notified for your water leak. Technician arriving within 2 hours. Reply if urgent.",
  "reasoning": "Emergency situation requires immediate follow-up and status updates",
  "other_actions": ["priority_dispatch", "followup_in_30min"]
}
```

**General Inquiry Example:**
```json
{
  "send_sms": false,
  "sms_message": null,
  "reasoning": "Customer got all information they needed during call, no follow-up required",
  "other_actions": []
}
```

## Configuration

### For Each Business/Industry:
- **Emergency keywords** - Triggers priority handling
- **Service types** - Affects appointment messaging
- **Business hours** - Affects callback scheduling
- **Brand voice** - Affects message tone and style

### GHL Setup Required:
1. **Webhook endpoints** configured to point to your platform
2. **API credentials** with messaging permissions
3. **Phone number** configured for SMS
4. **Email/social accounts** connected for multi-channel

## AI Agent Responsibilities

### Communication Agent
- Handles all inbound message processing
- Crafts contextual responses
- Maintains conversation threading
- Manages multi-channel communication preferences

### CRM Integration Agent  
- Handles post-call follow-up analysis
- Makes AI-driven decisions about messaging
- Updates contact records with interaction history
- Manages appointment confirmations and reminders

### Master Orchestrator
- Routes messages to appropriate agents
- Prioritizes emergency communications
- Ensures proper agent handoffs

## Benefits of This Approach

1. **Intelligent Routing** - Right message, right channel, right time
2. **Context Awareness** - AI understands full conversation history
3. **Channel Optimization** - Responds appropriately for each platform
4. **Personalization** - Messages tailored to customer and situation
5. **Scalability** - Handles multiple channels without complexity
6. **Learning** - AI improves responses based on outcomes

## Implementation Status

✅ **Inbound messaging** - Fully implemented and working
✅ **Channel detection** - All major platforms supported  
✅ **AI response generation** - Context-aware responses
✅ **Post-call SMS logic** - AI-driven follow-up decisions
⏳ **Testing needed** - Verify end-to-end flow with real calls

## Next Steps

1. Test post-call SMS with actual VAPI calls
2. Monitor AI decision quality and adjust prompts
3. Add appointment reminder scheduling
4. Implement message delivery status tracking
5. Add opt-out handling for SMS compliance

The system is designed to provide intelligent, contextual messaging that enhances customer experience while reducing manual work.
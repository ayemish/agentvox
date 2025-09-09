# Voice Agent Platform - Architecture Flow Documentation

## Overview

This document describes the correct data flow architecture for the Voice Agent Platform. The system is designed with an **AI Agent Team** at its core, processing all requests intelligently before any CRM operations.

## ⚠️ CRITICAL: Correct Architecture Flow

```
VAPI → FastAPI Webhooks → AI Agent Team → GHL/CRM
```

**NOT**: ~~VAPI → Direct GHL Sync~~

## Architecture Components

### 1. VAPI Platform (External)
- Handles voice calls
- Sends webhooks for events:
  - `call-started`
  - `function-call` (real-time during calls)
  - `call-ended`

### 2. FastAPI Webhook Endpoints (`/src/api/webhooks/`)
- **VAPI Webhooks** (`vapi_webhooks.py`)
  - `/webhooks/vapi/call-started`
  - `/webhooks/vapi/function-call`
  - `/webhooks/vapi/call-ended`
- **GHL Webhooks** (`ghl_webhooks.py`)
  - `/webhooks/ghl` (inbound messages)

### 3. AI Agent Team (`/src/agents/`)
The intelligent processing layer - ALL requests must go through here:

#### Master Orchestrator (`master_orchestrator.py`)
- Entry point for all agent processing
- Analyzes intent and urgency
- Routes to appropriate specialized agents

#### Specialized Agents:
- **UniversalVoiceAgent** - Main voice call processing
- **EmergencyAgent** - Handles urgent situations
- **AppointmentAgent** - Scheduling and availability
- **CommunicationAgent** - Multi-channel responses
- **CRMIntegrationAgent** - ALL CRM operations (GHL, ServiceTitan, etc.)
- **DataAgent** - Customer data retrieval
- **ContextAgent** - Conversation state management

### 4. Service Layer (`/src/services/`)
- **VAPI Services** (`vapi/`)
  - `FastVAPIFunctionHandler` - Provides <500ms responses
  - Background sync handlers
- **CRM Integrations** (`/src/integrations/`)
  - `ghl_integration.py` - GHL API client
  - Called ONLY by CRMIntegrationAgent

## Correct Data Flows

### Voice Call Flow
```
1. Customer makes voice call
2. VAPI handles call, sends function-call webhook
3. FastAPI endpoint receives webhook (/webhooks/vapi/function-call)
4. FastVAPIFunctionHandler provides immediate response (<500ms)
5. Request queued for AI Agent processing
6. Master Orchestrator analyzes request
7. Routes to appropriate agents (Universal → CRM Integration)
8. CRMIntegrationAgent handles GHL operations
9. Background task completes CRM sync
```

### Call Completion Flow
```
1. VAPI call ends
2. VAPI sends call-ended webhook with transcript
3. FastAPI endpoint receives webhook (/webhooks/vapi/call-ended)
4. Master Orchestrator processes completed call
5. Routes through agent team:
   - UniversalVoiceAgent extracts insights
   - DataAgent updates customer context
   - CRMIntegrationAgent syncs to GHL:
     - Creates/updates contact
     - Adds call notes and transcript
     - Creates appointments if scheduled
```

### GHL Inbound Message Flow
```
1. Customer sends SMS/Email/Chat to GHL
2. GHL sends webhook to platform
3. FastAPI endpoint receives webhook (/webhooks/ghl)
4. Master Orchestrator analyzes message
5. Routes to appropriate agents
6. CommunicationAgent crafts response
7. CRMIntegrationAgent sends response via GHL
```

## Key Design Principles

### 1. AI-First Processing
- Every request goes through AI agents
- Intelligent routing based on intent and urgency
- Context-aware processing

### 2. Fast Response, Smart Sync
- Immediate responses for voice calls (<500ms)
- Heavy operations in background tasks
- Never block real-time conversations

### 3. Centralized CRM Operations
- ALL CRM operations go through CRMIntegrationAgent
- No direct CRM calls from webhooks
- Consistent error handling and logging

### 4. Industry Overlay Architecture
- Universal core with industry-specific configs
- Configurable for different business types
- Maintains flexibility while ensuring consistency

## Common Mistakes to Avoid

### ❌ DON'T: Direct CRM Sync from Webhooks
```python
# WRONG - Bypasses AI agents
@router.post("/call-ended")
async def vapi_call_ended(request: Request):
    ghl_handler = GHLSyncHandler()
    await ghl_handler.process_completed_call(...)  # NO!
```

### ✅ DO: Route Through AI Agents
```python
# CORRECT - Uses AI agent team
@router.post("/call-ended")
async def vapi_call_ended(request: Request):
    orchestrator = MasterOrchestrator()
    await orchestrator.process(state)  # YES!
```

### ❌ DON'T: Create Direct Integration Handlers
```python
# WRONG - Creates bypass route
class GHLSyncHandler:
    async def sync_contact_from_vapi(...)  # NO!
```

### ✅ DO: Use CRMIntegrationAgent
```python
# CORRECT - CRM operations through agent
class CRMIntegrationAgent:
    async def update_contact(...)  # YES!
```

## File Structure Reference

```
/src/
├── api/
│   └── webhooks/
│       ├── vapi_webhooks.py      # VAPI webhook endpoints
│       └── ghl_webhooks.py       # GHL webhook endpoints
├── agents/
│   ├── master_orchestrator.py    # Main routing logic
│   ├── universal_agent.py        # Voice processing
│   ├── crm_integration_agent.py  # ALL CRM operations
│   └── [other agents]
├── services/
│   └── vapi/
│       └── fast_function_handlers.py  # Real-time responses
└── integrations/
    └── ghl_integration.py        # GHL API client (used by agents only)
```

## Testing the Correct Flow

To verify the architecture is working correctly:

1. Check that webhook handlers call Master Orchestrator
2. Verify no direct CRM calls from webhook endpoints
3. Ensure CRMIntegrationAgent handles all GHL operations
4. Confirm background tasks are used for heavy operations
5. Test that real-time responses are under 500ms

## Summary

The Voice Agent Platform uses an AI-first architecture where all requests are intelligently processed by the agent team before any CRM operations. This ensures:
- Consistent processing logic
- Proper error handling
- Intelligent routing
- Industry-specific customization
- Optimal performance

Always route through the AI agents - never bypass to direct CRM operations!
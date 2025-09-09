# Claude Assistant Guide - Voice Agent Platform

## Project Overview
This is a multi-industry voice agent platform that handles voice calls via VAPI and integrates with various CRMs (primarily GoHighLevel).

## ⚠️ CRITICAL ARCHITECTURE RULES

### The Golden Rule
```
VAPI → AI Agent Team → CRM
```
**NEVER**: ~~VAPI → Direct CRM~~

### Why This Matters
1. All requests must be processed by the AI Agent Team for intelligent routing
2. The Master Orchestrator determines which agents handle each request
3. CRM operations are ONLY done by the CRMIntegrationAgent
4. This ensures consistency, proper error handling, and industry-specific logic

## Key Components

### 1. Webhook Layer (`/src/api/webhooks/`)
- **Purpose**: Receive webhooks from external services
- **What it does**: Basic validation and forwards to AI agents
- **What it DOESN'T do**: Direct CRM operations

### 2. AI Agent Team (`/src/agents/`)
- **Master Orchestrator**: Routes all requests
- **Specialized Agents**: Handle specific tasks
- **CRMIntegrationAgent**: ONLY agent that talks to CRMs

### 3. Service Layer (`/src/services/`)
- **Fast Function Handlers**: Quick responses for real-time needs
- **Background Tasks**: Heavy operations that don't block

## Common Tasks

### When VAPI sends a webhook:
1. Check `/src/api/webhooks/vapi_webhooks.py`
2. Ensure it calls Master Orchestrator
3. DO NOT add direct CRM calls here

### When updating CRM integration:
1. Work in `/src/agents/crm_integration_agent.py`
2. Use existing integration clients from `/src/integrations/`
3. Never create new sync handlers that bypass agents

### When adding new functionality:
1. Decide which agent should handle it
2. Update the Master Orchestrator routing if needed
3. Keep the webhook layer thin

## Red Flags to Watch For

- Creating handlers like `GHLSyncHandler` that bypass agents
- Direct imports of integration clients in webhook files
- Any CRM operations outside of CRMIntegrationAgent
- Webhook handlers doing more than forwarding to agents

## Testing Checklist

Before committing changes:
- [ ] Webhooks only forward to Master Orchestrator?
- [ ] No direct CRM calls from webhooks?
- [ ] All CRM ops in CRMIntegrationAgent?
- [ ] Fast operations return quickly (<500ms)?
- [ ] Heavy operations use background tasks?

## Project-Specific Context

- **Industry Overlay**: Supports multiple industries (plumbing, HVAC, etc.)
- **Multi-Channel**: Handles voice, SMS, email, chat
- **Real-time Requirements**: Voice calls need <500ms responses
- **Background Sync**: Heavy operations happen asynchronously

Remember: The AI Agent Team is the brain - everything flows through it!
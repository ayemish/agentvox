# VAPI Calls API Endpoints

**Base URL**: `https://api.vapi.ai`  
**Authentication**: Bearer token required

## Table of Contents
- [List Calls](#list-calls)
- [Create Call](#create-call)
- [Get Call](#get-call)
- [Call Types and Options](#call-types-and-options)

---

## List Calls

**Endpoint**: `GET /call`  
**Source**: https://docs.vapi.ai/api-reference/calls/list

### Query Parameters
- `id` (optional): Filter by specific call ID
- `assistantId` (optional): Filter by assistant ID
- `phoneNumberId` (optional): Filter by phone number ID
- `limit` (optional): Maximum items to return (0-1000, default: 100)
- `createdAtGt/Lt/Ge/Le` (optional): Filter by creation date
- `updatedAtGt/Lt/Ge/Le` (optional): Filter by update date

### Response
Returns an array of call objects with the following properties:

#### Core Properties
- `id`: Unique call identifier
- `orgId`: Organization ID
- `type`: Call type ('inboundPhoneCall' | 'outboundPhoneCall' | 'webCall' | 'vapi.websocketCall')
- `status`: Call status (6 possible values)
- `createdAt`/`updatedAt`: ISO 8601 timestamps
- `startedAt`/`endedAt`: Call session timestamps

#### Call Details
- `endedReason`: Explanation for call termination (523 possible values)
- `phoneCallTransport`: 'sip' | 'pstn' (for phone calls)
- `destination`: Transfer destination information
- `cost`/`costBreakdown`: Call costs in USD
- `costs`: Individual component costs

#### Configuration
- `assistantId`/`assistant`: Assistant configuration
- `assistantOverrides`: Runtime assistant overrides
- `squadId`/`squad`: Squad configuration (multi-agent)
- `workflowId`/`workflow`: Workflow configuration
- `workflowOverrides`: Runtime workflow overrides
- `phoneNumberId`/`phoneNumber`: Phone number details
- `customerId`/`customer`: Customer information

#### Analysis & Artifacts
- `analysis`: Call analysis results (configure in assistant.analysisPlan)
- `artifact`: Generated artifacts (configure in assistant.artifactPlan)
- `artifactPlan`: Copy of assistant artifact plan
- `monitor`: Real-time monitoring data

#### Advanced
- `messages`: Call conversation history
- `campaignId`: Associated campaign
- `name`: Call reference name (≤40 characters)
- `schedulePlan`: Scheduling information
- `transport`: Call transport configuration

---

## Create Call

**Endpoint**: `POST /call`  
**Source**: https://docs.vapi.ai/api-reference/calls/create

### Request Body

#### Batch Calling
- `customers`: Array of customer objects for batch outbound calls

#### Basic Configuration
- `name`: Reference name (≤40 characters)
- `schedulePlan`: Schedule the call for later
- `transport`: Call transport settings

#### Agent Configuration (Choose One)
- `assistantId` + `assistant`: Use existing/transient assistant
- `squadId` + `squad`: Use existing/transient squad  
- `workflowId` + `workflow`: Use existing/transient workflow

#### Override Settings
- `assistantOverrides`: Override assistant settings (32 properties)
- `workflowOverrides`: Override workflow settings

#### Phone Calls Only
- `phoneNumberId` + `phoneNumber`: Phone number to use
- `customerId` + `customer`: Customer to call (8 properties)

### Response
Returns either:
- **Call object**: Single call details (37 properties)
- **CallBatchResponse object**: Batch call results

---

## Get Call

**Endpoint**: `GET /call/{id}`  
**Source**: https://docs.vapi.ai/api-reference/calls/get

### Path Parameters
- `id` (required): Call ID

### Response
Returns the complete call object with all properties listed in the List Calls section.

---

## Call Types and Options

### Call Types
1. **inboundPhoneCall**: Incoming phone calls
2. **outboundPhoneCall**: Outgoing phone calls  
3. **webCall**: Browser-based calls
4. **vapi.websocketCall**: WebSocket connections

### Agent Options
You can start calls with:
- **Assistant**: Single AI agent (`assistantId` or `assistant`)
- **Squad**: Multiple coordinated agents (`squadId` or `squad`)
- **Workflow**: Structured conversation flow (`workflowId` or `workflow`)

### Phone Call Transport
- **PSTN**: Traditional phone network
- **SIP**: Session Initiation Protocol

### Cost Tracking
Calls include detailed cost breakdown:
- Individual component costs (8 variants)
- Total call cost in USD
- Cost breakdown object (11 properties)

### Customer Information (Phone Calls)
Customer objects include:
- Contact details (name, phone, email)
- Address information
- Custom metadata
- Contact preferences

### Schedule Plans
- Schedule calls for future execution
- Configure timing and retry logic
- Handle timezone considerations

### Transport Configuration
- Provider-specific settings
- Quality and routing preferences  
- Fallback options

---

## Key Features

### Real-time Monitoring
- Live call listening (`monitorPlan.listenEnabled`)
- Live call control (`monitorPlan.controlEnabled`)
- Status updates and monitoring data

### Analysis & Artifacts
- Automated call analysis and summaries
- Structured data extraction
- Custom artifact generation
- Configurable storage and routing

### Batch Operations
- Create multiple outbound calls simultaneously
- Batch response handling
- Individual call tracking within batches

### Integration Points
- Webhook notifications for call events
- CRM integration via customer objects
- Campaign association for marketing calls

---

*Last updated: Based on VAPI documentation scraped on January 2025*

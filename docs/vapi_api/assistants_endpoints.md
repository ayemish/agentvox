# VAPI Assistants API Endpoints

**Base URL**: `https://api.vapi.ai`  
**Authentication**: Bearer token required

## Table of Contents
- [List Assistants](#list-assistants)
- [Create Assistant](#create-assistant) 
- [Get Assistant](#get-assistant)
- [Update Assistant](#update-assistant)
- [Delete Assistant](#delete-assistant)

---

## List Assistants

**Endpoint**: `GET /assistant`  
**Source**: https://docs.vapi.ai/api-reference/assistants/list

### Query Parameters
- `limit` (optional): Maximum number of items to return (0-1000, default: 100)
- `createdAtGt/Lt/Ge/Le` (optional): Filter by creation date
- `updatedAtGt/Lt/Ge/Le` (optional): Filter by update date

### Response
Returns an array of assistant objects with the following key properties:
- `id`: Unique identifier for the assistant
- `orgId`: Organization ID
- `name`: Assistant name (≤40 characters, required for transfers)
- `createdAt`/`updatedAt`: ISO 8601 timestamps
- `transcriber`: Transcriber configuration (11 variants)
- `model`: LLM configuration (14 variants)
- `voice`: Voice configuration (17 variants)
- `firstMessage`: Initial message or audio file URL
- `firstMessageMode`: 'assistant-speaks-first' | 'assistant-waits-for-user' | 'assistant-speaks-first-with-model-generated-message'
- `maxDurationSeconds`: Call duration limit (10-43200, default: 600)
- `backgroundSound`: Background audio ('office' for phone, 'off' for web)
- `clientMessages`/`serverMessages`: Message configuration
- `analysisPlan`: Call analysis configuration
- `artifactPlan`: Artifact generation plan
- `startSpeakingPlan`/`stopSpeakingPlan`: Speech timing controls
- `monitorPlan`: Real-time monitoring configuration

---

## Create Assistant

**Endpoint**: `POST /assistant`  
**Source**: https://docs.vapi.ai/api-reference/assistants/create

### Request Body
All fields are optional. Key configuration options:

#### Core Configuration
- `name`: Assistant name (≤40 characters)
- `firstMessage`: Initial message or audio file URL
- `firstMessageMode`: Speech mode configuration
- `transcriber`: Speech-to-text settings
- `model`: LLM configuration and tools
- `voice`: Text-to-speech settings

#### Call Behavior
- `maxDurationSeconds`: Maximum call duration (10-43200 seconds)
- `backgroundSound`: Background audio settings
- `voicemailDetection`: Voicemail handling configuration
- `endCallMessage`: Message when ending calls
- `endCallPhrases`: Phrases that trigger call end

#### Advanced Features
- `analysisPlan`: Call analysis and structured data extraction
- `artifactPlan`: Artifact generation (13 properties)
- `backgroundSpeechDenoisingPlan`: Noise filtering (Krisp/Fourier)
- `startSpeakingPlan`/`stopSpeakingPlan`: Speech timing optimization
- `monitorPlan`: Real-time monitoring and control

#### Integration
- `server`: Webhook configuration with URL precedence
- `clientMessages`/`serverMessages`: Message routing
- `credentials`/`credentialIds`: Dynamic credential management
- `hooks`: Event-based actions

### Response
Returns the created assistant object with all configured properties plus:
- `id`: Generated unique identifier
- `orgId`: Organization association
- `createdAt`/`updatedAt`: Timestamps

---

## Get Assistant

**Endpoint**: `GET /assistant/{id}`  
**Source**: https://docs.vapi.ai/api-reference/assistants/get

### Path Parameters
- `id` (required): Assistant ID

### Response
Returns the complete assistant object with all configuration properties.

---

## Update Assistant

**Endpoint**: `PATCH /assistant/{id}`  
**Source**: https://docs.vapi.ai/api-reference/assistants/update

### Path Parameters
- `id` (required): Assistant ID

### Request Body
Same structure as Create Assistant. Only include fields you want to update.

### Response
Returns the updated assistant object.

---

## Delete Assistant

**Endpoint**: `DELETE /assistant/{id}`  
**Source**: https://docs.vapi.ai/api-reference/assistants/delete

### Path Parameters
- `id` (required): Assistant ID

### Response
Returns the deleted assistant object.

---

## Key Configuration Notes

### First Message Modes
- `assistant-speaks-first`: Assistant speaks immediately
- `assistant-waits-for-user`: Wait for user to speak first  
- `assistant-speaks-first-with-model-generated-message`: AI-generated opening

### Speech Optimization
Configure `startSpeakingPlan` if assistant is:
- Too slow to respond
- Too fast (interrupting users)
- Missing user speech

Configure `stopSpeakingPlan` if assistant:
- Doesn't recognize interruptions
- Gets interrupted by background noise
- Doesn't stop properly when interrupted

### Webhook Integration
Server URL precedence:
1. `assistant.server.url`
2. `phoneNumber.serverUrl` 
3. `org.serverUrl`

### Analysis & Artifacts
- `analysisPlan`: Configure structured data extraction and call summaries
- `artifactPlan`: Generate call recordings, transcripts, and custom artifacts
- Both plans have extensive configuration options for data processing

---

*Last updated: Based on VAPI documentation scraped on January 2025*

# VAPI Webhooks API Endpoints

**Base URL**: `https://api.vapi.ai`  
**Authentication**: Bearer token required

## Table of Contents
- [Server Messages](#server-messages)
- [Client Messages](#client-messages)
- [Message Types](#message-types)
- [Integration Setup](#integration-setup)

---

## Server Messages

**Endpoint**: `POST /webhook/server-message`  
**Source**: https://docs.vapi.ai/api-reference/webhooks/server-message

### Purpose
These are messages sent to your server before, after, and during calls. Configure which messages to receive in `assistant.serverMessages`.

### Server URL Precedence
Messages are sent to servers in this order:
1. `tool.server.url` (for "tool-calls" messages only)
2. `assistant.serverUrl`
3. `phoneNumber.serverUrl`
4. `org.serverUrl`

### Request Body
- `message` (required): Server message object (23 variants)

### Response Expected
Most messages don't expect a response. Only these message types require responses:
- `assistant-request`
- `tool-calls`
- `transfer-destination-request`

#### Response Object
- `messageResponse`: Expected response object (7 variants)

### Server Message Types (23 variants)
1. **conversation-update**: Real-time conversation updates
2. **end-of-call-report**: Call completion summary
3. **function-call**: Function execution requests
4. **hang**: Call disconnection events
5. **speech-update**: Speech recognition updates
6. **status-update**: Call status changes
7. **tool-calls**: Tool execution requests
8. **transfer-destination-request**: Transfer routing requests
9. **handoff-destination-request**: Agent handoff routing
10. **user-interrupted**: User interruption events
11. **assistant-request**: Assistant configuration requests
12. **workflow.node.started**: Workflow progression events
13. **workflow.node.completed**: Workflow completion events
14. **model-output**: LLM response data
15. **transcript**: Real-time transcription
16. And 8 additional specialized message types

---

## Client Messages

**Endpoint**: `POST /webhook/client-message`  
**Source**: https://docs.vapi.ai/api-reference/webhooks/client-message

### Purpose
These are webhook messages sent to client-side SDKs during calls. Configure which messages to receive in `assistant.clientMessages`.

### Request Body
- `message` (required): Client message object (18 variants)

### Response
Messages that can be sent from client-side SDKs to control the call (5 variants).

### Client Message Types (18 variants)
1. **conversation-update**: Real-time conversation data
2. **function-call**: Function execution notifications
3. **hang**: Call disconnection events
4. **model-output**: LLM output streaming
5. **speech-update**: Speech recognition results
6. **status-update**: Call status changes
7. **transfer-update**: Call transfer progress
8. **transcript**: Live transcription data
9. **tool-calls**: Tool execution events
10. **user-interrupted**: User interruption detection
11. **voice-input**: Voice input processing
12. **workflow.node.started**: Workflow step initiation
13. **workflow.node.completed**: Workflow step completion
14. And 5 additional client-specific message types

### Client Control Messages (5 variants)
Messages sent from client SDKs to control calls:
1. **interrupt**: Interrupt current assistant speech
2. **pause**: Pause call processing
3. **resume**: Resume call processing
4. **terminate**: End the call
5. **transfer**: Initiate call transfer

---

## Message Types

### Real-time Updates
- **conversation-update**: Live conversation state
- **transcript**: Real-time speech-to-text
- **speech-update**: Speech recognition events
- **voice-input**: Voice processing status

### Call Management
- **status-update**: Call state changes
- **hang**: Call termination events
- **transfer-update**: Transfer progress
- **end-of-call-report**: Complete call summary

### AI Integration
- **model-output**: LLM responses and reasoning
- **function-call**: Function execution requests
- **tool-calls**: Tool invocation events
- **assistant-request**: Dynamic assistant configuration

### Workflow Control
- **workflow.node.started**: Workflow step initiation
- **workflow.node.completed**: Workflow completion
- **user-interrupted**: Interruption handling

### Specialized Events
- **transfer-destination-request**: Dynamic transfer routing
- **handoff-destination-request**: Agent handoff management

---

## Integration Setup

### Server Configuration
1. **Set up webhook endpoints** that can receive POST requests
2. **Configure server URLs** at appropriate levels:
   - Organization level: `org.serverUrl`
   - Phone number level: `phoneNumber.serverUrl`
   - Assistant level: `assistant.serverUrl`
   - Tool level: `tool.server.url`

3. **Select message types** in assistant configuration:
   ```json
   {
     "serverMessages": [
       "conversation-update",
       "end-of-call-report",
       "function-call",
       "tool-calls"
     ]
   }
   ```

### Client SDK Configuration
1. **Initialize client SDK** with appropriate message handlers
2. **Configure client messages** in assistant:
   ```json
   {
     "clientMessages": [
       "transcript",
       "hang",
       "function-call",
       "status-update"
     ]
   }
   ```

3. **Implement message handlers** for each message type
4. **Set up control message sending** for call management

### Security Considerations
- **Verify webhook signatures** (if provided by VAPI)
- **Use HTTPS** for all webhook endpoints
- **Implement authentication** for webhook endpoints
- **Validate message structure** before processing
- **Handle sensitive data** appropriately in messages

### Error Handling
- **Implement retry logic** for failed webhook deliveries
- **Log webhook errors** for debugging
- **Provide fallback behavior** when webhooks fail
- **Monitor webhook performance** and reliability

### Best Practices
- **Process webhooks quickly** to avoid timeouts
- **Use async processing** for time-consuming operations
- **Implement idempotency** for webhook handlers
- **Monitor webhook volumes** for scaling
- **Test webhook integration** thoroughly before production

---

## Response Requirements

### Tool Calls Response
When receiving `tool-calls` messages, respond with:
```json
{
  "results": [
    {
      "toolCallId": "string",
      "result": "string"
    }
  ]
}
```

### Transfer Destination Response
For `transfer-destination-request`, respond with:
```json
{
  "destination": {
    "type": "number",
    "number": "+1234567890"
  }
}
```

### Assistant Request Response
For `assistant-request`, respond with:
```json
{
  "assistant": {
    // Assistant configuration object
  }
}
```

---

*Last updated: Based on VAPI documentation scraped on January 2025*

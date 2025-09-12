# VAPI Tools API - Additional Endpoints

**Base URL**: `https://api.vapi.ai`  
**Authentication**: Bearer token required

## Table of Contents
- [List Tools](#list-tools)
- [Get Tool](#get-tool)
- [Update Tool](#update-tool)
- [Tool Management](#tool-management)

---

## List Tools

**Endpoint**: `GET /tool`  
**Source**: https://docs.vapi.ai/api-reference/tools/list

### Query Parameters
- `limit` (optional): Maximum number of items to return (0-1000, default: 100)
- `createdAtGt/Lt/Ge/Le` (optional): Filter by creation date
- `updatedAtGt/Lt/Ge/Le` (optional): Filter by update date

### Response
Returns an array of tool objects. Each tool can be one of 21 types:

#### Core Tools
1. **ApiRequestTool** (17 properties) - HTTP API request execution
2. **FunctionTool** (10 properties) - Custom function calls
3. **EndCallTool** (7 properties) - Call termination
4. **TransferCallTool** (8 properties) - Call transfers
5. **HandoffTool** (8 properties) - Agent handoffs

#### Communication Tools
6. **DtmfTool** (7 properties) - DTMF (keypad) input handling
7. **SlackSendMessageTool** (7 properties) - Slack messaging
8. **SmsSendTool** (7 properties) - SMS messaging

#### System Tools
9. **BashTool** (10 properties) - Command execution
10. **ComputerTool** (13 properties) - Computer interaction
11. **TextEditorTool** (10 properties) - Text editing
12. **QueryTool** (8 properties) - Database queries

#### Google Integration
13. **GoogleCalendarCreateEventTool** (7 properties) - Calendar events
14. **GoogleSheetsRowAppendTool** (7 properties) - Spreadsheet updates
15. **GoogleCalendarCheckAvailabilityTool** (7 properties) - Availability checking

#### GoHighLevel Integration
16. **GoHighLevelCalendarAvailabilityTool** (7 properties) - GHL calendar availability
17. **GoHighLevelCalendarEventCreateTool** (7 properties) - GHL event creation
18. **GoHighLevelContactCreateTool** (7 properties) - GHL contact creation
19. **GoHighLevelContactGetTool** (7 properties) - GHL contact retrieval

#### Advanced Tools
20. **McpTool** (9 properties) - Model Context Protocol integration
21. **GhlTool** (8 properties) - GoHighLevel general integration

---

## Get Tool

**Endpoint**: `GET /tool/{id}`  
**Source**: https://docs.vapi.ai/api-reference/tools/get

### Path Parameters
- `id` (required): Tool ID

### Response
Returns the complete tool object. The structure varies by tool type (same 21 variants as List Tools).

#### Common Properties (All Tools)
- `id`: Unique tool identifier
- `orgId`: Organization ID
- `createdAt`/`updatedAt`: ISO 8601 timestamps
- `name`: Tool name/description
- `type`: Tool type identifier

#### Tool-Specific Properties
Each tool type has additional properties based on its functionality and integration requirements.

---

## Update Tool

**Endpoint**: `PATCH /tool/{id}`  
**Source**: https://docs.vapi.ai/api-reference/tools/update

### Path Parameters
- `id` (required): Tool ID

### Request Body
Choose the tool type to update. Only include fields you want to modify:

#### Core Tool Updates
- **apiRequest** (13 properties): Update HTTP API configurations
- **dtmf** (3 properties): Update DTMF handling settings
- **endCall** (3 properties): Update call termination behavior
- **function** (6 properties): Update custom function definitions
- **transferCall** (4 properties): Update transfer configurations
- **handoff** (4 properties): Update agent handoff settings

#### System Tool Updates
- **bash** (6 properties): Update command execution settings
- **computer** (9 properties): Update computer interaction settings
- **textEditor** (6 properties): Update text editing configurations
- **query** (4 properties): Update database query settings

#### Integration Tool Updates
- **google.calendar.event.create** (3 properties): Update Google Calendar integration
- **google.sheets.row.append** (3 properties): Update Google Sheets integration
- **google.calendar.availability.check** (3 properties): Update availability checking
- **slack.message.send** (3 properties): Update Slack messaging
- **sms** (3 properties): Update SMS messaging
- **mcp** (5 properties): Update MCP integration

#### GoHighLevel Tool Updates
- **gohighlevel.calendar.availability.check** (3 properties)
- **gohighlevel.calendar.event.create** (3 properties)
- **gohighlevel.contact.create** (3 properties)
- **gohighlevel.contact.get** (3 properties)

### Response
Returns the updated tool object with the same structure as the Get Tool response.

---

## Tool Management

### Tool Usage in Assistants
Tools are referenced in assistant configurations using their IDs:
```json
{
  "model": {
    "toolIds": [
      "9f4f641c-5a67-454b-a776-1e4802af984b",
      "df23fd86-c6ca-445b-b9df-9d279724be24"
    ]
  }
}
```

### Tool Categories

#### **Core Communication Tools**
- Essential for call management and basic interactions
- Include call control, transfers, and termination
- Form the foundation of voice agent capabilities

#### **Integration Tools**
- Connect voice agents to external services
- Include CRM systems, calendars, messaging platforms
- Enable complex business process automation

#### **System Tools**
- Provide advanced computational capabilities
- Include database access, file operations, command execution
- Enable sophisticated AI agent behaviors

#### **Custom Tools**
- Function tools allow custom business logic
- API request tools enable any HTTP-based integration
- Provide maximum flexibility for specific use cases

### Tool Configuration Best Practices

#### **Security Considerations**
- Configure appropriate timeouts for API requests
- Use credential management for sensitive integrations
- Implement proper error handling and retry logic
- Validate inputs and sanitize outputs

#### **Performance Optimization**
- Set reasonable timeout values (default: 20 seconds)
- Configure backoff plans for retry scenarios
- Use variable extraction plans for data processing
- Implement efficient rejection plans

#### **Error Handling**
- Configure excluded status codes for retries
- Set up appropriate fallback behaviors
- Implement comprehensive logging and monitoring
- Test failure scenarios thoroughly

#### **Integration Setup**
- Store credentials securely using VAPI's credential system
- Configure webhook endpoints for real-time updates
- Set up proper authentication for external services
- Monitor integration health and performance

### Tool Execution Flow
1. **Tool Selection**: Assistant determines which tool to use
2. **Parameter Extraction**: Extract parameters from conversation
3. **Tool Execution**: Execute tool with extracted parameters
4. **Response Processing**: Process tool response and continue conversation
5. **Error Handling**: Handle any execution errors gracefully

### Monitoring and Analytics
- Track tool usage and performance metrics
- Monitor error rates and response times
- Analyze tool effectiveness in conversations
- Optimize tool configurations based on usage patterns

---

*Last updated: Based on VAPI documentation scraped on January 2025*

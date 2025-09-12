# VAPI Tools API - Create Tool Endpoint

**Source**: https://docs.vapi.ai/api-reference/tools/create

## Overview

This endpoint allows you to create various types of tools in VAPI for use in your voice agents.

## Endpoint Details

- **Method**: POST
- **URL**: `https://api.vapi.ai/tool`
- **Authentication**: Bearer token required

## Authentication

```
Authorization: Bearer <your_token>
```

## Supported Tool Types

The API supports creating the following types of tools:

### Core Tools
1. **ApiRequestTool** (13 properties) - For making HTTP API requests
2. **FunctionTool** (6 properties) - For custom function calls
3. **EndCallTool** (3 properties) - For ending voice calls
4. **TransferCallTool** (4 properties) - For transferring calls
5. **HandoffTool** (4 properties) - For agent handoffs

### Communication Tools
6. **DtmfTool** (3 properties) - For DTMF (phone keypad) interactions
7. **SlackSendMessageTool** (3 properties) - For sending Slack messages
8. **SmsSendTool** (3 properties) - For sending SMS messages

### System Tools
9. **BashTool** (6 properties) - For executing bash commands
10. **ComputerTool** (9 properties) - For computer interactions
11. **TextEditorTool** (6 properties) - For text editing operations
12. **QueryTool** (4 properties) - For database queries

### Google Integration Tools
13. **GoogleCalendarCreateEventTool** (3 properties) - For creating Google Calendar events
14. **GoogleSheetsRowAppendTool** (3 properties) - For appending rows to Google Sheets
15. **GoogleCalendarCheckAvailabilityTool** (3 properties) - For checking calendar availability

### GoHighLevel (GHL) Integration Tools
16. **GoHighLevelCalendarAvailabilityTool** (3 properties) - For GHL calendar availability
17. **GoHighLevelCalendarEventCreateTool** (3 properties) - For creating GHL calendar events
18. **GoHighLevelContactCreateTool** (3 properties) - For creating GHL contacts
19. **GoHighLevelContactGetTool** (3 properties) - For retrieving GHL contacts

### Advanced Tools
20. **McpTool** (5 properties) - For Model Context Protocol tools

## Request Format

The endpoint expects an object containing the tool configuration. The exact structure depends on the tool type being created.

## Response Format

Returns the created tool object with additional metadata including:
- `id` - Unique tool identifier
- `orgId` - Organization ID
- `createdAt` - Creation timestamp
- `updatedAt` - Last update timestamp

## Tool Properties by Type

Each tool type has different configuration options:

- **ApiRequestTool**: 17 response properties
- **DtmfTool**: 7 response properties  
- **EndCallTool**: 7 response properties
- **FunctionTool**: 10 response properties
- **TransferCallTool**: 8 response properties
- **HandoffTool**: 8 response properties
- **BashTool**: 10 response properties
- **ComputerTool**: 13 response properties
- **TextEditorTool**: 10 response properties
- **QueryTool**: 8 response properties
- **Google Tools**: 7 response properties each
- **GHL Tools**: 7 response properties each
- **McpTool**: 9 response properties

## Usage Notes

- Tools created through this endpoint can be referenced by their ID in assistant configurations
- Each tool type has specific configuration requirements and capabilities
- Some tools may require additional setup or credentials for external service integrations
- The response includes detailed property information for each tool type

---

*Last updated: Based on VAPI documentation scraped on January 2025*

# LangSmith Integration Setup

This document explains how to set up and use LangSmith for agent tracing and monitoring in the Voice Agent POC project.

## Overview

LangSmith is integrated into the project to provide:
- **Agent tracing**: Monitor agent execution flows and performance
- **LLM call tracking**: Track OpenAI API calls and responses
- **Error monitoring**: Capture and analyze failures
- **Performance metrics**: Monitor processing times and bottlenecks
- **Conversation analytics**: Understand interaction patterns

## Setup Instructions

### 1. Get LangSmith API Key

1. Go to [https://smith.langchain.com/](https://smith.langchain.com/)
2. Sign up or log in to your account
3. Navigate to Settings → API Keys
4. Create a new API key

### 2. Configure Environment Variables

Add the following to your `.env` file:

```bash
# LangSmith Configuration
LANGSMITH_API_KEY=your_api_key_here
LANGSMITH_PROJECT=voice-agent-poc
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_TRACING_ENABLED=true
```

### 3. Install Dependencies

The LangSmith dependency is already included in `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 4. Verify Setup

Run the test script to verify everything works:

```bash
python3 test_langsmith.py
```

You should see:
- ✓ Initialization: PASS
- ✓ Tracer Context Manager: PASS  
- ✓ Manual Logging: PASS
- ✓ Agent Integration: PASS

## Features

### 1. Automatic Agent Tracing

All agent operations are automatically traced:

```python
# BaseAgent automatically traces process() methods
@trace_agent_method("crm_process", ["crm", "integration"])
async def process(self, state):
    # Agent logic here
    pass
```

### 2. LLM Call Monitoring

Every OpenAI API call is traced with:
- Model used
- Input/output token counts
- Processing time
- Temperature settings
- Success/failure status

### 3. Manual Tracing

Use the context manager for custom operations:

```python
from src.core.langsmith_config import LangSmithTracer

with LangSmithTracer(
    operation_name="custom_operation",
    agent_name="my_agent",
    tags=["custom", "analysis"],
    metadata={"version": "1.0"}
) as tracer:
    # Your operation
    tracer.add_metadata("result", "success")
    tracer.add_tag("completed")
```

### 4. Health Monitoring

Check LangSmith status via API:

```bash
curl http://localhost:8000/demo/langsmith-status
```

## Dashboard and Analytics

### LangSmith Dashboard

Once configured, view traces at [https://smith.langchain.com/](https://smith.langchain.com/):

1. **Runs**: See all agent executions
2. **Traces**: Detailed execution flows
3. **Datasets**: Test data and evaluations
4. **Monitoring**: Performance metrics

### Key Metrics Tracked

- **Processing Time**: How long each agent takes
- **Success Rate**: Percentage of successful operations
- **LLM Usage**: Token consumption and costs
- **Error Patterns**: Common failure points
- **Customer Journey**: Complete interaction flows

### Useful Queries

In the LangSmith dashboard, filter by:

- **Tags**: `crm`, `voice`, `emergency`, `appointment`
- **Agent Type**: `crm_integration`, `appointment`, `communication`
- **Industry**: `plumbing`, `real_estate`
- **Status**: `success`, `error`

## Troubleshooting

### Common Issues

1. **API Key Not Working**
   - Verify key is correct in `.env`
   - Check key permissions in LangSmith dashboard
   - Restart the application

2. **No Traces Appearing**
   - Confirm `LANGSMITH_TRACING_ENABLED=true`
   - Check network connectivity
   - Verify project name matches dashboard

3. **Performance Impact**
   - Tracing adds minimal overhead (~5-10ms per operation)
   - Can be disabled in production if needed
   - Use sampling for high-volume scenarios

### Debug Commands

```bash
# Check configuration
python3 -c "from src.core.langsmith_init import get_langsmith_status; print(get_langsmith_status())"

# Test connection
python3 test_langsmith.py

# Check health endpoint
curl http://localhost:8000/health
```

## Production Considerations

### Security
- Store API keys securely (environment variables, secrets manager)
- Use separate projects for dev/staging/production
- Rotate API keys regularly

### Performance
- Consider trace sampling for high-volume production
- Monitor LangSmith API rate limits
- Set appropriate timeouts

### Cost Management
- LangSmith has usage-based pricing
- Monitor trace volume in dashboard
- Use tags to track costs by feature/client

## Integration with Monitoring Stack

LangSmith complements existing monitoring:

- **Prometheus**: System metrics (CPU, memory)
- **Supabase**: Database interactions
- **Application Logs**: Detailed debugging
- **LangSmith**: Agent behavior and AI interactions

This provides comprehensive observability across the entire voice agent platform.

## Example Traces

### Successful CRM Integration
```
CRMIntegrationAgent.process()
├── crm_authentication (50ms)
├── get_or_create_contact (120ms)
├── determine_crm_actions (80ms)
├── execute_crm_actions (200ms)
└── update_state (30ms)
Total: 480ms ✓
```

### Emergency Call Handling
```
EmergencyAgent.process()
├── classify_urgency (40ms)
├── escalate_to_human (100ms) 
├── create_urgent_ticket (150ms)
└── send_notifications (80ms)
Total: 370ms ✓
```

These traces help identify bottlenecks and optimize agent performance.

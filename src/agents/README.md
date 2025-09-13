# 🤖 Optimal 6-Agent System

## Overview
This directory contains the optimal 6-agent architecture that powers our multilingual voice agent platform. Each agent has a single, well-defined responsibility.

## Agent Responsibilities

### 1️⃣ Language Intelligence Agent
**File:** `language_intelligence_agent.py`
**Responsibility:** Detect language, cultural context, and customer intent
- Supports 12+ languages (English, Spanish, Russian, French, German, Italian, Portuguese, Chinese, Japanese, Korean, Arabic, Hindi)
- Detects formality level and communication preferences
- Classifies customer intent (booking, inquiry, emergency, etc.)
- Identifies when human escalation is needed

### 2️⃣ Customer Intelligence Agent  
**File:** `customer_intelligence_agent.py`
**Responsibility:** Load and enrich customer profiles
- Fetches customer from multiple CRM systems
- Loads conversation history across all channels
- Retrieves industry-specific customer data
- Builds unified customer profile

### 3️⃣ Appointment Intelligence Agent
**File:** `appointment_intelligence_agent.py`
**Responsibility:** Handle all scheduling operations
- Check availability across calendar systems
- Book new appointments
- Reschedule existing appointments
- Handle cancellations
- Manage multi-industry appointment types

### 4️⃣ Data Operations Agent
**File:** `data_operations_agent.py`
**Responsibility:** Update customer and system data
- Update contact information (with proper field mapping)
- Save language preferences
- Update customer tags and metadata
- Sync data across multiple CRMs
- Validate data before updates

### 5️⃣ Response Generation Agent
**File:** `response_generation_agent.py`
**Responsibility:** Create culturally-aware responses
- Generate responses in detected language
- Apply cultural communication patterns
- Follow industry-specific guidelines
- Maintain conversation tone and context
- Format responses for each channel

### 6️⃣ Integration Orchestrator Agent
**File:** `integration_orchestrator_agent.py`
**Responsibility:** Execute external operations
- Send messages via appropriate channels (SMS, Email, etc.)
- Execute CRM operations in parallel
- Save conversation state to database
- Create audit trails
- Handle external API failures gracefully

## Flow Diagram

```mermaid
graph TD
    A[Webhook Request] --> B[Language Intelligence]
    B --> C[Customer Intelligence]
    C --> D{Intent Router}
    D -->|Appointment| E[Appointment Intelligence]
    D -->|Data Update| F[Data Operations]
    D -->|General| G[Response Generation]
    E --> G
    F --> G
    G --> H[Integration Orchestrator]
    H --> I[Response Sent]
```

## Usage Example

```python
from src.core.optimal_langraph_flow import get_optimal_langraph_flow
from src.core.multilingual_state import MultilingualSystemState

# Create initial state
state = MultilingualSystemState(
    message_type="incoming_message",
    channel="sms",
    customer_phone="+14155551234",
    message_content="Necesito programar una cita para mañana",
    industry_key="plumbing",
    client_id="tennessee_standard"
)

# Process through all agents
flow = get_optimal_langraph_flow()
result = await flow.ainvoke({"state": state})

# Access results
final_state = result["state"]
print(f"Language: {final_state.detected_language}")
print(f"Response: {final_state.final_response}")
```

## State Management

All agents share a common `MultilingualSystemState` that includes:
- Customer information and history
- Language and cultural context  
- Appointment details
- Data updates to perform
- CRM operations to execute
- Processing logs and errors

## Adding New Languages

To add a new language:
1. Update `SUPPORTED_LANGUAGES` in `language_intelligence_agent.py`
2. Add cultural patterns in `CULTURAL_CONTEXTS`
3. Add language-specific prompts in `response_generation_agent.py`
4. Test with native speakers

## Testing

Each agent can be tested independently:

```bash
# Test individual agent
pytest src/agents/optimal/test_language_intelligence.py -v

# Test full flow
pytest src/agents/optimal/test_optimal_flow.py -v
```

## Performance Optimization

- Agents 1-2 run in parallel (language + customer lookup)
- Agents 3-4 run in parallel when both needed
- Database queries are cached
- External API calls are parallelized in Agent 6

## Error Handling

Each agent implements graceful error handling:
- Validation errors → Clear error messages
- API failures → Retry with exponential backoff
- Missing data → Use sensible defaults
- Complete failure → Human escalation message

## Monitoring

Track agent performance via:
- Processing time per agent
- Success/failure rates
- Language detection accuracy
- Customer satisfaction by language

## Future Enhancements

- [ ] Add more languages (Hindi, Turkish, etc.)
- [ ] Implement voice tone analysis
- [ ] Add sentiment-based routing
- [ ] Create industry-specific sub-agents
- [ ] Add A/B testing for responses
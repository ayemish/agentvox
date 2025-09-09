# 🧪 Test Suite Organization

## Directory Structure

```
tests/
├── README.md                          # This file
├── conftest.py                        # Pytest configuration
├── unit/                              # Unit tests
│   ├── agents/
│   │   └── test_universal_voice_agent.py
│   ├── api/
│   └── core/
│       └── test_industry_config.py
├── integration/                       # Integration tests
│   ├── agents/
│   ├── api/
│   │   └── test_demo_endpoints.py
│   ├── core/
│   ├── scenarios/
│   │   └── test_langsmith_scenarios.py  # LangSmith tracing tests
│   └── vapi/
│       └── test_vapi_integration.py     # VAPI integration tests
├── e2e/                              # End-to-end tests
│   ├── agents/
│   ├── api/
│   ├── core/
│   ├── clients/
│   │   └── test_tennessee_standard.py   # Tennessee Standard specific tests
│   ├── database/
│   │   ├── test_mvp_database.py         # MVP database tests
│   │   └── test_multi_industry_demo.py  # Multi-industry database tests
│   └── test_voice_agent_scenarios.py
└── scripts/
    └── run_all_tests.py               # Test runner script
```

## Test Categories

### 🔬 Unit Tests (`tests/unit/`)
- Individual component testing
- Fast execution
- No external dependencies
- Mock external services

**Run:** `pytest tests/unit/`

### 🔗 Integration Tests (`tests/integration/`)
- Component interaction testing
- External service integration
- API endpoint testing
- VAPI webhook testing

**Run:** `pytest tests/integration/`

### 🎭 End-to-End Tests (`tests/e2e/`)
- Complete workflow testing
- Real database interactions
- Client-specific scenarios
- Multi-industry validation

**Run:** `pytest tests/e2e/`

## Specific Test Files

### 🏢 Client Tests
- **`test_tennessee_standard.py`**: Tennessee Standard Plumbing specific scenarios
  - Emergency plumbing calls
  - Service appointment booking
  - Real customer interactions
  - GHL CRM integration

### 💾 Database Tests
- **`test_mvp_database.py`**: Core MVP database functionality
  - Customer creation
  - Conversation tracking
  - Message storage
  - Basic CRUD operations

- **`test_multi_industry_demo.py`**: Multi-industry database validation
  - Plumbing industry tests
  - Real estate industry tests  
  - HVAC industry tests
  - Cross-industry data isolation

### 🔍 Integration Tests
- **`test_langsmith_scenarios.py`**: LangSmith tracing validation
  - Emergency scenarios
  - Appointment booking
  - Information requests
  - Edge cases
  - Intent accuracy testing

- **`test_vapi_integration.py`**: VAPI webhook integration
  - Function call handling
  - Call start/end processing
  - Real-time CRM operations
  - Multi-channel responses

## Running Tests

### Quick Test Commands
```bash
# Run all tests
python3 -m pytest

# Run specific category
python3 -m pytest tests/unit/
python3 -m pytest tests/integration/
python3 -m pytest tests/e2e/

# Run specific file
python3 -m pytest tests/e2e/clients/test_tennessee_standard.py

# Run with verbose output
python3 -m pytest -v

# Run with coverage
python3 -m pytest --cov=src
```

### Custom Test Runners
```bash
# Tennessee Standard specific tests
python3 tests/e2e/clients/test_tennessee_standard.py

# Multi-industry database demo
python3 tests/e2e/database/test_multi_industry_demo.py

# LangSmith tracing scenarios
python3 tests/integration/scenarios/test_langsmith_scenarios.py

# VAPI integration tests
python3 tests/integration/vapi/test_vapi_integration.py
```

## Test Environment Setup

### Prerequisites
1. **Environment Variables**: `.env` file with all required keys
2. **Database**: Supabase connection configured
3. **CRM**: GHL integration credentials
4. **Services**: LangSmith API key (optional)

### Database Tests
- Require real Supabase connection
- Use test data that can be safely created/deleted
- Include cleanup after test runs

### Integration Tests
- May require external service connections
- Should handle service unavailability gracefully
- Include timeout and retry logic

## Test Data Management

### Safe Test Data
- All test phone numbers use `+1-XXX-555-XXXX` format
- Test emails use `test@example.com` domain
- Test names clearly marked as test data

### Data Cleanup
- Database tests clean up created records
- Test customers are clearly identified
- No persistent test data in production

## Monitoring & Tracing

### LangSmith Integration
- Tests generate traces in LangSmith dashboard
- Use `test_langsmith_scenarios.py` to validate tracing
- Check LangSmith project for test results

### Test Metrics
- Response times
- Success rates
- Intent accuracy
- Error handling

## Adding New Tests

### For New Industries
1. Add industry config to `config/industries/`
2. Create client test in `tests/e2e/clients/`
3. Add multi-industry test scenarios
4. Update database tests

### For New CRMs
1. Add CRM config to `config/crms/`
2. Create CRM integration tests
3. Add multi-CRM test scenarios
4. Update function call tests

### For New Features
1. Add unit tests for core logic
2. Add integration tests for external APIs
3. Add e2e tests for complete workflows
4. Update client-specific tests if needed

---

**💡 Tip**: Run `python3 tests/integration/scenarios/test_langsmith_scenarios.py` to generate comprehensive LangSmith traces for debugging and monitoring.

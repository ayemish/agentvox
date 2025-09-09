# 🏗️ Voice Agent Platform - Project Structure

## 📁 Organized Project Layout

```
voice-agent-poc-ghl/
├── 📋 Configuration
│   ├── config/
│   │   ├── clients/                    # Client-specific configurations
│   │   │   ├── tennessee_standard/
│   │   │   │   ├── client_config.yaml  # Business details, services, hours
│   │   │   │   └── crm_mapping.yaml    # CRM integration settings
│   │   │   ├── demo_plumber/
│   │   │   └── demo_realestate/
│   │   ├── crms/                       # CRM integration configs
│   │   │   ├── ghl.yaml               # GoHighLevel configuration
│   │   │   ├── servicetitan.yaml     # ServiceTitan configuration
│   │   │   └── boulevard.yaml        # Boulevard configuration
│   │   ├── industries/                 # Industry-specific settings
│   │   │   ├── plumbing.yaml
│   │   │   └── real_estate.yaml
│   │   └── vapi/                      # VAPI assistant configurations
│   │       └── tennessee_standard_assistant.json
│   │
├── 🧠 Core Application
│   ├── src/
│   │   ├── agents/                    # AI Agent implementations
│   │   │   ├── base_agent.py         # Base agent class
│   │   │   ├── master_orchestrator.py # Main routing agent
│   │   │   ├── universal_voice_agent.py # Industry-adaptive agent
│   │   │   ├── crm_integration_agent.py # CRM operations
│   │   │   ├── communication_agent.py   # Multi-channel messaging
│   │   │   ├── emergency_agent.py      # Emergency handling
│   │   │   ├── appointment_agent.py    # Booking management
│   │   │   └── industry_handlers/      # Industry-specific logic
│   │   │       ├── plumbing_handlers.py
│   │   │       └── real_estate_handlers.py
│   │   │
│   │   ├── api/                       # API endpoints
│   │   │   └── webhooks/              # Webhook handlers
│   │   │       ├── __init__.py        # Router aggregation
│   │   │       ├── vapi_webhooks.py   # VAPI integration
│   │   │       └── ghl_webhooks.py    # GHL integration
│   │   │
│   │   ├── core/                      # Core configurations
│   │   │   ├── config.py             # Application settings
│   │   │   ├── crm_config.py         # CRM configuration system
│   │   │   ├── industry_config.py     # Industry settings
│   │   │   ├── langsmith_config.py    # LangSmith tracing
│   │   │   └── graph.py              # Agent graph definitions
│   │   │
│   │   ├── database/                  # Database layer
│   │   │   ├── client_mvp.py         # MVP Supabase client
│   │   │   ├── models_mvp.py         # Pydantic models
│   │   │   └── schema_mvp.sql        # Database schema
│   │   │
│   │   ├── integrations/              # External service integrations
│   │   │   └── ghl_integration.py    # GoHighLevel API client
│   │   │
│   │   ├── services/                  # Business logic services
│   │   │   ├── vapi_template_generator.py # VAPI configuration
│   │   │   └── vapi/                  # VAPI-specific services
│   │   │       └── function_handlers.py # VAPI function calls
│   │   │
│   │   └── main.py                   # FastAPI application
│   │
├── 🧪 Testing
│   ├── tests/
│   │   ├── README.md                 # Test organization guide
│   │   ├── unit/                     # Unit tests
│   │   │   ├── agents/
│   │   │   ├── api/
│   │   │   └── core/
│   │   ├── integration/              # Integration tests
│   │   │   ├── agents/
│   │   │   ├── api/
│   │   │   ├── scenarios/
│   │   │   │   └── test_langsmith_scenarios.py # LangSmith tests
│   │   │   └── vapi/
│   │   │       └── test_vapi_integration.py    # VAPI tests
│   │   └── e2e/                      # End-to-end tests
│   │       ├── clients/
│   │       │   └── test_tennessee_standard.py  # Client tests
│   │       ├── database/
│   │       │   ├── test_mvp_database.py        # DB tests
│   │       │   └── test_multi_industry_demo.py # Multi-industry
│   │       └── test_voice_agent_scenarios.py
│   │
├── 🛠️ Scripts & Tools
│   ├── scripts/
│   │   ├── setup_vapi_integration.py # VAPI setup automation
│   │   ├── clean_main_webhooks.py    # Code organization
│   │   └── run_all_tests.py          # Test runner
│   │
├── 📚 Documentation
│   ├── docs/
│   │   ├── setup/
│   │   │   ├── VAPI_SETUP_GUIDE.md   # VAPI integration guide
│   │   │   └── LangSmith_Setup.md    # LangSmith configuration
│   │   └── GHL_API_Endpoints.md      # Complete GHL API docs
│   │
├── 🎨 Templates
│   ├── templates/
│   │   └── vapi/                     # VAPI template files
│   │       ├── default_template.json
│   │       ├── plumbing_template.json
│   │       └── real_estate_template.json
│   │
└── 🐳 Deployment
    ├── docker/
    ├── docker-compose.yml
    ├── Dockerfile
    ├── pyproject.toml
    ├── requirements.txt
    └── requirements-dev.txt
```

## 🎯 Key Architectural Patterns

### 🔄 **Multi-CRM Architecture**
- **`src/core/crm_config.py`**: CRM-agnostic configuration system
- **`src/integrations/`**: CRM-specific implementations
- **`config/crms/`**: CRM configuration files
- **Pattern**: Add new CRM by creating config + integration class

### 🏭 **Multi-Industry Support**
- **`config/industries/`**: Industry-specific settings
- **`src/agents/industry_handlers/`**: Industry-specific logic
- **`config/clients/`**: Client-specific configurations
- **Pattern**: Add new industry by creating config + handler

### 📡 **Webhook Architecture**
- **`src/api/webhooks/`**: Organized webhook endpoints
- **`vapi_webhooks.py`**: VAPI call events and function calls
- **`ghl_webhooks.py`**: Multi-channel message handling
- **Pattern**: Real-time processing with background tasks

### 🧠 **Agent Orchestration**
- **`master_orchestrator.py`**: Routes requests to appropriate agents
- **`universal_voice_agent.py`**: Industry-adaptive voice processing
- **`crm_integration_agent.py`**: CRM operations and sync
- **`communication_agent.py`**: Multi-channel messaging

## 🚀 Key Features

### ✅ **Production-Ready Architecture**
- Modular, organized code structure
- Proper separation of concerns
- Comprehensive test coverage
- Clear documentation

### ✅ **Multi-Tenant Capable**
- Client-specific configurations
- Industry-specific processing
- CRM-agnostic integration
- Scalable webhook handling

### ✅ **Real-Time Integration**
- VAPI function calls during conversations
- GHL multi-channel messaging
- Background task processing
- LangSmith tracing

### ✅ **Comprehensive Testing**
- Unit tests for core logic
- Integration tests for APIs
- End-to-end client scenarios
- Multi-industry validation

## 🛠️ Development Workflow

### **Adding New Client**
1. Create `config/clients/{client_name}/`
2. Add `client_config.yaml` and `crm_mapping.yaml`
3. Create test file in `tests/e2e/clients/`
4. Configure VAPI assistant
5. Test end-to-end workflow

### **Adding New CRM**
1. Create `config/crms/{crm_name}.yaml`
2. Implement `src/integrations/{crm_name}_integration.py`
3. Update `CRMIntegrationFactory`
4. Add integration tests
5. Test with multiple industries

### **Adding New Industry**
1. Create `config/industries/{industry}.yaml`
2. Add handlers in `src/agents/industry_handlers/`
3. Create test scenarios
4. Update multi-industry tests
5. Test with multiple CRMs

## 📊 Testing Strategy

### **Run All Tests**
```bash
python3 scripts/run_all_tests.py
```

### **Run Specific Categories**
```bash
python3 scripts/run_all_tests.py unit        # Unit tests
python3 scripts/run_all_tests.py integration # Integration tests  
python3 scripts/run_all_tests.py e2e         # End-to-end tests
python3 scripts/run_all_tests.py client      # Client-specific tests
python3 scripts/run_all_tests.py database    # Database tests
python3 scripts/run_all_tests.py langsmith   # LangSmith tests
python3 scripts/run_all_tests.py vapi        # VAPI tests
```

### **Manual Testing**
```bash
# Start application
python3 -m src.main

# Test specific scenarios
python3 tests/e2e/clients/test_tennessee_standard.py
python3 tests/integration/scenarios/test_langsmith_scenarios.py
```

---

**🎉 This organized structure supports scalable, multi-tenant, multi-industry voice agent platform with comprehensive CRM integration!**

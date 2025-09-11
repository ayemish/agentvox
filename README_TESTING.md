# 🧪 Home Service AI Agent Testing Guide

Comprehensive testing suite for your multi-industry voice agent platform with LangGraph architecture.

## 📋 Test Categories

### **1. Business Information Scenarios**
- Hours of operation inquiries
- Service area questions
- Available services
- Emergency availability
- Contact information requests

### **2. Appointment Management**
- New appointment bookings
- Appointment status inquiries 
- Rescheduling requests
- Cancellations
- Emergency service requests

### **3. Customer Information Management**
- Address inquiries ("What address do you have on file?")
- Contact information updates
- Phone number changes
- Email updates

### **4. Industry-Specific Service Requests**
- **Plumbing**: Water heater leaks, drain clogs, no hot water
- **HVAC**: AC not working, heater issues, maintenance
- **Roofing**: Leak repairs, storm damage, inspections
- **Legal**: Consultation requests, case status inquiries

### **5. Pricing & Estimates**
- Service rate inquiries
- Quote requests
- Insurance questions
- Payment method questions

## 🚀 Quick Start

### Install Testing Dependencies
```bash
pip install -r requirements-test.txt
```

### Run All Tests (Recommended)
```bash
python run_tests.py --mode all --industry plumbing --verbose
```

## 🔧 Testing Methods

### **Method 1: Manual/Exploratory Testing**
Interactive testing with detailed output and real-world scenarios.

```bash
# Test plumbing company scenarios
python run_tests.py --mode manual --industry plumbing

# Test HVAC company scenarios  
python run_tests.py --mode manual --industry hvac

# Test with specific client
python run_tests.py --mode manual --client-id your_client_id
```

**Best for:**
- ✅ Development and debugging
- ✅ Understanding agent responses
- ✅ Manual verification of specific scenarios
- ✅ Quick feedback during development

### **Method 2: Pytest Automated Testing**
Comprehensive unit and integration tests with coverage reporting.

```bash
# Run all pytest tests
python run_tests.py --mode pytest --verbose

# Run specific test categories
pytest tests/test_agent_scenarios.py::TestContactInformationScenarios -v

# Run with coverage report
pytest --cov=src --cov-report=html tests/

# Run only fast tests (skip slow/load tests)
pytest -m "not slow" tests/
```

**Best for:**
- ✅ CI/CD pipelines
- ✅ Regression testing
- ✅ Code coverage analysis
- ✅ Automated validation

### **Method 3: LangSmith Observability Testing**
Traced testing with full observability into agent decision-making.

```bash
# Run with LangSmith tracing
python run_tests.py --mode langsmith --industry plumbing

# Set LangSmith environment variables
export LANGCHAIN_API_KEY="your_langsmith_api_key"
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_PROJECT="voice_agent_testing"
```

**Best for:**
- ✅ Understanding agent reasoning
- ✅ Debugging complex interactions
- ✅ Performance analysis
- ✅ LLM call optimization

### **Method 4: Load Testing**
Test system performance under concurrent load.

```bash
# Test with 10 concurrent requests
python run_tests.py --mode load --concurrent 10

# Stress test with 50 concurrent requests
python run_tests.py --mode load --concurrent 50 --industry plumbing
```

**Best for:**
- ✅ Performance validation
- ✅ Scalability testing
- ✅ Bottleneck identification
- ✅ Production readiness verification

## 📊 Test Results & Reports

### Generated Files
- `manual_test_results_*.json` - Detailed manual test results
- `agent_test_report_*.json` - LangSmith tracing report
- `load_test_results_*.json` - Performance test results
- `htmlcov/index.html` - Pytest coverage report
- `test_run_*.log` - Detailed execution logs

### Sample Test Output
```
🧪 Running 18 test scenarios for Plumbing company...
==========================================================

[1/18] Testing: Business Info
Message: "What are your hours?"
Channel: sms
✅ SUCCESS
Response: Our hours are Monday-Friday 8AM-6PM, weekends 9AM-5PM...

[2/18] Testing: Contact Updates  
Message: "What address do you have on file for me?"
Channel: sms
✅ SUCCESS
Response: Name: Hanson Vapi; Phone: +12025400350; Email: hacheng1@gmail.com; Address: 9505 locust hill drive, great falls, va 22066

📊 TEST SUMMARY
==========================================================
Total Tests: 18
✅ Successful: 16
❌ Failed: 2  
Success Rate: 88.9%

📂 BY CATEGORY:
  Business Info: 4/4 (100.0%)
  Appointments: 3/4 (75.0%)
  Contact Updates: 3/3 (100.0%)
  Service Issues: 3/3 (100.0%)
  Pricing: 3/4 (75.0%)
```

## 🎯 Industry-Specific Testing

### Test Different Industries
```bash
# Plumbing company
python run_tests.py --mode all --industry plumbing

# HVAC company  
python run_tests.py --mode all --industry hvac

# Roofing company
python run_tests.py --mode all --industry roofing

# Legal services
python run_tests.py --mode all --industry legal
```

### Custom Test Scenarios
Add your own scenarios to `test_scenarios.py`:

```python
custom_scenarios = [
    {
        "category": "Custom Category",
        "message": "Your custom customer message",
        "channel": "sms",  # or "voice"
        "expected_intent": "your_expected_intent"
    }
]
```

## 🔍 Debugging Failed Tests

### Common Issues & Solutions

**1. Contact Data Not Retrieved**
```bash
# Check CRM Integration Agent logs
grep "contact_data" test_run_*.log

# Verify PIT token is set
echo $GHL_PIT_TOKEN
```

**2. Address Formatting Issues**
```bash
# Test address formatting specifically  
pytest tests/test_agent_scenarios.py::TestContactInformationScenarios::test_address_inquiry_with_contact_data -v
```

**3. Agent Orchestration Problems**
```bash
# Run with debug logging
python run_tests.py --mode langsmith --log-level DEBUG
```

**4. LangSmith Tracing Not Working**
```bash
# Check environment variables
env | grep LANGCHAIN

# Test LangSmith connection
python -c "from langsmith import Client; print('✅ LangSmith connected')"
```

## 📈 Performance Benchmarks

### Target Performance Metrics
- **Response Time**: < 2000ms per request
- **Success Rate**: > 95% for standard scenarios
- **Concurrent Requests**: Handle 20+ simultaneous requests
- **Memory Usage**: < 512MB per agent instance

### Monitor Performance
```bash
# Run performance tests
python run_tests.py --mode load --concurrent 20

# Check memory usage
python -m memory_profiler test_scenarios.py

# Profile with LangSmith
python run_tests.py --mode langsmith --industry plumbing
```

## 🔄 Continuous Integration

### GitHub Actions Example
```yaml
name: Agent Testing
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - run: pip install -r requirements-test.txt
      - run: python run_tests.py --mode pytest
      - run: python run_tests.py --mode load --concurrent 5
```

## 🎯 Testing Best Practices

### 1. **Test Early, Test Often**
- Run manual tests during development
- Use pytest for regression testing
- Monitor with LangSmith in production

### 2. **Test All Industries**
- Verify scenarios work across different industries
- Test industry-specific terminology and workflows
- Validate emergency vs. routine request handling

### 3. **Test All Channels**
- SMS vs. voice response differences
- Multi-channel message delivery
- Channel-specific formatting

### 4. **Monitor Performance**
- Baseline performance metrics
- Track response times over time
- Load test before major deployments

## 🆘 Troubleshooting

### Environment Setup Issues
```bash
# Check Python version (requires 3.8+)
python --version

# Verify dependencies
pip list | grep -E "(pytest|langsmith|aiohttp)"

# Test basic imports
python -c "from src.agents.master_orchestrator import MasterOrchestrator; print('✅ Imports working')"
```

### Common Test Failures
1. **CRM Authentication**: Verify GHL PIT token is set correctly
2. **Contact Data Missing**: Check CRM Integration Agent implementation  
3. **Timeout Issues**: Increase timeout in agent configurations
4. **Import Errors**: Check PYTHONPATH and module structure

### Getting Help
- Check logs in `test_run_*.log` files
- Review generated test reports (JSON files)
- Use LangSmith traces for detailed debugging
- Enable debug logging: `--log-level DEBUG`

---

🏠 **Ready to test your home service AI agents\!** Start with manual testing, then move to automated pytest and LangSmith observability for comprehensive coverage.
EOF < /dev/null
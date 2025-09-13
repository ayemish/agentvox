# 🧪 Testing Strategy - Optimal System

## Testing Levels (Recommended Order)

### 1. 🔧 Unit Tests (Safe - No External Dependencies)
Test individual components in isolation:

```bash
# Test individual agents with mocked dependencies
pytest src/agents/optimal/tests/ -v

# Test core components
pytest src/core/tests/ -v

# Test database models
pytest src/database/tests/ -v
```

### 2. 🏃 Local Integration Tests (Your Environment)
Test with real services but controlled data:

```bash
# Set environment variables
export OPENAI_API_KEY="your_test_key"
export DATABASE_URL="your_test_database"

# Run integration tests
python test_optimal_system.py
```

### 3. 🌐 Staging Deployment Test
Deploy to staging environment and test with webhooks.

### 4. 📞 Live Webhook Tests
Test with actual VAPI/GHL webhook calls.

## Detailed Testing Steps

### Step 1: Create Unit Tests

Let me create unit tests that don't require external services:
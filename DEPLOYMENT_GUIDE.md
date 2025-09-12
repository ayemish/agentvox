# 🚀 Deployment Guide - Optimal 6-Agent System

## Overview
This guide covers deploying the new optimal 6-agent multilingual system that replaces the previous Master Orchestrator architecture.

## Pre-Deployment Checklist

### 1. Environment Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Run database migrations
psql $DATABASE_URL < migrations/add_multilingual_support.sql
```

### 2. Environment Variables
Ensure these are set in your deployment environment:
```env
# Required
OPENAI_API_KEY=your_api_key
DATABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
GHL_API_KEY=your_ghl_key
GHL_LOCATION_ID=your_location_id

# Optional - Feature Flags
FEATURE_FLAGS_CONFIG='{"optimal_full_system":{"enabled":true,"rollout_percentage":100}}'

# Optional - Monitoring
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_TRACING_ENABLED=true
```

## Deployment Steps

### 1. Test Locally
```bash
# Run the test script
python test_optimal_system.py

# Start the server
uvicorn src.main:app --reload
```

### 2. Deploy to Railway/Heroku
```bash
# Railway
railway up

# Heroku
git push heroku main
```

### 3. Verify Webhooks
Test each webhook endpoint:

**VAPI Webhook Test:**
```bash
curl -X POST https://your-app.com/webhooks/vapi/function-call \
  -H "Content-Type: application/json" \
  -d '{
    "message": {"toolCalls": [{"function": {"name": "test"}}]},
    "call": {"id": "test_123"}
  }'
```

**GHL Webhook Test:**
```bash
curl -X POST https://your-app.com/webhooks/ghl \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "test_123",
    "message": {"body": "Test message"},
    "phone": "+14155551234"
  }'
```

## System Architecture

### 6 Specialized Agents:
1. **Language Intelligence Agent** - Detects language, cultural context, intent
2. **Customer Intelligence Agent** - Loads customer profile, conversation history
3. **Appointment Intelligence Agent** - Handles all scheduling operations
4. **Data Operations Agent** - Updates contact info, preferences
5. **Response Generation Agent** - Creates culturally-aware responses
6. **Integration Orchestrator Agent** - Executes CRM operations, sends messages

### Key Improvements:
- ✅ No JSON parsing - Pydantic structured outputs
- ✅ Multilingual support (12+ languages)
- ✅ Persistent conversation context
- ✅ Cultural awareness
- ✅ Single responsibility per agent
- ✅ Complete audit trail

## Monitoring

### 1. Check Agent Performance
```sql
-- Agent processing times
SELECT 
  agent_type,
  AVG(processing_time_ms) as avg_time,
  COUNT(*) as total_calls
FROM agent_interactions
WHERE created_at > NOW() - INTERVAL '1 day'
GROUP BY agent_type;
```

### 2. Language Distribution
```sql
-- Customer language preferences
SELECT 
  preferred_language,
  COUNT(*) as customer_count
FROM customers
GROUP BY preferred_language;
```

### 3. Conversation Flow
```sql
-- Agent flow paths
SELECT 
  agent_flow_path,
  COUNT(*) as usage_count
FROM conversations
WHERE created_at > NOW() - INTERVAL '1 day'
GROUP BY agent_flow_path;
```

## Rollback Plan

If issues arise, you can instantly rollback:

### Option 1: Feature Flag Rollback
```python
# In your environment or via API
FEATURE_FLAGS_CONFIG='{"optimal_full_system":{"enabled":false}}'
```

### Option 2: Code Rollback
```bash
# Revert to previous commit
git revert HEAD
git push origin main
```

## Common Issues & Solutions

### Issue: Language detection failing
**Solution:** Check OpenAI API key and model access

### Issue: CRM operations not executing
**Solution:** Verify GHL credentials and webhook configuration

### Issue: Slow response times
**Solution:** Enable agent parallelization in optimal_langraph_flow.py

### Issue: Database connection errors
**Solution:** Check Supabase connection string and network access

## Performance Optimization

1. **Enable Redis Caching:**
```python
REDIS_URL=redis://your-redis-instance
CACHE_ENABLED=true
```

2. **Parallel Agent Execution:**
Already enabled for independent agents (1-2, 3-4 can run in parallel)

3. **Database Indexing:**
Migration already creates indexes on language fields

## Support

- Check logs: `railway logs` or `heroku logs --tail`
- Monitor with LangSmith: https://smith.langchain.com
- Database queries: Use Supabase dashboard

## Next Steps

1. Monitor system performance for 24-48 hours
2. Gradually increase traffic if using feature flags
3. Collect customer feedback on multilingual responses
4. Plan additional language support beyond initial 12
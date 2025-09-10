# 🎙️ Voice Agent Platform

> **Multi-Industry Voice AI Platform** - Plumbing, HVAC, Real Estate, Legal, Dental, MedSpas & More

## 🚀 **What This Does**

Transform any home service business with AI voice agents that:
- **Book appointments** automatically via voice calls
- **Detect emergencies** and route appropriately 
- **Integrate with CRMs** (GoHighLevel, ServiceTitan, Boulevard)
- **Handle multi-channel** communication (SMS, Email, Chat, Social)
- **Track conversations** with full transcripts and smart summaries

## 🎯 **Live Demo**

**Tennessee Standard Plumbing** - Active voice agent handling real calls:
- Emergency leak detection
- Appointment scheduling 
- After-hours routing
- GHL integration for lead management

**✅ Production Status**: All VAPI-GHL integrations fully tested and working! See [complete documentation](docs/VAPI_GHL_INTEGRATION_COMPLETE.md).

## 🏗️ **Architecture**

```
Voice Calls (VAPI) → AI Agents → CRM Integration → Customer Communication
                        ↓
                  Database Storage & Analytics
```

**Key Components:**
- **VAPI**: Voice interface and call handling
- **FastAPI**: RESTful API and webhook processing
- **LangSmith**: AI agent tracing and optimization
- **Supabase**: Multi-tenant database with conversation history
- **Multi-CRM**: GoHighLevel, ServiceTitan, Boulevard support

## 🔧 **Quick Start**

### **1. Environment Setup**
```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/voice-agent-platform.git
cd voice-agent-platform

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys
```

### **2. Required API Keys**
```bash
# Supabase (Database)
SUPABASE_URL=your_supabase_url
SUPABASE_SERVICE_ROLE_KEY=your_service_key

# VAPI (Voice Interface)
VAPI_API_KEY=your_vapi_key

# GoHighLevel (CRM)
GHL_API_KEY=your_ghl_key
GHL_LOCATION_ID=your_location_id

# LangSmith (Optional - AI Tracing)
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=your_project_name
```

### **3. Run Locally**
```bash
# Start the server
python3 -m src.main

# Test health endpoint
curl http://localhost:8000/health

# Test voice agent
curl -X POST http://localhost:8000/demo/test-agent \
  -H "Content-Type: application/json" \
  -d '{"message": "I have a water leak emergency!", "industry": "plumbing"}'
```

## 🌐 **Deployment**

### **Railway (Recommended)**
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway init
railway up
```

### **Environment Variables in Production**
Set these in your Railway dashboard:
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` 
- `VAPI_API_KEY`
- `GHL_API_KEY`
- `GHL_LOCATION_ID`
- `LANGSMITH_API_KEY`
- `LANGSMITH_PROJECT`

## 📊 **Supported Industries**

- **🔧 Plumbing** - Emergency leaks, maintenance, installations
- **🏠 Real Estate** - Property inquiries, showings, market info
- **❄️ HVAC** - Heating/cooling issues, maintenance
- **⚖️ Legal** - Consultations, case inquiries
- **🦷 Dental** - Appointments, emergency care
- **💄 MedSpas** - Beauty treatments, consultations

## 🔗 **API Endpoints**

### **Health & Status**
- `GET /health` - System health check
- `GET /demo/langsmith-status` - AI tracing status
- `GET /demo/ghl-status` - CRM connection status

### **Testing**
- `POST /demo/test-agent` - Test voice agent responses
- `POST /demo/test-ghl-contact` - Test CRM contact creation
- `POST /demo/test-ghl-calendar` - Test appointment booking

### **Webhooks** 
- `POST /webhooks/vapi/call-started` - VAPI call initiation
- `POST /webhooks/vapi/call-ended` - VAPI call completion  
- `POST /webhooks/vapi/function-call` - VAPI function execution
- `POST /webhooks/ghl` - GoHighLevel events

## 🧪 **Testing**

```bash
# Run all tests
python3 scripts/run_all_tests.py

# Test specific components
python3 -m pytest tests/integration/
python3 -m pytest tests/e2e/
```

## 📁 **Project Structure**

```
src/
├── agents/           # AI agent logic
├── api/             # REST API endpoints  
├── core/            # Configuration & utilities
├── database/        # Database models & client
├── integrations/    # External API integrations
└── services/        # Business logic services

config/
├── clients/         # Client-specific configurations
├── crms/           # CRM integration configs  
└── industries/     # Industry-specific settings

docs/               # Documentation
tests/              # Test suites
templates/          # VAPI templates
```

## 🤝 **Contributing**

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📝 **License**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 **Support**

- 📧 Email: support@voiceagentplatform.com
- 💬 Discord: [Join our community](https://discord.gg/voiceagents)
- 📖 Documentation: [Full docs](https://docs.voiceagentplatform.com)

---

**Built with ❤️ for the future of voice-first business automation**

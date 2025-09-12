# 📚 Voice Agent Platform Documentation

Welcome to the comprehensive documentation for the Voice Agent Platform. This documentation is organized by category to help you quickly find what you need.

## 🏗️ **Architecture & Design**

### Core Architecture
- [`ARCHITECTURE_FLOW.md`](ARCHITECTURE_FLOW.md) - System architecture and data flow diagrams
- [`MESSAGING_FLOW.md`](MESSAGING_FLOW.md) - Message processing and routing flow
- [`UPDATED_SYSTEM_PROMPT.md`](UPDATED_SYSTEM_PROMPT.md) - AI agent system prompts and behavior

### Project Structure
- [`../PROJECT_STRUCTURE.md`](../PROJECT_STRUCTURE.md) - Complete project organization guide
- [`analysis/PROJECT_CLEANUP_SUMMARY.md`](analysis/PROJECT_CLEANUP_SUMMARY.md) - Recent cleanup and organization changes

## 🔧 **Setup & Installation**

### Getting Started
- [`../README.md`](../README.md) - Main project overview and quick start
- [`setup/README_TESTING.md`](setup/README_TESTING.md) - Testing framework and procedures
- [`setup/VAPI_SETUP_GUIDE.md`](setup/VAPI_SETUP_GUIDE.md) - VAPI integration setup
- [`setup/LangSmith_Setup.md`](setup/LangSmith_Setup.md) - LangSmith tracing setup
- [`setup/GHL_WEBHOOK_SETUP_GUIDE.md`](setup/GHL_WEBHOOK_SETUP_GUIDE.md) - GoHighLevel webhook configuration

## 📡 **API Documentation**

### VAPI Integration
- [`api/README.md`](api/README.md) - VAPI API overview
- [`api/assistants_endpoints.md`](api/assistants_endpoints.md) - Assistant management endpoints
- [`api/calls_endpoints.md`](api/calls_endpoints.md) - Call management endpoints
- [`api/phone_numbers_endpoints.md`](api/phone_numbers_endpoints.md) - Phone number management
- [`api/tools_create_endpoint.md`](api/tools_create_endpoint.md) - Creating VAPI tools
- [`api/tools_additional_endpoints.md`](api/tools_additional_endpoints.md) - Additional tool endpoints
- [`api/webhooks_endpoints.md`](api/webhooks_endpoints.md) - Webhook configuration

### CRM Integration
- [`api/GHL_API_Endpoints.md`](api/GHL_API_Endpoints.md) - GoHighLevel API reference
- [`api/VAPI_TOOLS_COMPREHENSIVE_GUIDE.md`](api/VAPI_TOOLS_COMPREHENSIVE_GUIDE.md) - Complete VAPI tools guide

## 🛠️ **Solutions & Features**

### Major Features
- [`solutions/CRM_TAGGING_SOLUTION.md`](solutions/CRM_TAGGING_SOLUTION.md) - **NEW:** Configurable CRM tagging system
- [`solutions/VAPI_GHL_INTEGRATION_COMPLETE.md`](solutions/VAPI_GHL_INTEGRATION_COMPLETE.md) - Complete VAPI-GHL integration guide

### Analysis Reports
- [`analysis/agent_tools_analysis_report.md`](analysis/agent_tools_analysis_report.md) - AI agent tools analysis
- [`analysis/PROJECT_CLEANUP_SUMMARY.md`](analysis/PROJECT_CLEANUP_SUMMARY.md) - Project organization improvements

## 🚨 **Troubleshooting**

### Debug Guides
- [`troubleshooting/VAPI_TROUBLESHOOTING.md`](troubleshooting/VAPI_TROUBLESHOOTING.md) - VAPI integration issues
- [`troubleshooting/VAPI_TOOL_CALLING_DEBUG.md`](troubleshooting/VAPI_TOOL_CALLING_DEBUG.md) - Tool calling debugging

### Common Issues
- **CRM Contact Tagging Issues** → See [`solutions/CRM_TAGGING_SOLUTION.md`](solutions/CRM_TAGGING_SOLUTION.md)
- **VAPI Integration Problems** → See [`troubleshooting/VAPI_TROUBLESHOOTING.md`](troubleshooting/VAPI_TROUBLESHOOTING.md)
- **Webhook Setup** → See [`setup/GHL_WEBHOOK_SETUP_GUIDE.md`](setup/GHL_WEBHOOK_SETUP_GUIDE.md)

## 🎯 **Quick Navigation**

### For Developers
1. **Getting Started** → [`../README.md`](../README.md)
2. **Architecture Overview** → [`ARCHITECTURE_FLOW.md`](ARCHITECTURE_FLOW.md)
3. **Testing Setup** → [`setup/README_TESTING.md`](setup/README_TESTING.md)
4. **API Reference** → [`api/`](api/) directory

### For Integrators  
1. **VAPI Setup** → [`setup/VAPI_SETUP_GUIDE.md`](setup/VAPI_SETUP_GUIDE.md)
2. **GHL Webhooks** → [`setup/GHL_WEBHOOK_SETUP_GUIDE.md`](setup/GHL_WEBHOOK_SETUP_GUIDE.md)
3. **CRM Configuration** → [`solutions/CRM_TAGGING_SOLUTION.md`](solutions/CRM_TAGGING_SOLUTION.md)

### For Troubleshooting
1. **VAPI Issues** → [`troubleshooting/VAPI_TROUBLESHOOTING.md`](troubleshooting/VAPI_TROUBLESHOOTING.md)
2. **Tool Calling** → [`troubleshooting/VAPI_TOOL_CALLING_DEBUG.md`](troubleshooting/VAPI_TOOL_CALLING_DEBUG.md)
3. **System Logs** → Check Railway deployment logs

## 🔄 **Recent Updates**

### Latest Changes
- ✅ **CRM Tagging System** - Added configurable tagging system (see [`solutions/CRM_TAGGING_SOLUTION.md`](solutions/CRM_TAGGING_SOLUTION.md))
- ✅ **Project Cleanup** - Organized project structure and documentation
- ✅ **AsyncIO Fixes** - Improved resource management and connection handling
- ✅ **Database Sync** - Enhanced GHL contact ID linking and appointment sync

### Documentation Updates
- 📚 **Organized docs directory** - Categorized by type (api, setup, solutions, troubleshooting)
- 📝 **Added comprehensive guides** - Detailed setup and troubleshooting documentation
- 🔗 **Cross-references** - Linked related documentation for easier navigation

## 📞 **Support**

### Getting Help
1. **Check troubleshooting guides** in [`troubleshooting/`](troubleshooting/) directory
2. **Review setup documentation** in [`setup/`](setup/) directory  
3. **Check system logs** in Railway deployment
4. **Review configuration files** in [`../config/`](../config/) directory

### Contributing
- Follow the architecture patterns described in [`ARCHITECTURE_FLOW.md`](ARCHITECTURE_FLOW.md)
- Run tests using procedures in [`setup/README_TESTING.md`](setup/README_TESTING.md)
- Update documentation when adding features

---

📍 **Quick Links**: [Main README](../README.md) | [Setup Guide](setup/) | [API Docs](api/) | [Troubleshooting](troubleshooting/) | [Architecture](ARCHITECTURE_FLOW.md)
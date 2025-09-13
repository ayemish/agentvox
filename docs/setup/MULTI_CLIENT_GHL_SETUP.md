# Multi-Client GoHighLevel Token Setup Guide

## 🔐 **GHL Token Management Best Practices**

Each GoHighLevel sub-account (location) has its own PIT (Personal Integration Token). Here's how to properly configure multiple clients:

## 📋 **Setup Process**

### **Step 1: Get PIT Tokens from GHL**

For each client's GHL sub-account:
1. Log into the client's GHL account
2. Go to **Settings > Integrations**  
3. Create a new **Personal Integration Token (PIT)**
4. Copy the token (format: `sk_live_...` or similar)

### **Step 2: Environment Variable Setup**

Add client-specific environment variables to your deployment:

```bash
# Railway/Production Environment Variables
GHL_PIT_TOKEN_TENNESSEE_STANDARD=sk_live_abc123...
GHL_PIT_TOKEN_HANSONS_HVAC=sk_live_def456...
GHL_PIT_TOKEN_ACME_PLUMBING=sk_live_ghi789...

# Fallback (optional)
GHL_PIT_TOKEN=sk_live_default...
```

### **Step 3: Client Configuration**

In each client's config file (`config/clients/{client_id}/client_config.yaml`):

```yaml
api_credentials:
  ghl:
    location_id: your_ghl_location_id
    calendar_id: your_ghl_calendar_id
    # Reference to client-specific environment variable
    pit_token_env_var: GHL_PIT_TOKEN_TENNESSEE_STANDARD
```

## 🏗️ **System Architecture**

```
Request → Client Resolution → Client Config → GHL Token → API Call
```

1. **Webhook/Call comes in** → System identifies client from VAPI assistant ID
2. **Client Config Loaded** → Gets client-specific GHL credentials  
3. **Token Retrieved** → Looks up `GHL_PIT_TOKEN_{CLIENT_ID}` environment variable
4. **API Call Made** → Uses correct token for that client's GHL sub-account

## 🔧 **Adding a New Client**

### **1. Create Client Directory**
```bash
mkdir -p config/clients/new_client_name
```

### **2. Copy Config Template**
```bash
cp config/clients/tennessee_standard/client_config.yaml config/clients/new_client_name/
```

### **3. Update Client Config**
```yaml
client_info:
  client_id: new_client_name
  name: "New Client Business Name"
  phone: "(555) 123-4567"
  industry: plumbing  # or hvac, medical_spa, etc.

api_credentials:
  ghl:
    location_id: NEW_CLIENT_GHL_LOCATION_ID
    calendar_id: NEW_CLIENT_GHL_CALENDAR_ID  
    pit_token_env_var: GHL_PIT_TOKEN_NEW_CLIENT_NAME

vapi_integration:
  assistant_id: NEW_CLIENT_VAPI_ASSISTANT_ID
```

### **4. Add Environment Variable**
```bash
# In Railway/Production
GHL_PIT_TOKEN_NEW_CLIENT_NAME=sk_live_new_client_token...
```

### **5. Map VAPI Assistant** 
Update `src/core/client_config.py`:
```python
assistant_client_map = {
    "2e284d87-0f96-48a2-ba5e-c09a13ab9354": "tennessee_standard",
    "new-vapi-assistant-id-here": "new_client_name"
}
```

## 🔒 **Security Best Practices**

### ✅ **DO:**
- Store tokens in environment variables only
- Use client-specific environment variable names  
- Reference tokens in config files (don't store directly)
- Rotate tokens periodically
- Use different tokens for different environments (dev/prod)

### ❌ **DON'T:**
- Store tokens directly in config files
- Commit tokens to version control
- Use the same token for multiple clients
- Share tokens between environments

## 🧪 **Testing Multi-Client Setup**

### **Test Environment Variables**
```bash
# Check if client tokens are loaded
echo $GHL_PIT_TOKEN_TENNESSEE_STANDARD
echo $GHL_PIT_TOKEN_HANSONS_HVAC
```

### **Test Client Config Loading**
```python
from src.core.client_config import get_client_config

# Test each client
config = get_client_config("tennessee_standard")
token = config.get_ghl_pit_token()
print(f"Tennessee Standard Token: {token[:20]}...")

config = get_client_config("hansons_hvac") 
token = config.get_ghl_pit_token()
print(f"Hanson's HVAC Token: {token[:20]}...")
```

### **Test GHL Integration**
```python
from src.integrations.ghl_integration import GHLIntegration
from src.core.crm_config import get_crm_config

# Test client-specific authentication
ghl_config = get_crm_config("ghl", "tennessee_standard")
async with GHLIntegration(ghl_config, "tennessee_standard") as ghl:
    auth_success = await ghl.authenticate()
    print(f"Tennessee Standard Auth: {auth_success}")
```

## 🚀 **Scaling Considerations**

### **For 5+ Clients:**
- Consider using a secrets manager (AWS Secrets Manager, Azure Key Vault)
- Implement token rotation automation
- Add monitoring for token expiration

### **For Enterprise:**
- Database-stored encrypted credentials
- Role-based access control
- Audit logging for token usage
- Centralized token management UI

## 📊 **Current System Status**

✅ **Ready:** Multi-client token support implemented
✅ **Works:** Environment variable fallback system
✅ **Secure:** No tokens in config files
✅ **Scalable:** Easy to add new clients

**Your system now supports unlimited GHL sub-accounts with proper token isolation!** 🎯
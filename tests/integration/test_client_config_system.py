#!/usr/bin/env python3
"""
Test script to verify client configuration system is working correctly
"""

import asyncio
import sys
from pathlib import Path

# Add the project root directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

async def test_client_config_system():
    """Test the complete client configuration system"""
    print("🧪 Testing Client Configuration System\n")
    
    # Test 1: Load client configuration
    print("1️⃣ Testing Client Config Loader...")
    try:
        from src.core.client_config import get_client_config, resolve_client_from_assistant_id
        
        # Load Tennessee Standard config
        config = get_client_config("tennessee_standard")
        
        print("✅ Client config loaded successfully!")
        print(f"   Business Name: {config.business_name}")
        print(f"   Phone: {config.phone}")
        print(f"   Industry: {config.industry}")
        print(f"   GHL Location ID: {config.ghl_location_id}")
        print(f"   GHL Calendar ID: {config.ghl_calendar_id}")
        print(f"   VAPI Assistant ID: {config.vapi_assistant_id}")
        
    except Exception as e:
        print(f"❌ Failed to load client config: {e}")
        return
    
    # Test 2: Test Assistant ID resolution
    print("\n2️⃣ Testing Assistant ID Resolution...")
    try:
        assistant_id = "2e284d87-0f96-48a2-ba5e-c09a13ab9354"
        client_id = resolve_client_from_assistant_id(assistant_id)
        print(f"✅ Assistant {assistant_id[:8]}... resolved to client: {client_id}")
    except Exception as e:
        print(f"❌ Failed to resolve assistant ID: {e}")
    
    # Test 3: Test Knowledge Base Access
    print("\n3️⃣ Testing Knowledge Base Access...")
    try:
        # Test FAQ response
        pricing_response = config.get_faq_response("pricing")
        if pricing_response:
            print(f"✅ FAQ Response found: {pricing_response[:50]}...")
        else:
            print("⚠️  No pricing FAQ response found")
        
        # Test service info
        service_info = config.get_service_info("drain_cleaning")
        if service_info:
            print(f"✅ Service info found: {service_info.get('description', 'No description')[:50]}...")
        else:
            print("⚠️  No drain cleaning service info found")
            
    except Exception as e:
        print(f"❌ Failed to access knowledge base: {e}")
    
    # Test 4: Test SMS Templates
    print("\n4️⃣ Testing SMS Templates...")
    try:
        sms_template = config.get_sms_template("appointment_confirmation")
        if sms_template:
            print(f"✅ SMS Template found: {sms_template[:50]}...")
        else:
            print("⚠️  No appointment confirmation SMS template found")
    except Exception as e:
        print(f"❌ Failed to access SMS templates: {e}")
    
    # Test 5: Test VAPI Webhook Processing (simulated)
    print("\n5️⃣ Testing VAPI Webhook Processing...")
    try:
        # Simulate webhook data
        webhook_data = {
            "assistant": {
                "id": "2e284d87-0f96-48a2-ba5e-c09a13ab9354",
                "name": "Tennessee Standard Assistant"
            },
            "call": {
                "id": "test-call-123"
            },
            "message": {
                "type": "tool-calls",
                "toolCalls": [{
                    "id": "test-tool-call",
                    "function": {
                        "name": "get_free_slots",
                        "arguments": {"date": "2025-01-20"}
                    }
                }]
            }
        }
        
        # Extract assistant ID and resolve client
        assistant_id = webhook_data.get("assistant", {}).get("id")
        client_id = resolve_client_from_assistant_id(assistant_id)
        
        if client_id:
            print(f"✅ Webhook would be processed for client: {client_id}")
        else:
            print("⚠️  Would use default client (tennessee_standard)")
            
    except Exception as e:
        print(f"❌ Failed to simulate webhook processing: {e}")
    
    # Test 6: Test Fast Function Handler with Client ID
    print("\n6️⃣ Testing Fast Function Handler...")
    try:
        from src.services.vapi.fast_function_handlers import FastVAPIFunctionHandler
        
        # Create handler with client_id
        async with FastVAPIFunctionHandler(client_id="tennessee_standard") as handler:
            print(f"✅ Fast function handler initialized with client_id")
            print(f"   Client ID: {handler.client_id}")
            print(f"   Calendar ID: {handler.client_config.ghl_calendar_id}")
            
    except Exception as e:
        print(f"❌ Failed to test fast function handler: {e}")
    
    # Test 7: Check if config file exists
    print("\n7️⃣ Checking Config File Existence...")
    config_path = Path("config/clients/tennessee_standard/client_config.yaml")
    if config_path.exists():
        print(f"✅ Config file exists at: {config_path}")
        # Show first few lines
        with open(config_path, 'r') as f:
            lines = f.readlines()[:5]
            print("   First few lines:")
            for line in lines:
                print(f"   {line.rstrip()}")
    else:
        print(f"❌ Config file NOT found at: {config_path}")
    
    print("\n✨ Client Configuration System Test Complete!")


if __name__ == "__main__":
    asyncio.run(test_client_config_system())
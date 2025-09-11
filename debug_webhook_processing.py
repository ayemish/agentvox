#!/usr/bin/env python3
"""
Debug webhook processing to see what's happening with SMS and GHL notes
"""

import json
import requests
import asyncio
from datetime import datetime

# Simplified payload to debug the processing
DEBUG_WEBHOOK_DATA = {
    "message": {
        "timestamp": 1757533770877,
        "type": "end-of-call-report",
        "analysis": {
            "summary": "Customer Hanson called about a loose faucet. Appointment scheduled for Friday, September 12th at 8:00 AM at 9505 Locust Hill Drive, Great Falls, Virginia 22066.",
            "structuredData": {
                "customer": {
                    "name": "Hanson",
                    "phone": "2025400350"
                },
                "call_outcome": "scheduled"
            }
        },
        "artifact": {
            "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hi. I'd like to schedule someone to come out to my house. My faucet is loose, so I need someone to tighten it.\nAI: I'd be happy to help you get that taken care of. Can I start by getting your phone number to look up your information?\nUser: 2 0 2 5 4 0 0 3 5 0.\nAI: You're all set. I've scheduled your appointment for Friday, September twelfth at 8 AM.",
            "recordingUrl": "https://storage.vapi.ai/test-recording.wav"
        },
        "call": {
            "id": "debug-call-" + str(int(datetime.now().timestamp()))
        }
    }
}

def test_webhook_debug():
    """Send debug webhook and check logs"""
    print("🔍 Debug Webhook Processing")
    print("=" * 50)
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    print(f"📞 Sending to: {endpoint}")
    print(f"📊 Test data:")
    print(f"   - Call ID: {DEBUG_WEBHOOK_DATA['message']['call']['id']}")
    print(f"   - Customer: {DEBUG_WEBHOOK_DATA['message']['analysis']['structuredData']['customer']['name']}")
    print(f"   - Phone: {DEBUG_WEBHOOK_DATA['message']['analysis']['structuredData']['customer']['phone']}")
    
    try:
        response = requests.post(
            endpoint,
            json=DEBUG_WEBHOOK_DATA,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\n✅ Response Status: {response.status_code}")
        print(f"📝 Response Content: {response.text}")
        
        if response.status_code == 200:
            print(f"\n🎯 SUCCESS: Webhook processed")
            print("\n🔍 DEBUGGING CHECKLIST:")
            print("1. ✅ Webhook received and parsed")
            print("2. ❓ SMS sending (check logs)")
            print("3. ❓ GHL note creation (check logs)")
            print("4. ❓ Environment variables (GHL_PIT_TOKEN, etc.)")
            print("5. ❓ CRM integration errors")
            
            print(f"\n📱 Expected SMS to: 202-540-0350")
            print(f"📝 Expected GHL note for: Hanson")
            
        else:
            print(f"❌ FAILED: Status {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def test_direct_ghl_contact_lookup():
    """Test if we can find the contact in GHL directly"""
    print("\n🔍 Testing Direct GHL Contact Lookup")
    print("=" * 50)
    
    # Test the get_contact_info function directly
    contact_lookup_data = {
        "message": {
            "type": "function_call",
            "function_call": {
                "name": "get_contact_info",
                "parameters": {
                    "phone": "202-540-0350"
                }
            }
        }
    }
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    try:
        response = requests.post(
            endpoint,
            json=contact_lookup_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"📞 Contact lookup response: {response.status_code}")
        print(f"📝 Response: {response.text}")
        
    except Exception as e:
        print(f"❌ Contact lookup error: {e}")

if __name__ == "__main__":
    test_webhook_debug()
    test_direct_ghl_contact_lookup()

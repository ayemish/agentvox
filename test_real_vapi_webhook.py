#!/usr/bin/env python3
"""
Test the real VAPI end-of-call-report webhook payload
This tests our actual production webhook endpoint with the exact data VAPI sends
"""

import json
import requests
import asyncio
from datetime import datetime

# The exact VAPI webhook payload from the user
REAL_VAPI_WEBHOOK_DATA = {
    "message": {
        "timestamp": 1757533770877,
        "type": "end-of-call-report",
        "analysis": {
            "summary": "Here's a summary of the service call:\n\n*   **Customer:** Hanson\n*   **Problem:** Loose faucet needs tightening.\n*   **Appointment:** Scheduled for Friday, September 12th, at 8:00 AM.\n*   **Service Address:** 9505 Locust Hill Drive, Great Falls, Virginia 22066.\n*   **Contact Number:** 202-540-0350 (confirmed in system).\n*   **Payment/Property Type:** Not discussed, assumed standard residential service.\n*   **Notes:** Customer will receive a confirmation email.",
            "structuredData": {
                "customer": {
                    "name": "Hanson",
                    "phone": "2025400350",
                    "email": "",
                    "contact_preference": ""
                },
                "property": {
                    "address": "9505 Locust Hill Drive, Great Falls, Virginia 22066",
                    "property_type": "residential",
                    "ownership_status": "owner",
                    "access_instructions": ""
                },
                "service_request": {
                    "problem_type": "other",
                    "problem_description": "faucet is loose, needs tightening",
                    "location": "",
                    "urgency": "standard",
                    "symptoms": ["loose faucet"]
                },
                "appointment": {
                    "preferred_date": "this Friday",
                    "preferred_time": "",
                    "scheduled_date": "September twelfth",
                    "scheduled_time": "8 AM",
                    "time_window": "",
                    "availability_notes": ""
                },
                "billing": {
                    "payment_responsibility": "customer",
                    "evaluation_fee_discussed": False,
                    "estimate_provided": "",
                    "special_pricing_notes": ""
                },
                "additional_info": {
                    "previous_service": True,
                    "warranty_work": False,
                    "special_instructions": "",
                    "follow_up_needed": False
                },
                "lead_source": "",
                "call_outcome": "scheduled",
                "technician_notes": "",
                "callback_required": False
            },
            "successEvaluation": "true"
        },
        "artifact": {
            "messages": [
                {
                    "role": "system",
                    "message": "# Updated System Prompt for New VAPI Tools..."
                },
                {
                    "role": "bot",
                    "message": "Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?"
                },
                {
                    "role": "user",
                    "message": "Hi. I'd like to schedule someone to come out to my house. My faucet is loose, so I need someone to tighten it."
                }
                # ... truncated for brevity
            ],
            "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hi. I'd like to schedule someone to come out to my house. My faucet is loose, so I need someone to tighten it.\nAI: I'd be happy to help you get that taken care of. Can I start by getting your phone number to look up your information?\nUser: 2 0 2 5 4 0 0 3 5 0.\nAI: 1 moment.\nAI: Hi, Hanson. Thanks for calling TN Standard. I see we have you in our\nAI: system. I'll be glad to help you with tightening your faucet. When would you like us to come out? Is there a specific date or time that works best for you?\nUser: Uh, this Friday would be great.\nAI: Just a sec.\nAI: We have availability this Friday, September twelfth at the\nAI: following times, 8 AM, 1 PM, 1 30 PM, and 4 30 PM. Which time works best for you?\nUser: Your first appointment on Friday is fine.\nAI: Got it. Friday at 8 AM. Can you confirm the address where the service will be performed?\nUser: 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6.\nAI: Give me a moment.\nAI: You're all set. I've scheduled your appointment for Friday, September twelfth at 8 AM to tighten your loose faucet at 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6. You'll receive a confirmation email shortly. Is there anything else\nAI: I can assist you with today?\nUser: No. Thank you. Goodbye.\nAI: You're very welcome. If you need anything else, feel free to reach out. Have a great day. Goodbye.",
            "recordingUrl": "https://storage.vapi.ai/7c227ffb-671d-42df-96cf-05b6b0a15809-1757533767049-8b6f4649-affd-4adf-b549-589f9f2d13e2-mono.wav"
        },
        "startedAt": "2025-09-10T19:47:44.959Z",
        "endedAt": "2025-09-10T19:49:24.528Z",
        "endedReason": "customer-ended-call",
        "call": {
            "id": "7c227ffb-671d-42df-96cf-05b6b0a15809"
        }
    }
}

def test_local_fastapi():
    """Test against local FastAPI backend"""
    print("🧪 Testing Real VAPI Webhook with Local FastAPI Backend")
    print("=" * 60)
    
    # Test both the production and local endpoints
    endpoints = [
        "http://localhost:8000/webhooks/vapi/function-call",
        "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    ]
    
    for endpoint in endpoints:
        print(f"\n📞 Testing endpoint: {endpoint}")
        print(f"📊 Payload structure:")
        print(f"   - Message type: {REAL_VAPI_WEBHOOK_DATA['message']['type']}")
        print(f"   - Call ID: {REAL_VAPI_WEBHOOK_DATA['message']['call']['id']}")
        print(f"   - Customer: {REAL_VAPI_WEBHOOK_DATA['message']['analysis']['structuredData']['customer']['name']}")
        print(f"   - Phone: {REAL_VAPI_WEBHOOK_DATA['message']['analysis']['structuredData']['customer']['phone']}")
        print(f"   - Transcript length: {len(REAL_VAPI_WEBHOOK_DATA['message']['artifact']['transcript'])} chars")
        
        try:
            response = requests.post(
                endpoint,
                json=REAL_VAPI_WEBHOOK_DATA,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            print(f"✅ Response Status: {response.status_code}")
            print(f"📝 Response Content: {response.text}")
            
            if response.status_code == 200:
                print(f"🎉 SUCCESS: {endpoint}")
                print("Expected post-call actions:")
                print("- ✅ AI analysis processed")
                print("- ✅ Follow-up SMS should be sent to 2025400350")
                print("- ✅ Call transcript stored as GHL note for Hanson")
            else:
                print(f"❌ FAILED: {endpoint}")
                print(f"Status: {response.status_code}")
                print(f"Response: {response.text}")
                
        except requests.exceptions.ConnectionError:
            if "localhost" in endpoint:
                print(f"⚠️  Local server not running at {endpoint}")
            else:
                print(f"❌ Connection failed to {endpoint}")
        except Exception as e:
            print(f"❌ Error testing {endpoint}: {e}")
    
    print("\n" + "=" * 60)
    print("🔍 What to check next:")
    print("1. Check phone 2025400350 for SMS from TN Standard")
    print("2. Check GHL contact notes for Hanson")
    print("3. Verify the call transcript and AI analysis are stored")

if __name__ == "__main__":
    test_local_fastapi()

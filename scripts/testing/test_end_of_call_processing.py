#!/usr/bin/env python3

"""
Test script to verify end-of-call processing with actual VAPI data structure
"""

import json
import requests

# Actual VAPI end-of-call-report data structure from your webhook
test_webhook_data = {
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
                "call_outcome": "scheduled"
            }
        },
        "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hi. I'd like to schedule someone to come out to my house. My faucet is loose, so I need someone to tighten it.\nAI: I'd be happy to help you get that taken care of. Can I start by getting your phone number to look up your information?\nUser: 2 0 2 5 4 0 0 3 5 0.\nAI: 1 moment.\nAI: Hi, Hanson. Thanks for calling TN Standard. I see we have you in our system. I'll be glad to help you with tightening your faucet. When would you like us to come out? Is there a specific date or time that works best for you?\nUser: Uh, this Friday would be great.\nAI: Just a sec.\nAI: We have availability this Friday, September twelfth at the following times, 8 AM, 1 PM, 1 30 PM, and 4 30 PM. Which time works best for you?\nUser: Your first appointment on Friday is fine.\nAI: Got it. Friday at 8 AM. Can you confirm the address where the service will be performed?\nUser: 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6.\nAI: Give me a moment.\nAI: You're all set. I've scheduled your appointment for Friday, September twelfth at 8 AM to tighten your loose faucet at 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6. You'll receive a confirmation email shortly. Is there anything else I can assist you with today?\nUser: No. Thank you. Goodbye.\nAI: You're very welcome. If you need anything else, feel free to reach out. Have a great day. Goodbye.",
        "call": {
            "id": "7c227ffb-671d-42df-96cf-05b6b0a15809"
        }
    }
}

def test_end_of_call_processing():
    """Test the end-of-call processing with actual VAPI data"""
    
    print("🧪 Testing End-of-Call Processing with Fixed Data Extraction")
    print("=" * 60)
    
    url = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    headers = {
        "Content-Type": "application/json"
    }
    
    print(f"📞 Sending end-of-call-report to: {url}")
    print(f"📊 Data includes:")
    print(f"   - Call ID: {test_webhook_data['message']['call']['id']}")
    print(f"   - Customer: {test_webhook_data['message']['analysis']['structuredData']['customer']['name']}")
    print(f"   - Phone: {test_webhook_data['message']['analysis']['structuredData']['customer']['phone']}")
    print(f"   - Transcript length: {len(test_webhook_data['message']['transcript'])} chars")
    print(f"   - Summary length: {len(test_webhook_data['message']['analysis']['summary'])} chars")
    print()
    
    try:
        response = requests.post(url, json=test_webhook_data, headers=headers, timeout=30)
        
        print(f"✅ Response Status: {response.status_code}")
        print(f"📝 Response Content: {response.text}")
        
        if response.status_code == 200:
            print("\n🎉 SUCCESS: End-of-call processing should now work!")
            print("Expected actions:")
            print("- ✅ AI analysis of call")
            print("- ✅ Follow-up SMS sent")
            print("- ✅ Call transcript stored as GHL note")
            print("\nCheck your phone for SMS and GHL for contact notes!")
        else:
            print(f"\n❌ FAILED: HTTP {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ REQUEST FAILED: {e}")

if __name__ == "__main__":
    test_end_of_call_processing()

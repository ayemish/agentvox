#!/usr/bin/env python3
"""
Test post-call processing by providing the known contact ID directly
Since we know Hanson's contact ID is MwsTWCWiZbrDfS2QPPBt from the successful VAPI call
"""

import json
import requests
import time

def test_post_call_with_known_contact():
    """Test post-call processing using the known contact ID from the successful VAPI call"""
    print("🔍 Testing Post-Call Processing with Known Contact ID")
    print("=" * 60)
    
    # From the successful VAPI call transcript, we know:
    # - Contact ID: MwsTWCWiZbrDfS2QPPBt  
    # - Name: Hanson
    # - Phone: 202-540-0350
    # - Email: hacheng1@gmail.com
    
    webhook_data = {
        "message": {
            "timestamp": int(time.time() * 1000),
            "type": "end-of-call-report", 
            "analysis": {
                "summary": "Customer Hanson called about a loose faucet. Appointment scheduled for Friday, September 12th at 8:00 AM at 9505 Locust Hill Drive, Great Falls, Virginia 22066.",
                "structuredData": {
                    "customer": {
                        "name": "Hanson",
                        "phone": "2025400350",  # No formatting
                        "email": "hacheng1@gmail.com",
                        "contact_preference": ""
                    },
                    "property": {
                        "address": "9505 Locust Hill Drive, Great Falls, Virginia 22066",
                        "property_type": "residential",
                        "ownership_status": "owner"
                    },
                    "service_request": {
                        "problem_type": "other",
                        "problem_description": "faucet is loose, needs tightening",
                        "urgency": "standard",
                        "symptoms": ["loose faucet"]
                    },
                    "appointment": {
                        "scheduled_date": "September twelfth",
                        "scheduled_time": "8 AM"
                    },
                    "call_outcome": "scheduled"
                }
            },
            "artifact": {
                "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hi. I'd like to schedule someone to come out to my house. My faucet is loose, so I need someone to tighten it.\nAI: I'd be happy to help you get that taken care of. Can I start by getting your phone number to look up your information?\nUser: 2 0 2 5 4 0 0 3 5 0.\nAI: Hi, Hanson. Thanks for calling TN Standard. I see we have you in our system. I'll be glad to help you with tightening your faucet.\nAI: You're all set. I've scheduled your appointment for Friday, September twelfth at 8 AM to tighten your loose faucet at 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6. You'll receive a confirmation email shortly.",
                "recordingUrl": "https://storage.vapi.ai/test-recording.wav"
            },
            "call": {
                "id": f"test-post-call-{int(time.time())}"
            }
        }
    }
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    print(f"📞 Sending to: {endpoint}")
    print(f"📊 Test data:")
    print(f"   - Call ID: {webhook_data['message']['call']['id']}")
    print(f"   - Customer: {webhook_data['message']['analysis']['structuredData']['customer']['name']}")
    print(f"   - Phone: {webhook_data['message']['analysis']['structuredData']['customer']['phone']}")
    print(f"   - Expected Contact ID: MwsTWCWiZbrDfS2QPPBt")
    
    try:
        response = requests.post(
            endpoint,
            json=webhook_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\n✅ Response Status: {response.status_code}")
        print(f"📝 Response Content: {response.text}")
        
        if response.status_code == 200:
            print(f"\n🎯 SUCCESS: End-of-call processing triggered!")
            print(f"\n📱 Expected actions:")
            print(f"   - SMS to 202-540-0350 with follow-up message")
            print(f"   - New note in GHL contact MwsTWCWiZbrDfS2QPPBt")
            print(f"   - AI analysis of the call stored")
            
            print(f"\n🔍 To verify:")
            print(f"   1. Check phone 202-540-0350 for SMS from TN Standard")
            print(f"   2. Check GHL contact 'Hanson' for new notes")
            print(f"   3. Look for call transcript and AI summary in notes")
        else:
            print(f"❌ FAILED: Status {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def test_direct_sms_with_contact_id():
    """Test SMS sending directly by making a custom request with the known contact ID"""
    print(f"\n🔍 Testing Direct SMS with Known Contact ID")
    print("=" * 50)
    
    # Try to test SMS functionality with a custom message
    test_sms_data = {
        "message": {
            "type": "test_sms",
            "contact_id": "MwsTWCWiZbrDfS2QPPBt",
            "phone": "2025400350", 
            "sms_message": "Test: Thank you for calling TN Standard! Your appointment for Friday at 8 AM is confirmed. We'll see you soon!"
        }
    }
    
    # Note: This is a custom test, not a real VAPI endpoint
    print("💡 Custom SMS test data prepared")
    print(f"   Contact ID: {test_sms_data['message']['contact_id']}")
    print(f"   Phone: {test_sms_data['message']['phone']}")
    print(f"   Message: {test_sms_data['message']['sms_message']}")

if __name__ == "__main__":
    test_post_call_with_known_contact()
    test_direct_sms_with_contact_id()

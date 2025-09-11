#!/usr/bin/env python3
"""
Test the real end-of-call summary and transcript from the actual VAPI call
This uses the exact data that VAPI sent us from the successful call
"""

import json
import requests
import time

def test_real_vapi_end_of_call():
    """Test using the EXACT end-of-call data from the real VAPI call"""
    print("🎯 Testing REAL End-of-Call Data from VAPI")
    print("=" * 60)
    
    # This is the EXACT end-of-call-report that VAPI sent us from the real call
    real_vapi_data = {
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
                        "symptoms": [
                            "loose faucet"
                        ]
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
                "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hi. I'd like to schedule someone to come out to my house. My faucet is loose, so I need someone to tighten it.\nAI: I'd be happy to help you get that taken care of. Can I start by getting your phone number to look up your information?\nUser: 2 0 2 5 4 0 0 3 5 0.\nAI: 1 moment.\nAI: Hi, Hanson. Thanks for calling TN Standard. I see we have you in our\nAI: system. I'll be glad to help you with tightening your faucet. When would you like us to come out? Is there a specific date or time that works best for you?\nUser: Uh, this Friday would be great.\nAI: Just a sec.\nAI: We have availability this Friday, September twelfth at the\nAI: following times, 8 AM, 1 PM, 1 30 PM, and 4 30 PM. Which time works best for you?\nUser: Your first appointment on Friday is fine.\nAI: Got it. Friday at 8 AM. Can you confirm the address where the service will be performed?\nUser: 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6.\nAI: Give me a moment.\nAI: You're all set. I've scheduled your appointment for Friday, September twelfth at 8 AM to tighten your loose faucet at 9 5 0 5 Locust Hill Drive, Great Falls, Virginia 2 2 0 6 6. You'll receive a confirmation email shortly. Is there anything else\nAI: I can assist you with today?\nUser: No. Thank you. Goodbye.\nAI: You're very welcome. If you need anything else, feel free to reach out. Have a great day. Goodbye.",
                "recordingUrl": "https://storage.vapi.ai/7c227ffb-671d-42df-96cf-05b6b0a15809-1757533767049-8b6f4649-affd-4adf-b549-589f9f2d13e2-mono.wav",
                "stereoRecordingUrl": "https://storage.vapi.ai/7c227ffb-671d-42df-96cf-05b6b0a15809-1757533767049-84dc7f3c-d137-4055-8315-91ba19cdaf3f-stereo.wav"
            },
            "startedAt": "2025-09-10T19:47:44.959Z",
            "endedAt": "2025-09-10T19:49:24.528Z",
            "endedReason": "customer-ended-call",
            "call": {
                "id": "7c227ffb-671d-42df-96cf-05b6b0a15809"
            }
        }
    }
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    print(f"📞 Sending to: {endpoint}")
    print(f"📊 REAL VAPI Data:")
    print(f"   - Original Call ID: {real_vapi_data['message']['call']['id']}")
    print(f"   - Customer: {real_vapi_data['message']['analysis']['structuredData']['customer']['name']}")
    print(f"   - Phone: {real_vapi_data['message']['analysis']['structuredData']['customer']['phone']}")
    print(f"   - Problem: {real_vapi_data['message']['analysis']['structuredData']['service_request']['problem_description']}")
    print(f"   - Appointment: {real_vapi_data['message']['analysis']['structuredData']['appointment']['scheduled_date']} at {real_vapi_data['message']['analysis']['structuredData']['appointment']['scheduled_time']}")
    print(f"   - Address: {real_vapi_data['message']['analysis']['structuredData']['property']['address']}")
    print(f"   - Transcript Length: {len(real_vapi_data['message']['artifact']['transcript'])} characters")
    print(f"   - Summary Length: {len(real_vapi_data['message']['analysis']['summary'])} characters")
    
    print(f"\n📋 VAPI Summary:")
    print(f"   {real_vapi_data['message']['analysis']['summary']}")
    
    print(f"\n📝 Full Transcript Preview:")
    transcript = real_vapi_data['message']['artifact']['transcript']
    print(f"   {transcript[:300]}...")
    
    try:
        print(f"\n🚀 Sending real end-of-call data...")
        response = requests.post(
            endpoint,
            json=real_vapi_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\n✅ Response Status: {response.status_code}")
        print(f"📝 Response Content: {response.text}")
        
        if response.status_code == 200:
            print(f"\n🎉 SUCCESS: Real end-of-call processing completed!")
            print(f"\n🔍 Expected Actions:")
            print(f"   - ✅ AI analyzed the real call transcript")
            print(f"   - ✅ Follow-up SMS generated based on appointment booking")
            print(f"   - ✅ Full call transcript stored in GHL notes")
            print(f"   - ✅ VAPI summary and structured data processed")
            print(f"   - ✅ Customer context: Hanson, loose faucet, Friday 8 AM appointment")
            
            print(f"\n📱 Check Results:")
            print(f"   1. Phone 202-540-0350 for personalized SMS about Friday appointment")
            print(f"   2. GHL contact 'Hanson' for new detailed call note")
            print(f"   3. Note should include: appointment confirmation, faucet repair details")
            
        else:
            print(f"❌ FAILED: Status {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def test_custom_end_of_call():
    """Test with a custom end-of-call scenario"""
    print(f"\n🎯 Testing Custom End-of-Call Scenario")
    print("=" * 60)
    
    # Create a custom scenario for additional testing
    custom_data = {
        "message": {
            "timestamp": int(time.time() * 1000),
            "type": "end-of-call-report",
            "analysis": {
                "summary": "Customer Sarah called about an emergency plumbing leak in her basement. Scheduled urgent appointment for tomorrow morning. Customer stressed about potential water damage.",
                "structuredData": {
                    "customer": {
                        "name": "Sarah Johnson",
                        "phone": "5551234567",
                        "email": "sarah@example.com"
                    },
                    "service_request": {
                        "problem_type": "leak",
                        "problem_description": "basement flooding from burst pipe",
                        "urgency": "emergency"
                    },
                    "appointment": {
                        "scheduled_date": "tomorrow",
                        "scheduled_time": "8:00 AM"
                    },
                    "call_outcome": "emergency_scheduled"
                }
            },
            "artifact": {
                "transcript": "Customer: Help! I have water everywhere in my basement! Agent: I understand this is urgent. Let me get someone out to you first thing tomorrow morning at 8 AM. Customer: Thank you so much!",
                "recordingUrl": "https://storage.vapi.ai/custom-test.wav"
            },
            "call": {
                "id": f"custom-emergency-{int(time.time())}"
            }
        }
    }
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    print(f"📞 Testing custom emergency scenario...")
    print(f"   Customer: {custom_data['message']['analysis']['structuredData']['customer']['name']}")
    print(f"   Issue: {custom_data['message']['analysis']['structuredData']['service_request']['problem_description']}")
    print(f"   Urgency: {custom_data['message']['analysis']['structuredData']['service_request']['urgency']}")
    
    try:
        response = requests.post(
            endpoint,
            json=custom_data,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"\n✅ Custom Scenario Status: {response.status_code}")
        print(f"📝 Response: {response.text}")
        
        if response.status_code == 200:
            print(f"✅ Custom emergency scenario processed successfully!")
        
    except Exception as e:
        print(f"❌ Custom test error: {e}")

if __name__ == "__main__":
    test_real_vapi_end_of_call()
    test_custom_end_of_call()

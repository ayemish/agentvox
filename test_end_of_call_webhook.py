#!/usr/bin/env python3
"""
Test End-of-Call-Report Webhook Processing
Simulates the exact webhook structure that VAPI sends for end-of-call-report
"""

import asyncio
import aiohttp
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Your deployed URL
BASE_URL = "https://voice-agent-platform-production.up.railway.app"
WEBHOOK_URL = f"{BASE_URL}/webhooks/vapi/function-call"

# Simulated end-of-call-report webhook data based on your error logs
END_OF_CALL_WEBHOOK = {
    "message": {
        "timestamp": 1757710566583,
        "type": "end-of-call-report",
        "analysis": {
            "summary": "Here is a summary of the service call:\n\n* **Customer:** Hanson reported a loose faucet needing tightening.\n* **Appointment:** Scheduled for Wednesday, September 18th at 9:00 AM.\n* **Service Address:** 9505 Locust Hill Drive, Great Falls, VA 22066\n* **Contact Number:** 202-540-0350 (confirmed by AI)\n* **Payment/Property Type:** Not discussed in the call.\n* **Special Instructions:** None.",
            "structuredData": {
                "customer": {
                    "name": "Hanson",
                    "phone": "2025400350", 
                    "email": "hacheng1@gmail.com",
                    "contact_preference": ""
                },
                "property": {
                    "address": "9505 Locust Hill Drive, Great Falls, VA 22066",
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
                    "preferred_date": "Next Wednesday",
                    "preferred_time": "morning",
                    "scheduled_date": "September eighteenth", 
                    "scheduled_time": "9 AM",
                    "time_window": "",
                    "availability_notes": ""
                }
            },
            "successEvaluation": "true"
        },
        "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Because I wanted to learn more about your service I need to have someone come to my home. To make sure that my faucet is tightened. It's really loose right now.\nAI: I'd be happy to help with that. To get started, can I have your phone number so I can check if you're already in our system?\nUser: Sure. It's 2 0 2 5 4 0 0 3 5 0.\nAI: 1 moment.\nAI: Thanks for providing your details, Hanson. I see you're already in our system. Your address is listed as 9 5 0 5 Locust Hill Drive, Great Falls, VA 2 2 0 6 6. Are we performing the service there?\nUser: Yes.\nAI: Great. When would you like us to come out to tighten your loose faucet? Do you have a preferred date and time?\nUser: Next Wednesday morning would be great.\nAI: Give me a moment.\nAI: We have several openings available next Wednesday morning. Here are the time slots. 8 AM. 8 30 AM, 9 AM, 9\nUser: 9 AM work.\nAI: just a sec.\nAI: Your appointment has been scheduled for Wednesday, September eighteenth at 9 AM at 9 5 0 Locust Hill Drive, Great Falls, VA. 2 2 0 6 6 to tighten your loose faucet. You'll receive a confirmation email shortly. Let me know if there's anything else I can assist you with.\nUser: Thanks. Goodbye.",
        "call": {
            "id": "f10a4f96-ce59-4988-9091-b29e8597c5bf",
            "orgId": "cb413967-31fe-4029-aa82-d9ee46216c50",
            "status": "completed",
            "endedReason": "customer-ended-call",
            "cost": 0.2431
        }
    }
}


async def test_end_of_call_webhook():
    """Send simulated end-of-call-report webhook"""
    print("🧪 Testing End-of-Call-Report Webhook Processing")
    print(f"🎯 Target URL: {WEBHOOK_URL}")
    
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "VAPI/1.0"
    }
    
    timeout = aiohttp.ClientTimeout(total=60)  # Longer timeout for processing
    
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            print("📡 Sending end-of-call-report webhook...")
            print(f"📞 Call ID: {END_OF_CALL_WEBHOOK['message']['call']['id']}")
            print(f"📋 Customer: {END_OF_CALL_WEBHOOK['message']['analysis']['structuredData']['customer']['name']}")
            print(f"📱 Phone: {END_OF_CALL_WEBHOOK['message']['analysis']['structuredData']['customer']['phone']}")
            
            async with session.post(WEBHOOK_URL, json=END_OF_CALL_WEBHOOK, headers=headers) as response:
                status = response.status
                response_text = await response.text()
                
                print(f"📊 Response Status: {status}")
                
                if status == 200:
                    try:
                        response_json = json.loads(response_text)
                        print("✅ SUCCESS! Webhook processed:")
                        print(json.dumps(response_json, indent=2))
                        
                        # Check if it was processed as end-of-call-report
                        if response_json.get("message") == "end-of-call-report processed":
                            print("🎉 End-of-call-report successfully routed to AI agents!")
                            print("📝 Call record should now be created in GHL with:")
                            print("   - Full transcript")
                            print("   - AI analysis")  
                            print("   - Summary")
                            print("   - Call metadata")
                            return True
                        
                    except json.JSONDecodeError:
                        print(f"✅ SUCCESS! Response (text): {response_text}")
                        return True
                else:
                    print(f"❌ FAILED! Status: {status}")
                    print(f"Error: {response_text}")
                    return False
                
    except asyncio.TimeoutError:
        print("⏰ TIMEOUT! The webhook processing took too long")
        return False
    except aiohttp.ClientConnectorError as e:
        print(f"🔌 CONNECTION ERROR! Could not connect to {WEBHOOK_URL}")
        print(f"Error: {e}")
        return False
    except Exception as e:
        print(f"💥 UNEXPECTED ERROR: {e}")
        return False


async def main():
    """Run the end-of-call webhook test"""
    print("=" * 60)
    print("🎯 VAPI End-of-Call-Report Test")
    print("Testing if call records are now being created in GHL")
    print("=" * 60)
    
    success = await test_end_of_call_webhook()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ TEST PASSED!")
        print("📞 End-of-call processing should now work correctly")
        print("📝 Check GHL contact notes for the call record")
    else:
        print("❌ TEST FAILED!")
        print("🔧 Check the error messages above for debugging")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
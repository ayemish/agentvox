#!/usr/bin/env python3
"""
End-of-Call Report Simulation Script
Sends the exact VAPI webhook data to test the system without making actual calls
"""

import requests
import json
import sys

# Your webhook endpoint
WEBHOOK_URL = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"

# The exact end-of-call report data from your logs
END_OF_CALL_DATA = {
    "message": {
        "timestamp": 1757747611096,
        "type": "end-of-call-report",
        "analysis": {
            "summary": "Here's a summary of the call:\n\n*   **Customer:** Hanson\n*   **Problem:** Loose kitchen faucet.\n*   **Appointment:** Scheduled for Thursday, September 18th at 2:00 PM.\n*   **Service Address:** 9505 Locust Hill Drive, Great Falls, VA.\n*   **Property Type:** Residential (customer's house). Payment responsibility not discussed.\n*   **Contact Number:** 202-540-0350.\n*   **Notes:** No specific service fees or policies were discussed during this call.",
            "structuredData": {
                "customer": {
                    "name": "Hanson",
                    "phone": "2025400350",
                    "email": "",
                    "contact_preference": ""
                },
                "property": {
                    "address": "9505 Locust Hill Drive, Great Falls, VA",
                    "property_type": "residential",
                    "ownership_status": "owner",
                    "access_instructions": ""
                },
                "service_request": {
                    "problem_type": "other",
                    "problem_description": "loose kitchen faucet",
                    "location": "kitchen",
                    "urgency": "standard",
                    "symptoms": []
                },
                "appointment": {
                    "preferred_date": "next Thursday",
                    "preferred_time": "4 PM",
                    "scheduled_date": "September eighteenth",
                    "scheduled_time": "2 PM",
                    "time_window": "",
                    "availability_notes": "available slots at 2 PM and 4:30 PM"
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
                    "role": "tool_call_result",
                    "time": 1757747565427,
                    "secondsFromStart": 28.899,
                    "name": "get_contact_info",
                    "result": "{\"contact\":{\"found\":true,\"first_name\":\"hanson\",\"last_name\":\"vapi\",\"email\":\"hacheng1@gmail.com\",\"phone\":\"+12025400350\",\"last_service\":\"No previous service recorded\",\"notes\":\"\",\"service_history\":[\"No service history available\"],\"preferred_time\":\"\",\"address\":\"9505 locust hill drive, great falls, va, 22066\",\"ghl_contact_id\":\"MwsTWCWiZbrDfS2QPPBt\"},\"message\":\"Found existing customer: hanson vapi\"}",
                    "metadata": {},
                    "toolCallId": "call_e2kGcaHo8BLnzuDiI9ifWOWw"
                },
                {
                    "role": "tool_call_result",
                    "time": 1757747586639,
                    "secondsFromStart": 50.111,
                    "name": "book_appointment",
                    "result": "{\"appointment_id\":\"AjS1A0qWxfdloe4IsNlH\",\"message\":\"Appointment scheduled for 2025-09-18 at 14:00\",\"details\":{\"date\":\"2025-09-18\",\"time\":\"14:00\",\"service\":\"Fixing loose kitchen faucet\",\"address\":\"9505 Locust Hill Drive, Great Falls, VA, 22066\",\"customer_email\":\"hacheng1@gmail.com\",\"status\":\"confirmed_in_ghl\"}}",
                    "metadata": {},
                    "toolCallId": "call_v6aLg7tPQGF2OwdhCPQ40x7O"
                }
            ],
            "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hey, Aaron. Um, I'm wondering if you could come out to my house next Thursday around 4 PM to fix a loose faucet. In my kitchen.\nAI: Thanks for reaching out. Before we get started, can I have your phone number to look up information in our system?\nUser: Sure. 2 0 2 5 4 0 0 3 5 0.\nAI: Just a sec.\nAI: Give me a moment.\nAI: Hi, Hanson. Thanks for calling TN Standard.\nAI: I found your information, and I'll be glad to help you with your loose kitchen faucet. On Thursday, September eighteenth, we have available slots at 2 PM and 4 30 PM. Unfortunately,\nUser: 2 2 PM works. Let's do that.\nAI: 1 moment.\nAI: Your appointment is confirmed for Thursday, September eighteenth at 2 PM. We'll be coming to your address at 9 5 0 5 Locust Hill Drive, Great Falls, VA to the loose kitchen faucet. You'll receive an\nUser: Great. Thank you. Take care.\nAI: You're very welcome.\nUser: Bye bye.\n"
        },
        "startedAt": "2025-09-13T07:12:16.528Z",
        "endedAt": "2025-09-13T07:13:25.213Z",
        "endedReason": "customer-ended-call",
        "summary": "Here's a summary of the call:\n\n*   **Customer:** Hanson\n*   **Problem:** Loose kitchen faucet.\n*   **Appointment:** Scheduled for Thursday, September 18th at 2:00 PM.\n*   **Service Address:** 9505 Locust Hill Drive, Great Falls, VA.\n*   **Property Type:** Residential (customer's house). Payment responsibility not discussed.\n*   **Contact Number:** 202-540-0350.\n*   **Notes:** No specific service fees or policies were discussed during this call.",
        "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. This is Erin. How can I help you today?\nUser: Hey, Aaron. Um, I'm wondering if you could come out to my house next Thursday around 4 PM to fix a loose faucet. In my kitchen.\nAI: Thanks for reaching out. Before we get started, can I have your phone number to look up information in our system?\nUser: Sure. 2 0 2 5 4 0 0 3 5 0.\nAI: Just a sec.\nAI: Give me a moment.\nAI: Hi, Hanson. Thanks for calling TN Standard.\nAI: I found your information, and I'll be glad to help you with your loose kitchen faucet. On Thursday, September eighteenth, we have available slots at 2 PM and 4 30 PM. Unfortunately,\nUser: 2 2 PM works. Let's do that.\nAI: 1 moment.\nAI: Your appointment is confirmed for Thursday, September eighteenth at 2 PM. We'll be coming to your address at 9 5 0 5 Locust Hill Drive, Great Falls, VA to the loose kitchen faucet. You'll receive an\nUser: Great. Thank you. Take care.\nAI: You're very welcome.\nUser: Bye bye.\n",
        "call": {
            "id": "63235500-84e4-4dbc-923a-ffb12374387c"
        }
    }
}

def simulate_end_of_call_report():
    """Send the end-of-call report to test the webhook processing"""
    print("🧪 Simulating VAPI End-of-Call Report...")
    print(f"📡 Sending to: {WEBHOOK_URL}")
    
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "VAPI-Webhook-Simulator/1.0"
    }
    
    try:
        print("📤 Sending webhook data...")
        response = requests.post(
            WEBHOOK_URL,
            json=END_OF_CALL_DATA,
            headers=headers,
            timeout=30
        )
        
        print(f"📥 Response Status: {response.status_code}")
        print(f"📥 Response Headers: {dict(response.headers)}")
        
        if response.text:
            try:
                response_data = response.json()
                print(f"📥 Response JSON: {json.dumps(response_data, indent=2)}")
            except:
                print(f"📥 Response Text: {response.text}")
        
        if response.status_code == 200:
            print("✅ Webhook simulation successful!")
            print("\n🔍 Check your logs for:")
            print("   - 📞 Voice call check debug messages")
            print("   - 📱 SMS sending confirmation")
            print("   - 📝 Call notes creation in GHL")
            print("   - ✅ Integration Orchestrator completion")
        else:
            print(f"❌ Webhook simulation failed with status {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False
    
    return True

def simulate_with_different_call_id():
    """Simulate with a new call ID to avoid duplicates"""
    import time
    import uuid
    
    # Create modified data with new call ID
    modified_data = json.loads(json.dumps(END_OF_CALL_DATA))
    new_call_id = str(uuid.uuid4())
    current_timestamp = int(time.time() * 1000)
    
    # Update call ID and timestamp
    modified_data["message"]["call"]["id"] = new_call_id
    modified_data["message"]["timestamp"] = current_timestamp
    
    print(f"🧪 Simulating with new call ID: {new_call_id}")
    
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "VAPI-Webhook-Simulator/1.0"
    }
    
    try:
        response = requests.post(
            WEBHOOK_URL,
            json=modified_data,
            headers=headers,
            timeout=30
        )
        
        print(f"📥 Response Status: {response.status_code}")
        if response.text:
            try:
                response_data = response.json()
                print(f"📥 Response: {json.dumps(response_data, indent=2)}")
            except:
                print(f"📥 Response Text: {response.text}")
        
        return response.status_code == 200
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

if __name__ == "__main__":
    print("🎯 VAPI End-of-Call Report Simulator")
    print("=" * 50)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--new-id":
        success = simulate_with_different_call_id()
    else:
        success = simulate_end_of_call_report()
    
    if success:
        print("\n✅ Simulation completed successfully!")
        print("💡 Tip: Use --new-id flag to generate a new call ID for testing")
    else:
        print("\n❌ Simulation failed!")
        sys.exit(1)
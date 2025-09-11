#!/usr/bin/env python3
"""
Simple test to reproduce the exact get_contact_info call that worked during the VAPI call
"""

import json
import requests

def test_exact_vapi_lookup():
    """Test the exact same get_contact_info call that worked during the VAPI call"""
    print("🔍 Testing Exact VAPI Contact Lookup")
    print("=" * 50)
    
    # This is the EXACT same call that worked during the VAPI conversation
    # From the transcript: "get_contact_info with phone 202-540-0350" returned successful contact data
    exact_vapi_data = {
        "message": {
            "type": "function_call",
            "function_call": {
                "name": "get_contact_info",
                "arguments": '{"phone": "202-540-0350"}'
            }
        }
    }
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    print(f"📞 Calling: {endpoint}")
    print(f"📊 Using exact VAPI format with phone: 202-540-0350")
    
    try:
        response = requests.post(
            endpoint,
            json=exact_vapi_data,
            headers={"Content-Type": "application/json"},
            timeout=20
        )
        
        print(f"\n✅ Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"📝 Full Response: {json.dumps(result, indent=2)}")
            
            # Look for contact in the response
            if "result" in result:
                contact_result = result["result"]
                print(f"\n🔍 Contact Result Analysis:")
                
                if isinstance(contact_result, str):
                    # Try to parse if it's a JSON string
                    try:
                        contact_data = json.loads(contact_result)
                        print(f"📋 Parsed Contact Data: {json.dumps(contact_data, indent=2)}")
                        
                        if contact_data.get("contact", {}).get("found"):
                            print(f"✅ CONTACT FOUND!")
                            contact = contact_data["contact"]
                            print(f"   Name: {contact.get('first_name')} {contact.get('last_name')}")
                            print(f"   Email: {contact.get('email')}")
                            print(f"   Phone: {contact.get('phone')}")
                            print(f"   GHL ID: {contact.get('ghl_contact_id')}")
                            return contact.get('ghl_contact_id')
                        else:
                            print(f"❌ Contact not found in parsed data")
                    except json.JSONDecodeError:
                        print(f"📄 Response is plain text: {contact_result}")
                elif isinstance(contact_result, dict):
                    print(f"📋 Contact Data: {json.dumps(contact_result, indent=2)}")
                else:
                    print(f"❓ Unexpected result type: {type(contact_result)}")
            else:
                print(f"❌ No 'result' key in response")
        else:
            print(f"❌ Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    return None

def test_with_found_contact_id(contact_id):
    """If we find the contact, test post-call processing with the correct ID"""
    if not contact_id:
        print("\n❌ No contact ID found, cannot test post-call processing")
        return
    
    print(f"\n🔄 Testing Post-Call Processing with Contact ID: {contact_id}")
    print("=" * 60)
    
    # Create end-of-call-report with the found contact ID
    test_webhook = {
        "message": {
            "timestamp": 1757533770877,
            "type": "end-of-call-report",
            "analysis": {
                "summary": "Customer Hanson called about loose faucet. Appointment scheduled for Friday, September 12th at 8:00 AM.",
                "structuredData": {
                    "customer": {
                        "name": "Hanson",
                        "phone": "2025400350",
                        "ghl_contact_id": contact_id  # Include the found contact ID
                    },
                    "call_outcome": "scheduled"
                }
            },
            "artifact": {
                "transcript": "AI: Hi there. Thanks for calling Tennessee Standard. Customer scheduled appointment.",
                "recordingUrl": "https://storage.vapi.ai/test.wav"
            },
            "call": {
                "id": f"test-post-call-{int(time.time())}"
            }
        }
    }
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    try:
        response = requests.post(
            endpoint,
            json=test_webhook,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        
        print(f"📞 Post-call Status: {response.status_code}")
        print(f"📝 Response: {response.text}")
        
        if response.status_code == 200:
            print(f"✅ Post-call processing triggered!")
            print(f"📱 Check phone 202-540-0350 for SMS")
            print(f"📝 Check GHL contact {contact_id} for new notes")
        
    except Exception as e:
        print(f"❌ Post-call error: {e}")

if __name__ == "__main__":
    import time
    contact_id = test_exact_vapi_lookup()
    test_with_found_contact_id(contact_id)

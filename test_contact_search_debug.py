#!/usr/bin/env python3
"""
Debug contact search issues with phone number formatting
"""

import json
import requests
import asyncio
from datetime import datetime

def test_contact_search_variations():
    """Test different phone number formats to see which one works"""
    print("🔍 Testing Contact Search with Different Phone Formats")
    print("=" * 60)
    
    endpoint = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
    
    # Test different phone number formats
    phone_variations = [
        "202-540-0350",    # with dashes
        "2025400350",      # no formatting
        "+12025400350",    # with country code
        "(202) 540-0350",  # with parentheses
        "202.540.0350",    # with dots
        "12025400350"      # with 1 prefix
    ]
    
    for phone in phone_variations:
        print(f"\n📞 Testing phone format: '{phone}'")
        
        test_data = {
            "message": {
                "type": "function_call", 
                "function_call": {
                    "name": "get_contact_info",
                    "parameters": {
                        "phone": phone
                    }
                }
            }
        }
        
        try:
            response = requests.post(
                endpoint,
                json=test_data,
                headers={"Content-Type": "application/json"},
                timeout=15
            )
            
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"   Response: {result}")
                
                # Check if contact was found
                if "contact" in result.get("result", {}):
                    contact = result["result"]["contact"]
                    if contact.get("found"):
                        print(f"   ✅ FOUND: {contact.get('first_name')} {contact.get('last_name')}")
                        print(f"   GHL ID: {contact.get('ghl_contact_id')}")
                    else:
                        print(f"   ❌ NOT FOUND")
                else:
                    print(f"   ❓ Unexpected response format")
            else:
                print(f"   ❌ ERROR: {response.text}")
                
        except Exception as e:
            print(f"   ❌ Exception: {e}")

def test_manual_ghl_search():
    """Test if we can manually search GHL with curl to compare"""
    print(f"\n🔍 Manual GHL Search Test")
    print("=" * 40)
    
    # This would be the equivalent curl command we should test:
    curl_command = '''
curl -L -X GET 'https://services.leadconnectorhq.com/contacts/?query=2025400350' \\
-H 'Content-Type: application/json' \\
-H 'Accept: application/json' \\
-H 'Version: 2021-07-28' \\
-H 'Authorization: Bearer pit-5a20c3c2-53ec-46e0-9a65-5da518696691'
'''
    
    print("To test manually, run this curl command:")
    print(curl_command)

if __name__ == "__main__":
    test_contact_search_variations()
    test_manual_ghl_search()

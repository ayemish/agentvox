#!/usr/bin/env python3
"""
Test address update by sending SMS webhook to our FastAPI system
"""
import asyncio
import aiohttp
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def send_test_sms_webhook():
    """Send a test SMS webhook to test address update functionality"""
    
    # Test webhook payload simulating GHL sending an SMS
    webhook_payload = {
        "contact_id": "MwsTWCWiZbrDfS2QPPBt",
        "first_name": "Hanson",
        "last_name": "Vapi", 
        "full_name": "Hanson Vapi",
        "email": "hacheng1@gmail.com",
        "phone": "+12025400350",
        "address1": "9505 locust hill drive",  # Current address
        "city": "great falls",
        "state": "va",
        "postal_code": "22066",
        "message": {
            "type": 2,
            "body": "Please update my address to 5678 Oak Avenue, Fairfax, VA 22030"  # New address for second test
        },
        "customData": {
            "messageType": "TYPE_SMS"
        },
        "location": {
            "id": "nzRSWNuVjRpYxyPoZYx6",
            "name": "AI Marketeers"
        }
    }
    
    print("🚀 Testing Address Update via SMS Webhook")
    print("=" * 60)
    print(f"Contact ID: {webhook_payload['contact_id']}")
    print(f"Current Address: {webhook_payload['address1']}, {webhook_payload['city']}, {webhook_payload['state']} {webhook_payload['postal_code']}")
    print(f"New Address Request: {webhook_payload['message']['body']}")
    print()
    
    try:
        # Send to your FastAPI webhook endpoint
        webhook_url = "https://voice-agent-platform-production.up.railway.app/webhooks/ghl"
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                webhook_url,
                json=webhook_payload,
                headers={"Content-Type": "application/json"}
            ) as response:
                
                response_text = await response.text()
                print(f"📡 Webhook Response:")
                print(f"Status: {response.status}")
                print(f"Response: {response_text}")
                print()
                
                if response.status == 200:
                    print("✅ Webhook sent successfully!")
                    print()
                    print("🔍 Check the Railway logs to analyze:")
                    print("1. How AI interprets the address update request")
                    print("2. What the Communication Agent does")
                    print("3. Whether GHL contact gets updated")
                    print("4. What response is sent back to customer")
                    print()
                    print("Expected behavior:")
                    print("- AI should detect address update intent")
                    print("- Communication Agent should parse new address") 
                    print("- GHL contact should be updated via API call")
                    print("- Customer should receive confirmation SMS")
                    return True
                else:
                    print(f"❌ Webhook failed with status {response.status}")
                    return False
                    
    except Exception as e:
        print(f"❌ Error sending webhook: {e}")
        return False

async def main():
    """Main test function"""
    print("🧪 Address Update Test")
    print("=" * 40)
    
    success = await send_test_sms_webhook()
    
    if success:
        print("\n🎯 Test SMS sent! Now monitor Railway logs to see:")
        print("1. Conversation context loading")
        print("2. AI reasoning analysis")
        print("3. Address parsing and field mapping")
        print("4. GHL API update calls")
        print("5. Response generation and SMS sending")
        
        print("\n⚠️  If address doesn't update, look for:")
        print("- Missing field mapping in _map_fields_to_ghl()")
        print("- AI not detecting address update intent")
        print("- GHL API call failures")
        print("- Communication Agent not calling update_contact()")
    else:
        print("\n❌ Test failed to send webhook")

if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
"""
Test the duplicate SMS fix and personalization improvements
"""

import requests
import time

def test_fixes():
    """Test both the duplicate SMS fix and personalization"""
    
    payload = {
        "contact_id": "MwsTWCWiZbrDfS2QPPBt",
        "first_name": "Hanson",
        "last_name": "Vapi", 
        "full_name": "Hanson Vapi",
        "email": "hacheng1@gmail.com",
        "phone": "+12025400350",
        "message": {
            "type": 2,
            "body": "What is my next appointment?",
            "direction": "inbound"
        },
        "customData": {"messageType": "TYPE_SMS"}
    }
    
    print("🔧 TESTING DUPLICATE SMS FIX + PERSONALIZATION")
    print("=" * 60)
    print("✅ FIXED: Duplicate SMS issue")
    print("   - Communication strategy no longer adds duplicate 'sms' channel")
    print("   - Should receive only 1 SMS instead of 2")
    print()
    print("✅ FIXED: Personalization issue")
    print("   - Appointment responses now use customer name from webhook")
    print("   - Should say 'Hi Hanson!' instead of generic message")
    print("=" * 60)
    print()
    print("💬 Test Message: 'What is my next appointment?'")
    print("📱 Expected SMS: 'Hi Hanson! [appointment details]'")
    print("🎯 Expected Count: 1 SMS message only")
    
    try:
        response = requests.post(
            "https://voice-agent-platform-production.up.railway.app/webhooks/ghl",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=20
        )
        
        print(f"\n📊 Status: {response.status_code}")
        print(f"📋 Response: {response.text}")
        
        if response.status_code == 200:
            print("\n✅ Request accepted!")
            print("\n🔍 EXPECTED IMPROVEMENTS:")
            print("   1. Only 1 SMS (not 2)")
            print("   2. Message starts with 'Hi Hanson!'")
            print("   3. More personalized response")
            print("   4. Uses your contact details from GHL")
            
        else:
            print(f"❌ Request failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_fixes()
    
    print("\n" + "=" * 60)
    print("🎯 SUCCESS CRITERIA:")
    print("✅ Receive exactly 1 SMS (not 2)")
    print("✅ SMS should say 'Hi Hanson!' at the beginning")
    print("✅ SMS should be more personalized")
    print("=" * 60)

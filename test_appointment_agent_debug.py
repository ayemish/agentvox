#!/usr/bin/env python3
"""
Test with enhanced Appointment Agent debugging
"""

import requests

def test_appointment_agent_debug():
    """Test with detailed Appointment Agent logging"""
    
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
    
    print("🔍 APPOINTMENT AGENT DEBUGGING TEST")
    print("=" * 60)
    print("🎯 This will show exactly what the Appointment Agent is doing:")
    print()
    print("📋 LOOK FOR THESE LOGS IN RAILWAY:")
    print("🔍 'APPOINTMENT AGENT: Starting appointment lookup for MwsTWCWiZbrDfS2QPPBt'")
    print("🔐 'APPOINTMENT AGENT: Authenticating with GHL...'")
    print("✅ 'APPOINTMENT AGENT: GHL authentication successful'")
    print("📞 'APPOINTMENT AGENT: Calling GHL API for appointments...'")
    print("📊 'APPOINTMENT AGENT: Received X appointments from GHL'")
    print("📋 'APPOINTMENT AGENT: Sample appointment: {...}'")
    print("📝 'APPOINTMENT AGENT: Appointment 1: ID=..., Status=..., StartTime=...'")
    print()
    print("❌ IF YOU SEE:")
    print("- 'No appointments returned from GHL' → API/config issue")
    print("- Exception messages → Code/dependency issue")
    print("- No APPOINTMENT AGENT logs → Agent not being called")
    print("=" * 60)
    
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
            print("\n✅ Request sent successfully!")
            print("📋 Check Railway logs for the detailed APPOINTMENT AGENT debugging")
            print("📱 Check your phone for SMS")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_appointment_agent_debug()
    
    print("\n" + "=" * 60)
    print("🔍 DIAGNOSIS BASED ON LOGS:")
    print("1. If Appointment Agent logs show 5 appointments → Filter issue")
    print("2. If Appointment Agent logs show 0 appointments → GHL API issue")
    print("3. If no Appointment Agent logs → Agent chain issue")
    print("4. If exceptions → Configuration/dependency issue")
    print("=" * 60)

#!/usr/bin/env python3
"""
Quick debug script to check if our metadata fix worked
"""

import requests
import json
import time

def check_recent_logs():
    """
    Since we can't access railway logs directly, let's try a different approach.
    We'll make a request to see if there are any debug endpoints or recent activity indicators.
    """
    
    base_url = "https://voice-agent-platform-production.up.railway.app"
    
    print("🔍 Checking if our metadata fix worked...")
    print("📊 Looking for signs that call notes are being processed...")
    
    # Check if there's any health or status endpoint
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            print(f"✅ Server is healthy: {response.json()}")
        else:
            print(f"⚠️ Health check returned: {response.status_code}")
    except Exception as e:
        print(f"❌ Health check failed: {e}")
    
    # Check if there are any recent webhook processing indicators
    try:
        # Try to see if there's a webhooks status endpoint
        response = requests.get(f"{base_url}/webhooks/status", timeout=10)
        if response.status_code == 200:
            print(f"📈 Webhook status: {response.json()}")
    except Exception as e:
        print(f"ℹ️ No webhook status endpoint available")
    
    # The real test: Did our call notes get created?
    print("\n🎯 KEY INDICATORS TO LOOK FOR:")
    print("✅ If the fix worked, we should see:")
    print("   - Call notes added to GHL contact MwsTWCWiZbrDfS2QPPBt")
    print("   - SMS sent successfully to the customer")
    print("   - No more 'Missing customer_id or contact_id' errors")
    print("   - Metadata call_id preserved through agent flow")
    
    print("\n📱 Expected SMS should contain:")
    print("   - Thank you message for calling TN Standard")
    print("   - Confirmation of the appointment scheduled")
    print("   - Date/time details: September 18th at 2:00 PM")
    
    print("\n📝 Expected GHL Note should contain:")
    print("   - CALL RECORD header with timestamp")
    print("   - FLOWBOTS ANALYSIS section")
    print("   - FLOWBOTS SUMMARY section")  
    print("   - FULL TRANSCRIPT section")
    print("   - Call ID and customer details")
    
    print("\n💡 To verify the fix worked:")
    print("   1. Check GHL contact MwsTWCWiZbrDfS2QPPBt for new call notes")
    print("   2. Check if SMS was sent to +12025400350")
    print("   3. Look at server logs for metadata preservation messages")

if __name__ == "__main__":
    check_recent_logs()
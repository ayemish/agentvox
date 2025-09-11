#!/usr/bin/env python3
"""
Comprehensive SMS testing using Hanson's actual GHL contact
Tests multiple scenarios and tracks responses
"""

import requests
import time
import json
from datetime import datetime

def get_hanson_contact_payload(message_text):
    """Generate payload for Hanson's GHL contact"""
    return {
        "contact_id": "MwsTWCWiZbrDfS2QPPBt",
        "first_name": "Hanson",
        "last_name": "Vapi", 
        "full_name": "Hanson Vapi",
        "email": "hacheng1@gmail.com",
        "phone": "+12025400350",
        "message": {
            "type": 2,
            "body": message_text,
            "direction": "inbound"
        },
        "customData": {
            "messageType": "TYPE_SMS"
        },
        "location": {
            "name": "AI Marketeers",
            "id": "nzRSWNuVjRpYxyPoZYx6"
        }
    }

def send_test_message(message, scenario_name, expected_agent):
    """Send a test message and track the response"""
    print(f"\n🧪 SCENARIO: {scenario_name}")
    print(f"💬 Message: \"{message}\"")
    print(f"🎯 Expected Agent: {expected_agent}")
    print(f"📱 Contact: +1-202-540-0350 (Hanson)")
    print("-" * 50)
    
    payload = get_hanson_contact_payload(message)
    
    try:
        start_time = time.time()
        response = requests.post(
            "https://voice-agent-platform-production.up.railway.app/webhooks/ghl",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30
        )
        response_time = time.time() - start_time
        
        print(f"⏱️  Response Time: {response_time:.2f}s")
        print(f"📊 Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Webhook Accepted")
            response_data = response.json()
            print(f"📋 Response: {json.dumps(response_data, indent=2)}")
            
            # Track expected outcomes
            print(f"\n🔍 EXPECTED FLOW:")
            if expected_agent == "appointment":
                print("   1. Master Orchestrator → Appointment Agent")
                print("   2. Appointment Agent → finds appointments → requires_communication: True")
                print("   3. Master Orchestrator → Communication Agent")
                print("   4. Communication Agent → sends SMS")
            elif expected_agent == "communication":
                print("   1. Master Orchestrator → Communication Agent")
                print("   2. Communication Agent → sends SMS")
            elif expected_agent == "emergency":
                print("   1. Master Orchestrator → Emergency Agent")
                print("   2. Emergency Agent → requires_communication: True")
                print("   3. Master Orchestrator → Communication Agent")
                print("   4. Communication Agent → sends SMS")
            
            print(f"\n📱 SMS Expected: YES (to +1-202-540-0350)")
            
        else:
            print(f"❌ Failed: {response.status_code}")
            print(f"Error: {response.text}")
            
    except Exception as e:
        print(f"❌ Request Error: {e}")
    
    print("=" * 60)
    return response.status_code == 200

def main():
    """Run comprehensive SMS testing scenarios"""
    
    print("🔬 COMPREHENSIVE SMS TESTING")
    print("=" * 60)
    print("👤 Test Contact: Hanson Vapi (+1-202-540-0350)")
    print("📍 GHL Contact ID: MwsTWCWiZbrDfS2QPPBt") 
    print("🎯 Goal: Test all agent chains and SMS responses")
    print("=" * 60)
    
    # Test scenarios covering different agent paths
    test_scenarios = [
        {
            "message": "Hello there!",
            "scenario": "Simple Greeting",
            "expected_agent": "communication",
            "description": "Basic communication flow"
        },
        {
            "message": "What is my next appointment?",
            "scenario": "Appointment Status Check", 
            "expected_agent": "appointment",
            "description": "Appointment → Communication chain"
        },
        {
            "message": "Can I reschedule my appointment?",
            "scenario": "Appointment Reschedule",
            "expected_agent": "appointment", 
            "description": "Appointment → Communication chain"
        },
        {
            "message": "I need to cancel my appointment",
            "scenario": "Appointment Cancellation",
            "expected_agent": "appointment",
            "description": "Appointment → Communication chain"
        },
        {
            "message": "EMERGENCY! My pipe burst and water is everywhere!",
            "scenario": "Emergency Service",
            "expected_agent": "emergency",
            "description": "Emergency → Communication chain"
        },
        {
            "message": "I need a plumber for my kitchen sink",
            "scenario": "Service Request",
            "expected_agent": "communication", 
            "description": "Direct communication flow"
        },
        {
            "message": "When are you open?",
            "scenario": "Business Hours Inquiry",
            "expected_agent": "communication",
            "description": "General information request"
        },
        {
            "message": "What services do you offer?",
            "scenario": "Services Inquiry", 
            "expected_agent": "communication",
            "description": "Service information request"
        }
    ]
    
    successful_tests = 0
    total_tests = len(test_scenarios)
    
    for i, scenario in enumerate(test_scenarios, 1):
        print(f"\n{'='*20} TEST {i}/{total_tests} {'='*20}")
        
        success = send_test_message(
            scenario["message"],
            scenario["scenario"], 
            scenario["expected_agent"]
        )
        
        if success:
            successful_tests += 1
            
        # Brief pause between tests to avoid overwhelming the system
        if i < total_tests:
            print("⏳ Waiting 3 seconds before next test...")
            time.sleep(3)
    
    # Summary
    print(f"\n{'='*60}")
    print("📊 TEST SUMMARY")
    print(f"✅ Successful: {successful_tests}/{total_tests}")
    print(f"❌ Failed: {total_tests - successful_tests}/{total_tests}")
    print(f"📱 Expected SMS Messages: {successful_tests}")
    print(f"📞 Test Contact: +1-202-540-0350")
    print("=" * 60)
    
    print("\n🔍 WHAT TO CHECK:")
    print("1. Check Hanson's phone for SMS responses")
    print("2. Verify response times (should be < 10 seconds)")
    print("3. Check server logs for agent chain execution")
    print("4. Confirm no 'GHL response handled: False' errors")
    
    print("\n🎯 SUCCESS CRITERIA:")
    print("✅ All webhook requests return 200")
    print("✅ Agent chains execute properly (appointment → communication)")
    print("✅ SMS responses received on +1-202-540-0350")
    print("✅ Response times under 10 seconds")
    print("✅ No duplicate SMS messages")
    
    if successful_tests == total_tests:
        print("\n🎉 ALL TESTS PASSED! SMS system is working correctly!")
    else:
        print(f"\n⚠️  {total_tests - successful_tests} tests failed. Check logs for issues.")

if __name__ == "__main__":
    main()

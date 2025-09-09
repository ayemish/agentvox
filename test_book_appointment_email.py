#!/usr/bin/env python3
"""
Test book_appointment function with email requirement
"""

import asyncio
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_book_appointment_scenarios():
    """Test book_appointment with various scenarios"""
    
    print("🧪 Testing book_appointment with Email Requirement")
    print("=" * 60)
    
    from src.api.webhooks.vapi_webhooks import vapi_function_call
    from fastapi import Request
    from unittest.mock import AsyncMock
    
    test_scenarios = [
        {
            "name": "Complete booking with email",
            "arguments": {
                "contact_id": "ghl_contact_12345",
                "date": "2023-10-05", 
                "time": "10:00",
                "email": "customer@example.com",
                "service": "Kitchen sink repair",
                "address": "123 Main St, Nashville TN"
            },
            "should_succeed": True
        },
        {
            "name": "Missing email (should fail)",
            "arguments": {
                "contact_id": "ghl_contact_12345",
                "date": "2023-10-05",
                "time": "10:00", 
                "service": "Toilet repair",
                "address": "456 Oak Ave, Nashville TN"
            },
            "should_succeed": False,
            "expected_error": "Customer email is required"
        },
        {
            "name": "Missing contact_id (should fail)",
            "arguments": {
                "date": "2023-10-05",
                "time": "14:00",
                "email": "jane@example.com",
                "service": "Water heater check",
                "address": "789 Pine St, Nashville TN"
            },
            "should_succeed": False,
            "expected_error": "Contact ID is required"
        },
        {
            "name": "Missing address (should fail)",
            "arguments": {
                "contact_id": "ghl_contact_67890", 
                "date": "2023-10-06",
                "time": "09:00",
                "email": "bob@example.com",
                "service": "Pipe replacement"
            },
            "should_succeed": False,
            "expected_error": "Service address is required"
        }
    ]
    
    results = []
    
    for scenario in test_scenarios:
        print(f"\n📋 Test: {scenario['name']}")
        print("-" * 40)
        
        # Create payload
        payload = {
            "message": {
                "type": "tool-calls",
                "toolCalls": [{
                    "id": "call_test_booking",
                    "type": "function", 
                    "function": {
                        "name": "book_appointment",
                        "arguments": scenario["arguments"]
                    }
                }]
            },
            "call": {"id": "test-booking-call"}
        }
        
        print(f"📝 Arguments: {json.dumps(scenario['arguments'], indent=2)}")
        
        try:
            mock_request = AsyncMock(spec=Request)
            mock_request.json = AsyncMock(return_value=payload)
            
            result = await vapi_function_call(mock_request)
            print(f"📤 Response: {json.dumps(result, indent=2)}")
            
            # Validate result
            if scenario["should_succeed"]:
                if "appointment_id" in result and "calendar invite" in result.get("message", "").lower():
                    print("✅ SUCCESS: Appointment booked with email confirmation")
                    results.append(True)
                else:
                    print("❌ FAILED: Expected successful booking with email")
                    results.append(False)
            else:
                # Should fail with specific error
                if "error" in result and scenario["expected_error"] in result["error"]:
                    print(f"✅ SUCCESS: Correctly rejected - {result['error']}")
                    results.append(True)
                else:
                    print(f"❌ FAILED: Expected error containing '{scenario['expected_error']}'")
                    results.append(False)
                    
        except Exception as e:
            print(f"❌ EXCEPTION: {e}")
            results.append(False)
    
    # Summary
    print(f"\n📊 Test Summary")
    print("=" * 30)
    
    passed = sum(results)
    total = len(results)
    
    for i, (scenario, success) in enumerate(zip(test_scenarios, results)):
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {scenario['name']}")
    
    print(f"\n🎯 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 book_appointment email validation working perfectly!")
        print("✅ Assistant will now require customer email for bookings")
        print("✅ Calendar invites will be sent to customer email")
    else:
        print("⚠️  Some validation tests failed")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(test_book_appointment_scenarios())
    sys.exit(0 if success else 1)
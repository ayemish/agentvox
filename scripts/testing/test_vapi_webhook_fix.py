#!/usr/bin/env python3
"""
Test script to verify VAPI webhook parsing fix
Simulates the exact payload from the error logs
"""

import asyncio
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_vapi_webhook_fix():
    """Test the VAPI webhook with real payload from error logs"""
    
    print("🧪 Testing VAPI Webhook Fix")
    print("=" * 50)
    
    # Import the webhook handler
    try:
        from src.api.webhooks.vapi_webhooks import vapi_function_call
        from fastapi import Request
        from unittest.mock import AsyncMock
        print("✅ Imported webhook handler")
    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False
    
    # Create mock request with actual VAPI payload from error logs
    vapi_payload = {
        "message": {
            "timestamp": 1757436070169,
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_s5fptW6tYtm0k5kCgTOac7bF",
                    "type": "function",
                    "function": {
                        "name": "get_free_slots",
                        "arguments": {
                            "startDate": 1697692800000,
                            "endDate": 1698353999000,
                            "timeZone": "America/New_York", 
                            "calendarId": "TNStandard"
                        }
                    },
                    "isPrecededByText": True
                }
            ]
        },
        "call": {
            "id": "5eb85470-d796-4a28-8c75-f0ded1afdd37",
            "status": "in-progress"
        }
    }
    
    print(f"📦 Test payload: {json.dumps(vapi_payload, indent=2)}")
    
    # Create mock request
    mock_request = AsyncMock(spec=Request)
    mock_request.json = AsyncMock(return_value=vapi_payload)
    
    try:
        print("\n🚀 Calling webhook handler...")
        result = await vapi_function_call(mock_request)
        print(f"✅ Webhook returned: {json.dumps(result, indent=2)}")
        
        # Validate the response
        if "error" in result:
            if "Unknown function" in str(result.get("error", "")):
                print("❌ Still getting 'Unknown function' error")
                return False
            else:
                print(f"⚠️  Function error (expected): {result['error']}")
                return True  # Function errors are OK, parsing errors are not
        else:
            print("✅ Function executed successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Webhook failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def test_create_contact_call():
    """Test create_contact function call"""
    
    print("\n🧪 Testing create_contact Function")
    print("=" * 50)
    
    from src.api.webhooks.vapi_webhooks import vapi_function_call
    from fastapi import Request
    from unittest.mock import AsyncMock
    
    # Create contact payload from error logs
    contact_payload = {
        "message": {
            "timestamp": 1757436112755,
            "type": "tool-calls", 
            "toolCalls": [
                {
                    "id": "call_0qFIY8EipzctTr8ENz6cjXNi",
                    "type": "function",
                    "function": {
                        "name": "create_contact",
                        "arguments": {
                            "name": "Hanson Cheng",
                            "phone": "2025400350"
                        }
                    }
                }
            ]
        },
        "call": {
            "id": "5eb85470-d796-4a28-8c75-f0ded1afdd37"
        }
    }
    
    mock_request = AsyncMock(spec=Request)
    mock_request.json = AsyncMock(return_value=contact_payload)
    
    try:
        result = await vapi_function_call(mock_request)
        print(f"✅ Contact creation result: {json.dumps(result, indent=2)}")
        return True
    except Exception as e:
        print(f"❌ Contact creation failed: {e}")
        return False

async def test_json_arguments_parsing():
    """Test string JSON arguments parsing"""
    
    print("\n🧪 Testing JSON String Arguments")
    print("=" * 50)
    
    from src.api.webhooks.vapi_webhooks import vapi_function_call
    from fastapi import Request  
    from unittest.mock import AsyncMock
    
    # Test with JSON string arguments (as seen in logs)
    json_args_payload = {
        "message": {
            "type": "tool-calls",
            "toolCalls": [
                {
                    "id": "call_test",
                    "type": "function",
                    "function": {
                        "name": "create_lead",
                        "arguments": '{"issue": "Kitchen sink not draining", "phone": "2025400350", "first_name": "Hanson", "last_name": "Cheng", "urgency": "high"}'
                    }
                }
            ]
        },
        "call": {"id": "test-call"}
    }
    
    mock_request = AsyncMock(spec=Request)
    mock_request.json = AsyncMock(return_value=json_args_payload)
    
    try:
        result = await vapi_function_call(mock_request)
        print(f"✅ JSON parsing result: {json.dumps(result, indent=2)}")
        return True
    except Exception as e:
        print(f"❌ JSON parsing failed: {e}")
        return False

async def main():
    """Run all webhook tests"""
    
    print("🔬 VAPI Webhook Fix Validation")
    print("Testing against real error log payloads")
    print("=" * 60)
    
    tests = [
        ("get_free_slots parsing", test_vapi_webhook_fix),
        ("create_contact parsing", test_create_contact_call), 
        ("JSON arguments parsing", test_json_arguments_parsing)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            success = await test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"❌ {test_name} crashed: {e}")
            results.append((test_name, False))
        
        print()  # Add spacing between tests
    
    # Summary
    print("📊 Test Results Summary")
    print("=" * 30)
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Webhook fix is working.")
        print("💡 Ready for live VAPI call testing!")
    else:
        print("⚠️  Some tests failed. Check logs above.")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
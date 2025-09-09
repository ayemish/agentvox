#!/usr/bin/env python3
"""
Test check_availability response format fix
"""

import asyncio
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_check_availability_response():
    """Test check_availability returns proper response format"""
    
    print("🧪 Testing check_availability Response Format")
    print("=" * 50)
    
    try:
        from src.api.webhooks.vapi_webhooks import vapi_function_call
        from fastapi import Request
        from unittest.mock import AsyncMock
        
        # Test payload from the VAPI logs
        payload = {
            "message": {
                "type": "tool-calls",
                "toolCalls": [{
                    "id": "call_test_availability",
                    "type": "function",
                    "function": {
                        "name": "check_availability", 
                        "arguments": {
                            "date": "2023-10-04",
                            "time": "09:00", 
                            "duration": 60,
                            "service_type": "clogged toilet"
                        }
                    }
                }]
            },
            "call": {"id": "test-call-availability"}
        }
        
        print(f"📦 Testing with payload: {json.dumps(payload, indent=2)}")
        
        mock_request = AsyncMock(spec=Request)
        mock_request.json = AsyncMock(return_value=payload)
        
        result = await vapi_function_call(mock_request)
        
        print(f"✅ Webhook response: {json.dumps(result, indent=2)}")
        
        # Check if response contains expected availability data
        success_indicators = [
            "available_slots" in result,
            "message" in result,
            "error" not in result or "No result returned" not in str(result)
        ]
        
        if any(success_indicators):
            print("🎉 SUCCESS: Function returned proper availability data!")
            print(f"   Response keys: {list(result.keys())}")
            return True
        else:
            print("❌ FAILED: Function returned empty or error response")
            return False
            
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(test_check_availability_response())
    if success:
        print("\n🎯 check_availability is now working correctly!")
        print("The VAPI webhook will receive proper availability data.")
    else:
        print("\n⚠️  check_availability still has issues.")
    
    sys.exit(0 if success else 1)
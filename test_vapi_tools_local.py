#!/usr/bin/env python3
"""
Local VAPI Tools Testing Script
Tests all VAPI functions locally without needing Railway deployment
"""

import asyncio
import json
import sys
import os
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_vapi_functions():
    """Test all VAPI functions locally"""
    
    print("🧪 Testing VAPI Functions Locally")
    print("=" * 50)
    
    try:
        from src.services.vapi.fast_function_handlers import FastVAPIFunctionHandler
        handler = FastVAPIFunctionHandler()
        print("✅ Handler initialized")
    except Exception as e:
        print(f"❌ Failed to initialize handler: {e}")
        return False
    
    # Test data
    test_call_id = "test_call_123"
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    
    tests = [
        {
            "name": "get_contact_info",
            "function": handler.handle_get_contact_info_fast,
            "args": {"phone": "2025400350"},
            "description": "Search for existing contact"
        },
        {
            "name": "create_lead", 
            "function": handler.handle_create_lead_fast,
            "args": {
                "first_name": "Test",
                "last_name": "Customer", 
                "phone": "2025400350",
                "email": "test@example.com",
                "issue": "Kitchen faucet leak",
                "urgency": "normal"
            },
            "description": "Create new lead"
        },
        {
            "name": "get_free_slots",
            "function": handler.handle_get_free_slots_fast,
            "args": {"date": tomorrow},
            "description": "Get available calendar slots"
        },
        {
            "name": "book_appointment",
            "function": handler.handle_book_appointment_fast,
            "args": {
                "contact_id": "test_contact_123",
                "date": tomorrow,
                "time": "2:00 PM",
                "service": "Kitchen faucet repair",
                "address": "123 Test St, Knoxville, TN",
                "email": "test@example.com"
            },
            "description": "Book appointment"
        }
    ]
    
    results = []
    
    for test in tests:
        print(f"\n🔍 Testing: {test['description']}")
        print("-" * 30)
        
        try:
            result = await test['function'](test['args'], test_call_id)
            
            print(f"📦 Function: {test['name']}")
            print(f"📝 Arguments: {json.dumps(test['args'], indent=2)}")
            print(f"✅ Response: {json.dumps(result, indent=2)}")
            
            success = result.get("success", False)
            results.append({"test": test['name'], "success": success, "result": result})
            
            if success:
                print(f"✅ {test['name']}: PASSED")
            else:
                print(f"❌ {test['name']}: FAILED - {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"❌ {test['name']}: CRASHED - {e}")
            results.append({"test": test['name'], "success": False, "error": str(e)})
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 30)
    passed = sum(1 for r in results if r.get("success", False))
    total = len(results)
    
    for result in results:
        status = "✅ PASS" if result.get("success", False) else "❌ FAIL"
        print(f"{status} - {result['test']}")
    
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(test_vapi_functions())
    sys.exit(0 if success else 1)

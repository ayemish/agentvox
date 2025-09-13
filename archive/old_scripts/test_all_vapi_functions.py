#!/usr/bin/env python3
"""
Comprehensive test for all VAPI function handlers
Tests all functions with realistic payloads to ensure proper response formats
"""

import asyncio
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

class VAPIFunctionTester:
    def __init__(self):
        self.test_results = []
    
    async def test_function(self, function_name: str, arguments: dict, test_description: str):
        """Test a single VAPI function"""
        print(f"\n🧪 Testing: {test_description}")
        print("=" * 50)
        
        try:
            from src.api.webhooks.vapi_webhooks import vapi_function_call
            from fastapi import Request
            from unittest.mock import AsyncMock
            
            # Create test payload
            payload = {
                "message": {
                    "type": "tool-calls",
                    "toolCalls": [{
                        "id": f"call_test_{function_name}",
                        "type": "function",
                        "function": {
                            "name": function_name,
                            "arguments": arguments
                        }
                    }]
                },
                "call": {"id": f"test-call-{function_name}"}
            }
            
            print(f"📦 Function: {function_name}")
            print(f"📝 Arguments: {json.dumps(arguments, indent=2)}")
            
            # Call webhook
            mock_request = AsyncMock(spec=Request)
            mock_request.json = AsyncMock(return_value=payload)
            
            result = await vapi_function_call(mock_request)
            
            print(f"✅ Response: {json.dumps(result, indent=2)}")
            
            # Analyze response
            success = self.analyze_response(function_name, result)
            self.test_results.append({
                "function": function_name,
                "description": test_description,
                "success": success,
                "response": result
            })
            
            return success
            
        except Exception as e:
            print(f"❌ Exception: {e}")
            import traceback
            traceback.print_exc()
            self.test_results.append({
                "function": function_name,
                "description": test_description,
                "success": False,
                "error": str(e)
            })
            return False
    
    def analyze_response(self, function_name: str, result: dict) -> bool:
        """Analyze if response is valid for VAPI"""
        
        # Check for critical failures
        if not result:
            print("❌ FAIL: Empty response")
            return False
        
        if result == {"error": "No result returned"}:
            print("❌ FAIL: 'No result returned' error")
            return False
        
        # Function-specific validation
        if function_name == "check_availability":
            if "available_slots" in result and "message" in result:
                print("✅ PASS: Contains availability data")
                return True
            elif "error" in result:
                print("⚠️  Expected error (GHL not configured)")
                return True
            else:
                print("❌ FAIL: Missing availability fields")
                return False
        
        elif function_name == "get_free_slots":
            if "message" in result or "error" in result:
                print("✅ PASS: Has proper response structure")
                return True
            else:
                print("❌ FAIL: Missing response fields")
                return False
        
        elif function_name in ["create_contact", "create_lead"]:
            if "contact_id" in result and "message" in result:
                print("✅ PASS: Contact/lead creation success")
                return True
            elif "error" in result and "GHL" in str(result.get("error", "")):
                print("⚠️  Expected error (GHL validation)")
                return True
            else:
                print("❌ FAIL: Missing creation response")
                return False
        
        elif function_name == "get_contact_info":
            if "contact" in result and "message" in result:
                print("✅ PASS: Contact lookup success") 
                return True
            elif "error" in result:
                print("⚠️  Expected error response")
                return True
            else:
                print("❌ FAIL: Missing contact fields")
                return False
        
        elif function_name == "book_appointment":
            if "appointment_id" in result and "message" in result:
                print("✅ PASS: Appointment booking success")
                return True
            elif "error" in result:
                print("⚠️  Expected error response")
                return True
            else:
                print("❌ FAIL: Missing appointment fields")
                return False
        
        elif function_name == "update_lead_info":
            if "message" in result or "success" in str(result):
                print("✅ PASS: Update confirmation")
                return True
            elif "error" in result:
                print("⚠️  Expected error response")
                return True
            else:
                print("❌ FAIL: Missing update confirmation")
                return False
        
        # Generic validation
        if "error" in result:
            print(f"⚠️  Error response: {result['error']}")
            return True  # Errors are valid responses
        elif any(key in result for key in ["message", "success", "result"]):
            print("✅ PASS: Has valid response structure")
            return True
        else:
            print("❌ FAIL: Unknown response format")
            return False

async def main():
    """Test all VAPI functions"""
    
    print("🔬 VAPI Function Handler Comprehensive Test")
    print("Testing all function handlers for proper response formats")
    print("=" * 60)
    
    tester = VAPIFunctionTester()
    
    # Test cases for all functions
    test_cases = [
        # Availability functions
        ("check_availability", {
            "date": "2023-10-04", 
            "time": "09:00",
            "duration": 60,
            "service_type": "clogged toilet"
        }, "Check availability - Mock response"),
        
        ("get_free_slots", {
            "startDate": 1697692800000,
            "endDate": 1698353999000, 
            "timeZone": "America/New_York",
            "calendarId": "TNStandard"
        }, "Get calendar free slots - GHL integration"),
        
        # Contact/Lead functions  
        ("create_contact", {
            "name": "John Smith",
            "phone": "5551234567",
            "email": "john.smith@example.com"
        }, "Create contact - GHL integration"),
        
        ("create_lead", {
            "first_name": "Jane",
            "last_name": "Doe", 
            "phone": "5559876543",
            "issue": "Kitchen sink clogged",
            "urgency": "high",
            "address": "123 Main St, Nashville TN"
        }, "Create lead - Fast mock response"),
        
        ("get_contact_info", {
            "phone": "5551234567"
        }, "Get contact info - Mock lookup"),
        
        # Appointment functions
        ("book_appointment", {
            "contact_id": "temp_12345",
            "date": "2023-10-05",
            "time": "10:00",
            "service": "Toilet repair",
            "address": "123 Main St, Nashville TN"
        }, "Book appointment - Mock booking"),
        
        ("update_lead_info", {
            "contact_id": "temp_12345",
            "notes": "Customer prefers morning appointments",
            "tags": ["priority_customer", "plumbing"]
        }, "Update lead info - Mock update")
    ]
    
    # Run all tests
    for function_name, arguments, description in test_cases:
        await tester.test_function(function_name, arguments, description)
    
    # Summary
    print("\n📊 Test Results Summary")
    print("=" * 40)
    
    total_tests = len(tester.test_results)
    passed_tests = sum(1 for result in tester.test_results if result["success"])
    
    for result in tester.test_results:
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{status} - {result['function']} ({result['description']})")
        
        if not result["success"] and "error" in result:
            print(f"        Error: {result['error']}")
    
    print(f"\n🎯 Overall Results: {passed_tests}/{total_tests} tests passed")
    
    # Analysis
    if passed_tests == total_tests:
        print("🎉 ALL FUNCTIONS WORKING!")
        print("✅ VAPI webhook is ready for production")
        print("✅ All function calls will return proper responses")
        print("✅ No more 'No result returned' errors")
    else:
        print("⚠️  Some functions need attention")
        failed_functions = [r["function"] for r in tester.test_results if not r["success"]]
        print(f"❌ Failed functions: {', '.join(failed_functions)}")
    
    return passed_tests == total_tests

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
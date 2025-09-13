#!/usr/bin/env python3
"""
Live VAPI Tools Testing Script
Tests all VAPI functions via live Railway endpoints
"""

import requests
import json
import time
from datetime import datetime, timedelta

class VAPILiveTester:
    def __init__(self, base_url="https://voice-agent-platform-production.up.railway.app"):
        self.base_url = base_url
        self.endpoint = f"{base_url}/webhooks/vapi/function-call"
    
    def test_function(self, function_name, arguments, description):
        """Test a single VAPI function via live endpoint"""
        print(f"\n🔍 Testing: {description}")
        print("-" * 40)
        
        payload = {
            "message": {
                "toolCallList": [{
                    "id": f"test_{function_name}_{int(time.time())}",
                    "name": function_name,
                    "arguments": arguments
                }]
            },
            "call": {"id": f"test_call_{function_name}"}
        }
        
        try:
            print(f"📦 Function: {function_name}")
            print(f"📝 Arguments: {json.dumps(arguments, indent=2)}")
            print(f"🌐 Endpoint: {self.endpoint}")
            
            response = requests.post(
                self.endpoint,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30
            )
            
            print(f"🔄 HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Response: {json.dumps(result, indent=2)}")
                
                # Check if the function succeeded
                results = result.get("results", [])
                if results and not results[0].get("error"):
                    print(f"✅ {function_name}: PASSED")
                    return True
                else:
                    error = results[0].get("error", "Unknown error") if results else "No results"
                    print(f"❌ {function_name}: FAILED - {error}")
                    return False
            else:
                print(f"❌ {function_name}: HTTP Error {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ {function_name}: CRASHED - {e}")
            return False
    
    def run_all_tests(self):
        """Run all VAPI function tests"""
        print("🧪 Live VAPI Tools Testing")
        print("=" * 50)
        
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        tests = [
            {
                "function": "get_contact_info",
                "args": {"phone": "2025400350"},
                "description": "Search for existing contact by phone"
            },
            {
                "function": "create_lead",
                "args": {
                    "first_name": "Test",
                    "last_name": "Customer",
                    "phone": "5551234567",
                    "email": "test@example.com", 
                    "issue": "Kitchen sink leak test",
                    "urgency": "normal"
                },
                "description": "Create new test lead"
            },
            {
                "function": "get_free_slots",
                "args": {"date": tomorrow},
                "description": "Get available calendar slots"
            },
            {
                "function": "book_appointment",
                "args": {
                    "contact_id": "test_contact_123",
                    "date": tomorrow,
                    "time": "2:00 PM",
                    "service": "Kitchen faucet test repair",
                    "address": "123 Test Street, Knoxville, TN 37919",
                    "email": "test@example.com"
                },
                "description": "Book test appointment"
            }
        ]
        
        results = []
        
        for test in tests:
            success = self.test_function(
                test["function"], 
                test["args"], 
                test["description"]
            )
            results.append({"test": test["function"], "success": success})
            
            # Small delay between tests
            time.sleep(2)
        
        # Summary
        print("\n📊 Live Test Results Summary")
        print("=" * 35)
        passed = sum(1 for r in results if r["success"])
        total = len(results)
        
        for result in results:
            status = "✅ PASS" if result["success"] else "❌ FAIL" 
            print(f"{status} - {result['test']}")
        
        print(f"\n🎯 Overall: {passed}/{total} tests passed")
        
        if passed == total:
            print("🎉 All live tests passed! Your VAPI tools are working correctly.")
        else:
            print("⚠️  Some tests failed. Check the output above for details.")
        
        return passed == total

if __name__ == "__main__":
    tester = VAPILiveTester()
    success = tester.run_all_tests()

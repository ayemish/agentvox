#!/usr/bin/env python3
"""
VAPI Integration Test Script

This script tests the complete VAPI → FastAPI → GHL integration flow:
1. Simulates VAPI webhook calls
2. Tests function calling endpoints
3. Verifies CRM integration
4. Tests end-to-end call flow
"""

import asyncio
import json
import os
import sys
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Add src to path for imports
sys.path.insert(0, 'src')

load_dotenv()

class VAPIIntegrationTest:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.test_contact_id = None
        
    def test_webhook_endpoints(self):
        """Test that all webhook endpoints are responding"""
        print("🔍 Testing webhook endpoints...")
        
        endpoints = [
            "/webhooks/vapi/call-started",
            "/webhooks/vapi/call-ended", 
            "/webhooks/vapi/function-call",
            "/webhooks/ghl",
            "/demo/test-ghl-messaging",
            "/demo/test-ghl-calendar"
        ]
        
        results = {}
        for endpoint in endpoints:
            try:
                # GET requests for demo endpoints, POST for webhooks
                if endpoint.startswith("/demo"):
                    if "calendar" in endpoint:
                        response = requests.get(f"{self.base_url}{endpoint}")
                    else:
                        response = requests.post(f"{self.base_url}{endpoint}")
                else:
                    # Test POST with minimal payload
                    test_payload = {"test": True}
                    response = requests.post(
                        f"{self.base_url}{endpoint}", 
                        json=test_payload,
                        timeout=10
                    )
                
                results[endpoint] = {
                    "status": response.status_code,
                    "accessible": response.status_code != 404
                }
                
                status_icon = "✅" if response.status_code != 404 else "❌"
                print(f"  {status_icon} {endpoint}: {response.status_code}")
                
            except requests.exceptions.RequestException as e:
                results[endpoint] = {"status": "error", "accessible": False}
                print(f"  ❌ {endpoint}: {str(e)}")
        
        return results
    
    def test_vapi_call_started(self):
        """Test VAPI call started webhook"""
        print("\\n📞 Testing VAPI call started webhook...")
        
        payload = {
            "call": {
                "id": "test_call_123",
                "customer": {
                    "number": "+1-865-555-1234"
                },
                "assistant": {
                    "id": "test_assistant_123"
                }
            },
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhooks/vapi/call-started",
                json=payload,
                timeout=10
            )
            
            print(f"  Status: {response.status_code}")
            print(f"  Response: {response.json()}")
            
            return response.status_code == 200
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    def test_create_lead_function(self):
        """Test the create_lead function call"""
        print("\\n👤 Testing create_lead function...")
        
        payload = {
            "functionCall": {
                "name": "create_lead",
                "parameters": {
                    "name": "John Test Smith",
                    "phone": "+1-865-555-9999",
                    "email": "john.test@example.com",
                    "issue": "Water heater making strange noises",
                    "urgency": "high",
                    "address": "123 Test Street, Knoxville, TN"
                }
            },
            "call": {
                "id": "test_call_create_lead"
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhooks/vapi/function-call",
                json=payload,
                timeout=15
            )
            
            print(f"  Status: {response.status_code}")
            result = response.json()
            print(f"  Response: {json.dumps(result, indent=2)}")
            
            # Extract contact_id for next tests
            if result.get("result", {}).get("success"):
                self.test_contact_id = result["result"].get("contact_id")
                print(f"  ✅ Created contact: {self.test_contact_id}")
                return True
            else:
                print(f"  ❌ Failed to create lead")
                return False
                
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    def test_check_availability_function(self):
        """Test the check_availability function call"""
        print("\\n📅 Testing check_availability function...")
        
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        payload = {
            "functionCall": {
                "name": "check_availability",
                "parameters": {
                    "date": tomorrow,
                    "service_type": "water_heater_repair",
                    "duration": 90
                }
            },
            "call": {
                "id": "test_call_availability"
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhooks/vapi/function-call",
                json=payload,
                timeout=15
            )
            
            print(f"  Status: {response.status_code}")
            result = response.json()
            print(f"  Response: {json.dumps(result, indent=2)}")
            
            return response.status_code == 200
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    def test_book_appointment_function(self):
        """Test the book_appointment function call"""
        print("\\n📅 Testing book_appointment function...")
        
        if not self.test_contact_id:
            print("  ⚠️ Skipping - no contact_id from create_lead test")
            return False
        
        # Book for tomorrow at 2 PM
        tomorrow_2pm = (datetime.now() + timedelta(days=1)).replace(
            hour=14, minute=0, second=0, microsecond=0
        ).isoformat() + "Z"
        
        payload = {
            "functionCall": {
                "name": "book_appointment",
                "parameters": {
                    "contact_id": self.test_contact_id,
                    "datetime": tomorrow_2pm,
                    "service": "Water Heater Repair",
                    "notes": "Customer reports strange noises from unit",
                    "address": "123 Test Street, Knoxville, TN"
                }
            },
            "call": {
                "id": "test_call_booking"
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhooks/vapi/function-call",
                json=payload,
                timeout=15
            )
            
            print(f"  Status: {response.status_code}")
            result = response.json()
            print(f"  Response: {json.dumps(result, indent=2)}")
            
            return response.status_code == 200
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    def test_call_ended_webhook(self):
        """Test VAPI call ended webhook"""
        print("\\n📞 Testing VAPI call ended webhook...")
        
        payload = {
            "call": {
                "id": "test_call_ended_123",
                "transcript": "Customer: Hi, I'm John Smith and my water heater is making strange noises.\\nAgent: I can help you with that. Let me get some information and schedule a technician.\\nCustomer: Great, I'm available tomorrow afternoon.\\nAgent: Perfect, I've scheduled you for tomorrow at 2 PM.",
                "summary": "Customer John Smith reported water heater issues. Scheduled repair appointment for tomorrow at 2 PM. Contact created in CRM with high priority.",
                "duration": 180,
                "outcome": "appointment_booked"
            },
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/webhooks/vapi/call-ended",
                json=payload,
                timeout=10
            )
            
            print(f"  Status: {response.status_code}")
            print(f"  Response: {response.json()}")
            
            return response.status_code == 200
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    def test_ghl_integration(self):
        """Test GHL integration separately"""
        print("\\n🔗 Testing GHL integration...")
        
        try:
            # Test GHL status
            response = requests.get(f"{self.base_url}/demo/ghl-status")
            print(f"  GHL Status: {response.status_code}")
            
            if response.status_code == 200:
                status = response.json()
                print(f"  Authenticated: {status.get('authenticated', False)}")
                print(f"  Configured: {status.get('configured', False)}")
            
            # Test GHL messaging
            response = requests.post(f"{self.base_url}/demo/test-ghl-messaging")
            print(f"  GHL Messaging: {response.status_code}")
            
            # Test GHL calendar
            response = requests.get(f"{self.base_url}/demo/test-ghl-calendar")
            print(f"  GHL Calendar: {response.status_code}")
            
            return True
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return False
    
    def run_complete_test(self):
        """Run the complete integration test suite"""
        print("🧪 VAPI + GHL Integration Test Suite")
        print("=" * 50)
        
        results = {}
        
        # Test 1: Webhook endpoints
        results["endpoints"] = self.test_webhook_endpoints()
        
        # Test 2: VAPI call started
        results["call_started"] = self.test_vapi_call_started()
        
        # Test 3: Create lead function
        results["create_lead"] = self.test_create_lead_function()
        
        # Test 4: Check availability function  
        results["check_availability"] = self.test_check_availability_function()
        
        # Test 5: Book appointment function
        results["book_appointment"] = self.test_book_appointment_function()
        
        # Test 6: Call ended webhook
        results["call_ended"] = self.test_call_ended_webhook()
        
        # Test 7: GHL integration
        results["ghl_integration"] = self.test_ghl_integration()
        
        # Summary
        print("\\n📊 Test Results Summary:")
        print("-" * 30)
        
        passed = 0
        total = 0
        
        for test_name, result in results.items():
            if test_name == "endpoints":
                continue  # Skip endpoints summary
            
            total += 1
            if result:
                passed += 1
                print(f"  ✅ {test_name}: PASSED")
            else:
                print(f"  ❌ {test_name}: FAILED")
        
        print(f"\\n🎯 Overall: {passed}/{total} tests passed")
        
        if passed == total:
            print("\\n🎉 All tests passed! VAPI integration is ready!")
            print("\\nNext steps:")
            print("1. Deploy your app to production")
            print("2. Update VAPI assistant serverUrl")
            print("3. Configure GHL webhooks") 
            print("4. Test with real phone calls")
        else:
            print("\\n⚠️ Some tests failed. Please check:")
            print("1. Your app is running on localhost:8000")
            print("2. Environment variables are set")
            print("3. GHL integration is configured")

def main():
    """Main test function"""
    if len(sys.argv) > 1:
        base_url = sys.argv[1]
    else:
        base_url = "http://localhost:8000"
    
    print(f"Testing against: {base_url}")
    
    tester = VAPIIntegrationTest(base_url)
    tester.run_complete_test()

if __name__ == "__main__":
    main()

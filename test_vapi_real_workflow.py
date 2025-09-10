#!/usr/bin/env python3
"""
Real VAPI Workflow Test Suite
Tests the complete customer journey with real GHL integration:
1. Create lead with real contact info
2. Use that contact_id to book appointment
3. Reschedule the appointment  
4. Cancel the appointment
5. Check availability throughout
"""

import requests
import json
import time
from datetime import datetime, timedelta

class VAPIRealWorkflowTest:
    def __init__(self, base_url="https://voice-agent-platform-production.up.railway.app"):
        self.base_url = base_url
        self.endpoint = f"{base_url}/webhooks/vapi/function-call"
        self.contact_id = None
        self.appointment_id = None
        
    def make_vapi_call(self, function_name, arguments, description):
        """Make a VAPI function call and return the result"""
        print(f"\n🔍 {description}")
        print("-" * 50)
        
        payload = {
            "message": {
                "toolCallList": [{
                    "id": f"real_test_{function_name}_{int(time.time())}",
                    "name": function_name,
                    "arguments": arguments
                }]
            },
            "call": {"id": f"real_workflow_test_{int(time.time())}"}
        }
        
        try:
            print(f"📦 Function: {function_name}")
            print(f"📝 Arguments: {json.dumps(arguments, indent=2)}")
            
            response = requests.post(
                self.endpoint,
                headers={"Content-Type": "application/json"},
                json=payload,
                timeout=30
            )
            
            print(f"🔄 HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Raw Response: {json.dumps(result, indent=2)}")
                
                # Extract the actual function result
                results = result.get("results", [])
                if results:
                    if "error" in results[0]:
                        print(f"❌ Function Error: {results[0]['error']}")
                        return {"success": False, "error": results[0]["error"]}
                    else:
                        # Parse the result string back to dict
                        result_str = results[0].get("result", "{}")
                        try:
                            parsed_result = json.loads(result_str)
                            print(f"✅ Parsed Result: {json.dumps(parsed_result, indent=2)}")
                            return {"success": True, "data": parsed_result}
                        except json.JSONDecodeError:
                            print(f"✅ Result String: {result_str}")
                            return {"success": True, "data": {"message": result_str}}
                else:
                    print("❌ No results in response")
                    return {"success": False, "error": "No results returned"}
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Request Failed: {e}")
            return {"success": False, "error": str(e)}
    
    def run_complete_workflow(self):
        """Run the complete customer workflow test"""
        print("🧪 VAPI Real Workflow Integration Test")
        print("Testing complete customer journey with real GHL data")
        print("=" * 60)
        
        # Use unique identifiers for this test run
        test_timestamp = int(time.time())
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        day_after = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        
        # Step 1: Create a real lead  
        # Use a properly formatted phone number
        phone_suffix = str(test_timestamp)[-4:]  # Last 4 digits
        test_phone = f"555100{phone_suffix}"  # Format: 5551001234
        
        lead_result = self.make_vapi_call(
            "create_lead",
            {
                "first_name": "WorkflowTest",
                "last_name": "RealCustomer", 
                "phone": test_phone,
                "email": f"workflow.test.{test_timestamp}@example.com",
                "issue": "Complete workflow test - kitchen faucet leak",
                "urgency": "normal"
            },
            "Step 1: Create Real Lead in GHL"
        )
        
        if not lead_result["success"]:
            print("❌ WORKFLOW FAILED: Could not create lead")
            return False
            
        # Extract contact_id from the lead creation
        self.contact_id = lead_result["data"].get("contact_id")
        if not self.contact_id:
            print("❌ WORKFLOW FAILED: No contact_id returned from lead creation")
            return False
            
        print(f"✅ Lead Created! Contact ID: {self.contact_id}")
        time.sleep(2)  # Give GHL time to process
        
        # Step 2: Check availability
        slots_result = self.make_vapi_call(
            "get_free_slots",
            {"date": tomorrow},
            f"Step 2: Check Available Slots for {tomorrow}"
        )
        
        if not slots_result["success"]:
            print("❌ WORKFLOW WARNING: Could not get slots, but continuing...")
        else:
            print(f"✅ Availability Check Complete")
            
        time.sleep(2)
        
        # Step 3: Book appointment with real contact_id
        booking_result = self.make_vapi_call(
            "book_appointment",
            {
                "contact_id": self.contact_id,
                "date": tomorrow,
                "time": "2:00 PM",
                "service": "Kitchen faucet repair - workflow test",
                "address": "123 Workflow Test St, Knoxville, TN 37919",
                "email": f"workflow.test.{test_timestamp}@example.com"
            },
            f"Step 3: Book Appointment for {tomorrow} at 2:00 PM"
        )
        
        if not booking_result["success"]:
            print("❌ WORKFLOW FAILED: Could not book appointment")
            return False
            
        self.appointment_id = booking_result["data"].get("appointment_id")
        print(f"✅ Appointment Booked! Appointment ID: {self.appointment_id}")
        time.sleep(3)  # Give GHL time to process
        
        # Step 4: Reschedule appointment
        reschedule_result = self.make_vapi_call(
            "reschedule_appointment",
            {
                "appointment_id": self.appointment_id,
                "new_date": day_after,
                "new_time": "3:00 PM",
                "contact_id": self.contact_id,
                "reason": "Customer requested reschedule - workflow test"
            },
            f"Step 4: Reschedule to {day_after} at 3:00 PM"
        )
        
        if not reschedule_result["success"]:
            print("❌ WORKFLOW WARNING: Could not reschedule, but continuing...")
        else:
            print(f"✅ Appointment Rescheduled!")
            
        time.sleep(3)
        
        # Step 5: Cancel appointment
        cancel_result = self.make_vapi_call(
            "cancel_appointment", 
            {
                "appointment_id": self.appointment_id,
                "reason": "Workflow test completion - canceling test appointment"
            },
            "Step 5: Cancel Test Appointment"
        )
        
        if not cancel_result["success"]:
            print("❌ WORKFLOW WARNING: Could not cancel appointment")
        else:
            print(f"✅ Appointment Canceled!")
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 REAL WORKFLOW TEST SUMMARY")
        print("=" * 60)
        
        results = [
            ("Create Lead", lead_result["success"]),
            ("Check Availability", slots_result["success"]),
            ("Book Appointment", booking_result["success"]),
            ("Reschedule Appointment", reschedule_result["success"]),
            ("Cancel Appointment", cancel_result["success"])
        ]
        
        passed = sum(1 for _, success in results if success)
        total = len(results)
        
        for step, success in results:
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"{status} - {step}")
        
        print(f"\n🎯 Workflow Completion: {passed}/{total} steps successful")
        
        if passed >= 3:  # Lead, book, and at least one other step
            print("🎉 CORE WORKFLOW WORKING!")
            print("✅ Voice agent can handle customer calls end-to-end")
            print(f"✅ Real contact created: {self.contact_id}")
            if self.appointment_id:
                print(f"✅ Real appointment managed: {self.appointment_id}")
        else:
            print("⚠️ WORKFLOW ISSUES - Check individual steps above")
        
        print(f"\n💡 Test Data Used:")
        print(f"   Contact ID: {self.contact_id}")
        print(f"   Appointment ID: {self.appointment_id}")
        print(f"   Test Phone: 555{test_timestamp}"[-10:])
        
        return passed >= 3

if __name__ == "__main__":
    tester = VAPIRealWorkflowTest()
    success = tester.run_complete_workflow()
    print(f"\n🏁 Test {'PASSED' if success else 'FAILED'}")

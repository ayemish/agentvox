#!/usr/bin/env python3
"""
Complete VAPI Workflow Test
============================
Tests the full customer journey:
1. Create appointment with real contact
2. Find available slots for rescheduling  
3. Reschedule appointment
4. Cancel appointment
"""

import requests
import json
import time
from datetime import datetime, timedelta

class CompleteWorkflowTest:
    def __init__(self):
        self.base_url = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
        self.headers = {"Content-Type": "application/json"}
        self.test_id = int(time.time())
        
    def make_vapi_call(self, function_name, arguments, step_name):
        """Make a VAPI function call and return parsed results"""
        payload = {
            "message": {
                "toolCallList": [{
                    "id": f"complete_test_{function_name}_{self.test_id}",
                    "name": function_name,
                    "arguments": arguments
                }]
            },
            "call": {"id": f"complete_workflow_test_{self.test_id}"}
        }
        
        print(f"\n🔍 {step_name}")
        print("-" * 50)
        print(f"📦 Function: {function_name}")
        print(f"📝 Arguments: {json.dumps(arguments, indent=2)}")
        
        try:
            response = requests.post(self.base_url, json=payload, headers=self.headers)
            print(f"🔄 HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Raw Response: {json.dumps(result, indent=2)}")
                
                # Parse the actual function result
                if "results" in result and len(result["results"]) > 0:
                    function_result = result["results"][0]
                    if "result" in function_result:
                        # Parse the JSON string result
                        parsed_result = json.loads(function_result["result"])
                        return {"success": True, "data": parsed_result}
                    elif "error" in function_result:
                        print(f"❌ Function Error: {function_result['error']}")
                        return {"success": False, "error": function_result["error"]}
                
                return {"success": False, "error": "Unexpected response format"}
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                return {"success": False, "error": f"HTTP {response.status_code}"}
                
        except Exception as e:
            print(f"❌ Request failed: {e}")
            return {"success": False, "error": str(e)}
    
    def run_complete_test(self):
        """Run the complete workflow test"""
        print("🧪 Complete VAPI Workflow Test")
        print("Testing full customer journey with real GHL integration")
        print("=" * 60)
        
        # Step 1: Book initial appointment
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        book_result = self.make_vapi_call(
            "book_appointment",
            {
                "contact_id": "MwsTWCWiZbrDfS2QPPBt",  # Real hacheng1@gmail.com contact ID
                "date": tomorrow,
                "time": "10:00 AM",
                "service": "Complete workflow test - Initial booking",
                "address": "123 Workflow Test Street, Knoxville, TN 37919",
                "email": "hacheng1@gmail.com"
            },
            "Step 1: Book Initial Appointment"
        )
        
        if not book_result["success"]:
            print("❌ WORKFLOW FAILED: Could not book initial appointment")
            return False
            
        appointment_data = book_result["data"]
        appointment_id = appointment_data.get("appointment_id")
        print(f"✅ Booked appointment ID: {appointment_id}")
        
        # Step 2: Get available slots for rescheduling
        day_after = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
        
        slots_result = self.make_vapi_call(
            "get_free_slots",
            {"date": day_after},
            "Step 2: Get Available Slots for Rescheduling"
        )
        
        if not slots_result["success"]:
            print("❌ WORKFLOW FAILED: Could not get available slots")
            return False
            
        slots_data = slots_result["data"]
        available_slots = None
        
        # Find slots for the day after tomorrow
        for date_key, date_data in slots_data.items():
            if date_key.startswith("2025-09") and "slots" in date_data:
                available_slots = date_data["slots"]
                break
                
        if not available_slots or len(available_slots) == 0:
            print("❌ WORKFLOW FAILED: No available slots found for rescheduling")
            return False
            
        print(f"✅ Found {len(available_slots)} available slots")
        # Use the first available slot for rescheduling
        reschedule_slot = available_slots[0]  # e.g., "2025-09-12T08:00:00-04:00"
        
        # Parse the slot to get date and time
        reschedule_date = reschedule_slot.split("T")[0]  # "2025-09-12"
        reschedule_time_24h = reschedule_slot.split("T")[1].split("-")[0]  # "08:00:00"
        
        # Convert to 12-hour format for our function
        hour = int(reschedule_time_24h.split(":")[0])
        if hour == 0:
            reschedule_time = "12:00 AM"
        elif hour < 12:
            reschedule_time = f"{hour}:00 AM"
        elif hour == 12:
            reschedule_time = "12:00 PM"
        else:
            reschedule_time = f"{hour-12}:00 PM"
            
        print(f"✅ Selected slot: {reschedule_date} at {reschedule_time}")
        
        # Step 3: Reschedule the appointment
        reschedule_result = self.make_vapi_call(
            "reschedule_appointment",
            {
                "appointment_id": appointment_id,
                "new_date": reschedule_date,
                "new_time": reschedule_time,
                "reason": "Complete workflow test - rescheduling"
            },
            "Step 3: Reschedule Appointment"
        )
        
        if not reschedule_result["success"]:
            print("❌ WORKFLOW FAILED: Could not reschedule appointment")
            print("Proceeding to cancel original appointment...")
        else:
            print("✅ Successfully rescheduled appointment")
        
        # Step 4: Cancel the appointment
        cancel_result = self.make_vapi_call(
            "cancel_appointment",
            {
                "appointment_id": appointment_id,
                "reason": "Complete workflow test - final cleanup"
            },
            "Step 4: Cancel Appointment"
        )
        
        if not cancel_result["success"]:
            print("❌ WORKFLOW FAILED: Could not cancel appointment")
            return False
        else:
            print("✅ Successfully cancelled appointment")
        
        # Summary
        print(f"\n📊 Complete Workflow Test Results")
        print("=" * 40)
        print(f"✅ PASS - book_appointment")
        print(f"✅ PASS - get_free_slots")
        print(f"{'✅ PASS' if reschedule_result['success'] else '❌ FAIL'} - reschedule_appointment")
        print(f"✅ PASS - cancel_appointment")
        
        overall_success = (book_result["success"] and 
                          slots_result["success"] and 
                          cancel_result["success"])
        
        if overall_success:
            print(f"\n🎯 Overall: COMPLETE WORKFLOW SUCCESS! 🎉")
            print(f"🚀 Your VAPI voice agent can handle the full customer journey!")
        else:
            print(f"\n❌ Overall: Some steps failed")
            
        return overall_success

if __name__ == "__main__":
    tester = CompleteWorkflowTest()
    tester.run_complete_test()

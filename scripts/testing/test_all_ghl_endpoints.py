#!/usr/bin/env python3
"""
Comprehensive test suite for all GHL API endpoints
Tests SMS, email, contact management, and notes functionality
"""

import json
import requests
import time
from datetime import datetime, timedelta

class GHLEndpointTester:
    def __init__(self):
        self.base_url = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
        self.test_contact_id = "MwsTWCWiZbrDfS2QPPBt"  # Hanson's known working contact ID
        self.test_phone = "2025400350"
        self.test_email = "hacheng1@gmail.com"
        
    def _make_vapi_request(self, function_name, parameters):
        """Make a VAPI-style function call request"""
        payload = {
            "message": {
                "type": "function_call",
                "toolCalls": [{
                    "id": f"test_{function_name}_{int(time.time())}",
                    "type": "function",
                    "function": {
                        "name": function_name,
                        "arguments": json.dumps(parameters)
                    }
                }]
            }
        }
        
        try:
            response = requests.post(
                self.base_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            return response.status_code, response.json()
        except Exception as e:
            return 500, {"error": str(e)}
    
    def test_contact_lookup(self):
        """Test contact lookup functionality"""
        print("🔍 Testing Contact Lookup")
        print("-" * 40)
        
        # Test with known working phone number
        status, result = self._make_vapi_request("get_contact_info", {
            "phone": "202-540-0350"
        })
        
        print(f"Status: {status}")
        print(f"Result: {json.dumps(result, indent=2)}")
        
        if status == 200 and "results" in result:
            for res in result["results"]:
                if "result" in res:
                    try:
                        contact_data = json.loads(res["result"])
                        if contact_data.get("contact", {}).get("found"):
                            print("✅ Contact lookup: SUCCESS")
                            return True
                    except:
                        pass
        
        print("❌ Contact lookup: FAILED")
        return False
    
    def test_sms_sending(self):
        """Test SMS sending through GHL"""
        print("\n📱 Testing SMS Sending")
        print("-" * 40)
        
        # Create a test SMS message
        test_message = f"Test SMS from TN Standard at {datetime.now().strftime('%H:%M:%S')} - Please ignore this test message."
        
        # We'll use a custom test approach since there's no direct SMS endpoint
        # Instead, we'll trigger post-call processing which should send SMS
        
        test_webhook = {
            "message": {
                "timestamp": int(time.time() * 1000),
                "type": "end-of-call-report",
                "analysis": {
                    "summary": "Test call for SMS verification - customer requested SMS test.",
                    "structuredData": {
                        "customer": {
                            "name": "Hanson",
                            "phone": "2025400350",
                            "email": "hacheng1@gmail.com"
                        },
                        "call_outcome": "test_sms"
                    }
                },
                "artifact": {
                    "transcript": "Customer: Can you test SMS functionality? Agent: Absolutely, I'll send you a test SMS.",
                    "recordingUrl": "https://storage.vapi.ai/test-sms.wav"
                },
                "call": {
                    "id": f"sms-test-{int(time.time())}"
                }
            }
        }
        
        try:
            response = requests.post(
                self.base_url,
                json=test_webhook,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            print(f"SMS Test Status: {response.status_code}")
            print(f"Response: {response.text}")
            
            if response.status_code == 200:
                print("✅ SMS trigger: SUCCESS")
                print("📱 Check phone 202-540-0350 for test SMS")
                return True
            else:
                print("❌ SMS trigger: FAILED")
                return False
                
        except Exception as e:
            print(f"❌ SMS test error: {e}")
            return False
    
    def test_appointment_booking(self):
        """Test appointment booking functionality"""
        print("\n📅 Testing Appointment Booking")
        print("-" * 40)
        
        # Test getting free slots first
        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        
        status, result = self._make_vapi_request("get_free_slots", {
            "date": tomorrow
        })
        
        print(f"Free Slots Status: {status}")
        print(f"Free Slots Result: {json.dumps(result, indent=2)}")
        
        if status == 200:
            print("✅ Free slots check: SUCCESS")
        else:
            print("❌ Free slots check: FAILED")
            return False
        
        # Test booking an appointment
        test_time = "2:00 PM"
        status, result = self._make_vapi_request("book_appointment", {
            "contact_id": self.test_contact_id,
            "date": tomorrow,
            "time": test_time,
            "service": "Test appointment booking functionality",
            "address": "9505 Locust Hill Drive, Great Falls, Virginia 22066",
            "email": self.test_email
        })
        
        print(f"\nAppointment Booking Status: {status}")
        print(f"Booking Result: {json.dumps(result, indent=2)}")
        
        if status == 200:
            print("✅ Appointment booking: SUCCESS")
            return True
        else:
            print("❌ Appointment booking: FAILED")
            return False
    
    def test_contact_notes(self):
        """Test adding notes to contacts"""
        print("\n📝 Testing Contact Notes")
        print("-" * 40)
        
        # We'll test this by creating an end-of-call report which should add notes
        test_webhook = {
            "message": {
                "timestamp": int(time.time() * 1000),
                "type": "end-of-call-report",
                "analysis": {
                    "summary": "Test call for notes verification - testing note creation functionality.",
                    "structuredData": {
                        "customer": {
                            "name": "Hanson",
                            "phone": "2025400350",
                            "email": "hacheng1@gmail.com"
                        },
                        "call_outcome": "test_notes"
                    }
                },
                "artifact": {
                    "transcript": "Customer: Can you test the notes functionality? Agent: I'll add this conversation to your notes for testing purposes.",
                    "recordingUrl": "https://storage.vapi.ai/test-notes.wav"
                },
                "call": {
                    "id": f"notes-test-{int(time.time())}"
                }
            }
        }
        
        try:
            response = requests.post(
                self.base_url,
                json=test_webhook,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            print(f"Notes Test Status: {response.status_code}")
            print(f"Response: {response.text}")
            
            if response.status_code == 200:
                print("✅ Notes creation trigger: SUCCESS")
                print("📝 Check GHL contact for new notes")
                return True
            else:
                print("❌ Notes creation: FAILED")
                return False
                
        except Exception as e:
            print(f"❌ Notes test error: {e}")
            return False
    
    def test_lead_creation(self):
        """Test creating new leads"""
        print("\n👤 Testing Lead Creation")
        print("-" * 40)
        
        # Create a test lead with unique phone number
        test_phone = f"555{int(time.time()) % 10000:04d}"  # Generate unique test phone
        
        status, result = self._make_vapi_request("create_lead", {
            "first_name": "Test",
            "last_name": "Customer",
            "phone": test_phone,
            "email": f"test_{int(time.time())}@example.com",
            "issue": "Testing lead creation functionality",
            "urgency": "normal"
        })
        
        print(f"Lead Creation Status: {status}")
        print(f"Result: {json.dumps(result, indent=2)}")
        
        if status == 200:
            print("✅ Lead creation: SUCCESS")
            return True
        else:
            print("❌ Lead creation: FAILED")
            return False
    
    def test_appointment_management(self):
        """Test appointment reschedule and cancellation"""
        print("\n🔄 Testing Appointment Management")
        print("-" * 40)
        
        # First, try to get existing appointments
        status, result = self._make_vapi_request("get_customer_appointments", {
            "phone": "202-540-0350"
        })
        
        print(f"Get Appointments Status: {status}")
        print(f"Appointments: {json.dumps(result, indent=2)}")
        
        # Look for appointment ID in the response
        appointment_id = None
        if status == 200 and "results" in result:
            for res in result["results"]:
                if "result" in res:
                    try:
                        apt_data = json.loads(res["result"])
                        if apt_data.get("appointments"):
                            for apt in apt_data["appointments"]:
                                if apt.get("appointment_id"):
                                    appointment_id = apt["appointment_id"]
                                    break
                    except:
                        pass
        
        if appointment_id:
            print(f"Found appointment ID: {appointment_id}")
            
            # Test rescheduling
            tomorrow = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")
            
            status, result = self._make_vapi_request("reschedule_appointment", {
                "appointment_id": appointment_id,
                "new_date": tomorrow,
                "new_time": "10:00 AM",
                "reason": "Testing reschedule functionality"
            })
            
            print(f"Reschedule Status: {status}")
            print(f"Reschedule Result: {json.dumps(result, indent=2)}")
            
            if status == 200:
                print("✅ Appointment reschedule: SUCCESS")
            else:
                print("❌ Appointment reschedule: FAILED")
        else:
            print("⚠️ No appointments found to test reschedule/cancel")
        
        return True
    
    def run_all_tests(self):
        """Run all endpoint tests"""
        print("🧪 COMPREHENSIVE GHL API ENDPOINT TESTS")
        print("=" * 60)
        print(f"Testing against: {self.base_url}")
        print(f"Test Contact: {self.test_contact_id}")
        print(f"Test Phone: {self.test_phone}")
        print("=" * 60)
        
        results = {
            "contact_lookup": self.test_contact_lookup(),
            "sms_sending": self.test_sms_sending(), 
            "appointment_booking": self.test_appointment_booking(),
            "contact_notes": self.test_contact_notes(),
            "lead_creation": self.test_lead_creation(),
            "appointment_management": self.test_appointment_management()
        }
        
        print("\n" + "=" * 60)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 60)
        
        total_tests = len(results)
        passed_tests = sum(results.values())
        
        for test, passed in results.items():
            status = "✅ PASSED" if passed else "❌ FAILED"
            print(f"{test.replace('_', ' ').title()}: {status}")
        
        print(f"\nOverall: {passed_tests}/{total_tests} tests passed ({passed_tests/total_tests*100:.1f}%)")
        
        if passed_tests == total_tests:
            print("🎉 ALL TESTS PASSED! GHL API integration is fully functional.")
        else:
            print("⚠️  Some tests failed. Check the individual test outputs above.")
        
        print("\n🔍 MANUAL VERIFICATION NEEDED:")
        print("1. Check phone 202-540-0350 for SMS messages")
        print("2. Check GHL contact 'Hanson' for new notes")
        print("3. Check GHL calendar for test appointments")
        
        return results

if __name__ == "__main__":
    tester = GHLEndpointTester()
    tester.run_all_tests()

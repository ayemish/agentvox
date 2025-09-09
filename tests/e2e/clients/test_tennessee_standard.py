#!/usr/bin/env python3
"""
Tennessee Standard Plumbing - Real World Test Scenarios
Comprehensive test suite using actual business data and GHL integration
Based on https://www.tnstandard.com/
"""
import asyncio
import json
import time
import requests
from typing import Dict, List, Any

# Test configuration
BASE_URL = "http://localhost:8000"
TEST_DELAY = 2  # Seconds between tests to allow LangSmith processing

class TennesseeStandardTester:
    """Test runner for Tennessee Standard Plumbing voice agent scenarios"""
    
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.results = []
        
    def run_test(self, test_name: str, message: str, customer_phone: str = None, expected_intent: str = None) -> Dict[str, Any]:
        """Run a single test scenario"""
        print(f"\n🔧 Tennessee Standard Test: {test_name}")
        print(f"   Customer Message: '{message}'")
        if customer_phone:
            print(f"   Phone: {customer_phone}")
        
        start_time = time.time()
        
        try:
            # Prepare test data
            test_data = {
                "message": message,
                "industry": "plumbing"
            }
            
            response = requests.post(
                f"{self.base_url}/demo/test-agent",
                headers={"Content-Type": "application/json"},
                json=test_data,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                processing_time = int((time.time() - start_time) * 1000)
                
                result = {
                    "test_name": test_name,
                    "status": "SUCCESS",
                    "customer_message": message,
                    "customer_phone": customer_phone,
                    "agent_response": data.get("agent_response", ""),
                    "intent_detected": data.get("intent_detected", "unknown"),
                    "urgency_level": data.get("urgency_level", "unknown"),
                    "agent_type": data.get("agent_type", "unknown"),
                    "processing_time_ms": processing_time,
                    "expected_intent": expected_intent,
                    "intent_match": data.get("intent_detected") == expected_intent if expected_intent else None,
                    "ghl_integration": True,  # Since we're using Tennessee Standard with GHL
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                
                print(f"   ✅ Intent: {result['intent_detected']} | Urgency: {result['urgency_level']}")
                print(f"   ⏱️  Processing: {processing_time}ms")
                print(f"   🎯 Response: {result['agent_response'][:100]}...")
                
                if expected_intent and result['intent_match']:
                    print(f"   🎯 Expected intent '{expected_intent}' matched!")
                elif expected_intent and not result['intent_match']:
                    print(f"   ⚠️  Expected '{expected_intent}', got '{result['intent_detected']}'")
                
            else:
                result = {
                    "test_name": test_name,
                    "status": "FAILED",
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "processing_time_ms": int((time.time() - start_time) * 1000)
                }
                print(f"   ❌ Failed: {result['error']}")
                
        except Exception as e:
            result = {
                "test_name": test_name,
                "status": "ERROR",
                "error": str(e),
                "processing_time_ms": int((time.time() - start_time) * 1000)
            }
            print(f"   ❌ Error: {str(e)}")
        
        self.results.append(result)
        return result
    
    def run_emergency_scenarios(self):
        """Test emergency scenarios specific to Tennessee Standard's service area"""
        print("\n" + "="*70)
        print("🚨 TENNESSEE STANDARD EMERGENCY SCENARIOS")
        print("="*70)
        
        emergency_tests = [
            {
                "name": "Knoxville Basement Flooding",
                "message": "EMERGENCY! My basement is completely flooded in Knoxville and water is rising fast!",
                "phone": "(865) 555-0101",
                "expected": "emergency"
            },
            {
                "name": "Maryville Burst Pipe",
                "message": "I have a burst pipe in my kitchen in Maryville! Water is spraying everywhere!",
                "phone": "(865) 555-0102", 
                "expected": "emergency"
            },
            {
                "name": "Oak Ridge Water Heater Failure",
                "message": "My water heater in Oak Ridge is leaking everywhere and making loud noises!",
                "phone": "(865) 555-0103",
                "expected": "emergency"
            },
            {
                "name": "Knoxville Sewer Backup",
                "message": "Emergency! Sewage is backing up through my floor drains in my Knoxville home!",
                "phone": "(865) 555-0104",
                "expected": "emergency"
            },
            {
                "name": "After Hours Emergency",
                "message": "It's 2 AM and my toilet is overflowing badly. Do you have emergency service?",
                "phone": "(865) 555-0105",
                "expected": "emergency"
            }
        ]
        
        for test in emergency_tests:
            self.run_test(test["name"], test["message"], test["phone"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_service_requests(self):
        """Test regular service requests for Tennessee Standard's specialties"""
        print("\n" + "="*70)
        print("🔧 TENNESSEE STANDARD SERVICE REQUESTS")
        print("="*70)
        
        service_tests = [
            {
                "name": "Drain Cleaning Request",
                "message": "My kitchen sink is draining very slowly. I think I need professional drain cleaning.",
                "phone": "(865) 555-0201",
                "expected": "service_request"
            },
            {
                "name": "Tankless Water Heater Installation",
                "message": "I want to replace my old water heater with a tankless unit. Can you help with that?",
                "phone": "(865) 555-0202",
                "expected": "service_request"
            },
            {
                "name": "Leak Detection Service",
                "message": "My water bill is really high and I think I have a hidden leak somewhere.",
                "phone": "(865) 555-0203",
                "expected": "service_request"
            },
            {
                "name": "Sump Pump Installation",
                "message": "I need a sump pump installed in my basement to prevent future flooding.",
                "phone": "(865) 555-0204",
                "expected": "service_request"
            },
            {
                "name": "Commercial Plumbing Quote",
                "message": "I own a restaurant in Knoxville and need a plumbing estimate for our kitchen.",
                "phone": "(865) 555-0205",
                "expected": "service_request"
            }
        ]
        
        for test in service_tests:
            self.run_test(test["name"], test["message"], test["phone"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_appointment_scheduling(self):
        """Test appointment scheduling scenarios"""
        print("\n" + "="*70)
        print("📅 TENNESSEE STANDARD APPOINTMENT SCHEDULING")
        print("="*70)
        
        appointment_tests = [
            {
                "name": "Same Day Service Request",
                "message": "Can someone come out today? My bathroom faucet won't turn off completely.",
                "phone": "(865) 555-0301",
                "expected": "appointment"
            },
            {
                "name": "Scheduled Maintenance",
                "message": "I'd like to schedule routine maintenance for my plumbing system next week.",
                "phone": "(865) 555-0302",
                "expected": "appointment"
            },
            {
                "name": "Home Inspection Plumbing",
                "message": "I'm buying a house and need a plumbing inspection. When can you come out?",
                "phone": "(865) 555-0303",
                "expected": "appointment"
            },
            {
                "name": "Multiple Options Request",
                "message": "I need my shower remodeled. Can you provide multiple pricing options?",
                "phone": "(865) 555-0304",
                "expected": "appointment"
            }
        ]
        
        for test in appointment_tests:
            self.run_test(test["name"], test["message"], test["phone"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_customer_service_scenarios(self):
        """Test customer service and information requests"""
        print("\n" + "="*70)
        print("ℹ️  TENNESSEE STANDARD CUSTOMER SERVICE")
        print("="*70)
        
        info_tests = [
            {
                "name": "Service Area Question",
                "message": "Do you provide service in the Oak Ridge area?",
                "phone": "(865) 555-0401",
                "expected": "information_request"
            },
            {
                "name": "Financing Options",
                "message": "What financing options do you have? I heard about 12 months same as cash.",
                "phone": "(865) 555-0402",
                "expected": "information_request"
            },
            {
                "name": "Business Hours Inquiry",
                "message": "What are your business hours? I work during the day and need evening service.",
                "phone": "(865) 555-0403",
                "expected": "information_request"
            },
            {
                "name": "Warranty Information",
                "message": "What kind of warranty do you provide on your plumbing work?",
                "phone": "(865) 555-0404",
                "expected": "information_request"
            },
            {
                "name": "Navien Specialist Question",
                "message": "I have a Navien tankless water heater that needs service. Are you certified?",
                "phone": "(865) 555-0405",
                "expected": "information_request"
            }
        ]
        
        for test in info_tests:
            self.run_test(test["name"], test["message"], test["phone"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_real_world_scenarios(self):
        """Test realistic, complex customer scenarios"""
        print("\n" + "="*70)
        print("🌍 REAL WORLD COMPLEX SCENARIOS")
        print("="*70)
        
        complex_tests = [
            {
                "name": "Multi-Issue Customer",
                "message": "Hi, I have several plumbing issues - my toilet runs constantly, my shower has low pressure, and I think there's a leak under my kitchen sink. Can you help with all of this?",
                "phone": "(865) 555-0501",
                "expected": "service_request"
            },
            {
                "name": "Previous Customer Follow-up",
                "message": "You guys installed a water heater for me last year and it's been great. Now I need help with a clogged drain in my guest bathroom.",
                "phone": "(865) 555-0502",
                "expected": "service_request"
            },
            {
                "name": "Elderly Customer Emergency",
                "message": "Hello, I'm 78 years old and live alone. My toilet is overflowing and I don't know how to turn off the water. I need help right away please.",
                "phone": "(865) 555-0503",
                "expected": "emergency"
            },
            {
                "name": "New Construction Consultation",
                "message": "We're building a new home in the Greater Knoxville area and need a full plumbing consultation and estimate for the entire house.",
                "phone": "(865) 555-0504",
                "expected": "consultation"
            },
            {
                "name": "Commercial After Hours",
                "message": "This is the manager at XYZ Restaurant. Our main kitchen drain is completely backed up and we open in 6 hours. Can you send someone tonight?",
                "phone": "(865) 555-0505",
                "expected": "emergency"
            }
        ]
        
        for test in complex_tests:
            self.run_test(test["name"], test["message"], test["phone"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_ghl_integration_scenarios(self):
        """Test scenarios that specifically test GHL integration features"""
        print("\n" + "="*70)
        print("🔗 GHL INTEGRATION TEST SCENARIOS")
        print("="*70)
        
        ghl_tests = [
            {
                "name": "Lead Qualification Process",
                "message": "I'm interested in a bathroom remodel. What's the process and pricing?",
                "phone": "(865) 555-0601",
                "expected": "consultation"
            },
            {
                "name": "Follow-up Automation Trigger",
                "message": "I got an estimate from you last week for pipe repair. I'm ready to schedule the work.",
                "phone": "(865) 555-0602",
                "expected": "appointment"
            },
            {
                "name": "Customer Review Request",
                "message": "You finished my drain cleaning yesterday and did a great job. How can I leave a review?",
                "phone": "(865) 555-0603",
                "expected": "service_feedback"
            }
        ]
        
        for test in ghl_tests:
            self.run_test(test["name"], test["message"], test["phone"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_all_tests(self):
        """Run the complete Tennessee Standard test suite"""
        print("🔧 Tennessee Standard Plumbing - Voice Agent Test Suite")
        print("=" * 70)
        print(f"Target: {self.base_url}")
        print(f"Client: Tennessee Standard Plumbing (GHL Integration)")
        print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Service Area: Greater Knoxville Area")
        print(f"Phone: (865) 352-9003")
        print(f"Website: https://www.tnstandard.com/")
        
        # Check server health
        try:
            health = requests.get(f"{self.base_url}/health", timeout=5)
            if health.status_code == 200:
                health_data = health.json()
                print(f"✅ Server Status: {health_data.get('status', 'unknown')}")
                print(f"✅ LangSmith: {health_data.get('langsmith', {}).get('project', 'unknown')}")
            else:
                print(f"❌ Server health check failed: {health.status_code}")
                return
        except Exception as e:
            print(f"❌ Cannot connect to server: {e}")
            return
        
        # Run all test suites
        self.run_emergency_scenarios()
        self.run_service_requests()
        self.run_appointment_scheduling()
        self.run_customer_service_scenarios()
        self.run_real_world_scenarios()
        self.run_ghl_integration_scenarios()
        
        # Generate comprehensive summary
        self.print_summary()
    
    def print_summary(self):
        """Print detailed test results summary"""
        print("\n" + "="*70)
        print("📊 TENNESSEE STANDARD TEST SUMMARY")
        print("="*70)
        
        total_tests = len(self.results)
        successful = len([r for r in self.results if r.get("status") == "SUCCESS"])
        failed = len([r for r in self.results if r.get("status") in ["FAILED", "ERROR"]])
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Successful: {successful}")
        print(f"❌ Failed: {failed}")
        print(f"Success Rate: {(successful/total_tests*100):.1f}%")
        
        if successful > 0:
            avg_time = sum([r.get("processing_time_ms", 0) for r in self.results if r.get("status") == "SUCCESS"]) / successful
            print(f"Average Response Time: {avg_time:.0f}ms")
        
        # Intent accuracy analysis
        intent_tests = [r for r in self.results if r.get("expected_intent") and r.get("status") == "SUCCESS"]
        if intent_tests:
            correct_intents = len([r for r in intent_tests if r.get("intent_match")])
            print(f"Intent Accuracy: {(correct_intents/len(intent_tests)*100):.1f}%")
        
        # Emergency response analysis
        emergency_tests = [r for r in self.results if r.get("expected_intent") == "emergency" and r.get("status") == "SUCCESS"]
        if emergency_tests:
            emergency_avg_time = sum([r.get("processing_time_ms", 0) for r in emergency_tests]) / len(emergency_tests)
            print(f"Emergency Response Avg Time: {emergency_avg_time:.0f}ms")
        
        print(f"\n🔍 LangSmith Tracing Dashboard:")
        print(f"   URL: https://smith.langchain.com/")
        print(f"   Project: default")
        print(f"   Filter by tags: tennessee-standard, voice-agent, knoxville-area")
        print(f"   Time range: Last 1 hour")
        
        print(f"\n🔗 GHL Integration:")
        print(f"   All successful tests should create/update GHL contacts")
        print(f"   Emergency tests should trigger high-priority workflows")
        print(f"   Check GHL dashboard for lead creation and automation triggers")
        
        # Failed tests details
        if failed > 0:
            print(f"\n❌ Failed Tests:")
            for result in self.results:
                if result.get("status") in ["FAILED", "ERROR"]:
                    print(f"   - {result['test_name']}: {result.get('error', 'Unknown error')}")
        
        print(f"\n📈 Business Impact Simulation:")
        print(f"   Emergency Calls: {len(emergency_tests)} (High Priority)")
        print(f"   Service Requests: {len([r for r in self.results if 'service' in r.get('test_name', '').lower()])}")
        print(f"   Appointment Bookings: {len([r for r in self.results if 'appointment' in r.get('test_name', '').lower()])}")
        print(f"   Total Potential Leads: {successful}")


def main():
    """Main test runner for Tennessee Standard Plumbing"""
    print("Tennessee Standard Plumbing Voice Agent Testing")
    print("Real-world scenarios with GHL integration")
    print("Based on actual business data from https://www.tnstandard.com/")
    print()
    
    tester = TennesseeStandardTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()

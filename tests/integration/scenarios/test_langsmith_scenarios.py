#!/usr/bin/env python3
"""
LangSmith Test Scenarios for Voice Agent Platform
Comprehensive test suite to demonstrate agent tracing capabilities
"""
import asyncio
import json
import time
import requests
from typing import Dict, List, Any

# Test configuration
BASE_URL = "http://localhost:8000"
TEST_DELAY = 1  # Seconds between tests

class VoiceAgentTester:
    """Test runner for voice agent scenarios with LangSmith tracing"""
    
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.results = []
        
    def run_test(self, test_name: str, message: str, industry: str = "plumbing", expected_intent: str = None) -> Dict[str, Any]:
        """Run a single test scenario"""
        print(f"\n🧪 Testing: {test_name}")
        print(f"   Message: '{message}'")
        print(f"   Industry: {industry}")
        
        start_time = time.time()
        
        try:
            response = requests.post(
                f"{self.base_url}/demo/test-agent",
                headers={"Content-Type": "application/json"},
                json={"message": message, "industry": industry},
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                processing_time = int((time.time() - start_time) * 1000)
                
                result = {
                    "test_name": test_name,
                    "status": "SUCCESS",
                    "message": message,
                    "industry": industry,
                    "response": data.get("agent_response", ""),
                    "intent_detected": data.get("intent_detected", "unknown"),
                    "urgency_level": data.get("urgency_level", "unknown"),
                    "agent_type": data.get("agent_type", "unknown"),
                    "processing_time_ms": processing_time,
                    "expected_intent": expected_intent,
                    "intent_match": data.get("intent_detected") == expected_intent if expected_intent else None
                }
                
                print(f"   ✅ Intent: {result['intent_detected']} | Urgency: {result['urgency_level']}")
                print(f"   ⏱️  Time: {processing_time}ms")
                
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
    
    def run_emergency_tests(self):
        """Test emergency scenarios"""
        print("\n" + "="*60)
        print("🚨 EMERGENCY SCENARIOS")
        print("="*60)
        
        emergency_tests = [
            {
                "name": "Basement Flooding Emergency",
                "message": "HELP! My basement is completely flooded with water!",
                "industry": "plumbing",
                "expected": "emergency"
            },
            {
                "name": "Burst Pipe Emergency", 
                "message": "There's a burst pipe spraying water everywhere in my kitchen!",
                "industry": "plumbing",
                "expected": "emergency"
            },
            {
                "name": "No Hot Water Emergency",
                "message": "My water heater stopped working and I have no hot water",
                "industry": "plumbing", 
                "expected": "emergency"
            },
            {
                "name": "Property Damage Emergency",
                "message": "There's been a fire at my property and I need immediate real estate help",
                "industry": "real_estate",
                "expected": "emergency"
            }
        ]
        
        for test in emergency_tests:
            self.run_test(test["name"], test["message"], test["industry"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_appointment_tests(self):
        """Test appointment booking scenarios"""
        print("\n" + "="*60) 
        print("📅 APPOINTMENT BOOKING")
        print("="*60)
        
        appointment_tests = [
            {
                "name": "Bathroom Renovation Consultation",
                "message": "I'd like to schedule a consultation for a bathroom renovation",
                "industry": "plumbing",
                "expected": "appointment"
            },
            {
                "name": "Drain Cleaning Appointment",
                "message": "Can I book an appointment to have my drains cleaned next week?",
                "industry": "plumbing",
                "expected": "appointment"
            },
            {
                "name": "Property Showing Request",
                "message": "I want to schedule a showing for a house I'm interested in",
                "industry": "real_estate", 
                "expected": "appointment"
            },
            {
                "name": "Home Evaluation Appointment",
                "message": "I need someone to come evaluate my home's value",
                "industry": "real_estate",
                "expected": "appointment"
            }
        ]
        
        for test in appointment_tests:
            self.run_test(test["name"], test["message"], test["industry"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_information_tests(self):
        """Test information request scenarios"""
        print("\n" + "="*60)
        print("ℹ️  INFORMATION REQUESTS")
        print("="*60)
        
        info_tests = [
            {
                "name": "Plumbing Service Pricing",
                "message": "What do you charge for toilet repair services?",
                "industry": "plumbing",
                "expected": "information_request"
            },
            {
                "name": "Service Area Inquiry", 
                "message": "Do you provide plumbing services in downtown Nashville?",
                "industry": "plumbing",
                "expected": "information_request"
            },
            {
                "name": "Real Estate Market Info",
                "message": "What's the current housing market like in this area?",
                "industry": "real_estate",
                "expected": "information_request"
            },
            {
                "name": "Commission Structure",
                "message": "What's your commission rate for selling a home?",
                "industry": "real_estate", 
                "expected": "information_request"
            }
        ]
        
        for test in info_tests:
            self.run_test(test["name"], test["message"], test["industry"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_industry_specific_tests(self):
        """Test industry-specific scenarios"""
        print("\n" + "="*60)
        print("🏭 INDUSTRY-SPECIFIC SCENARIOS")
        print("="*60)
        
        industry_tests = [
            {
                "name": "Water Heater Installation",
                "message": "I need a new water heater installed in my home",
                "industry": "plumbing",
                "expected": "service_request"
            },
            {
                "name": "Sewer Line Inspection",
                "message": "I think there might be an issue with my sewer line",
                "industry": "plumbing",
                "expected": "service_request"
            },
            {
                "name": "First Time Home Buyer",
                "message": "I'm a first-time buyer looking for guidance on purchasing a home",
                "industry": "real_estate",
                "expected": "consultation"
            },
            {
                "name": "Property Investment Advice",
                "message": "I'm interested in buying rental properties as an investment",
                "industry": "real_estate",
                "expected": "consultation"
            }
        ]
        
        for test in industry_tests:
            self.run_test(test["name"], test["message"], test["industry"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_edge_case_tests(self):
        """Test edge cases and error handling"""
        print("\n" + "="*60)
        print("🌊 EDGE CASES & ERROR HANDLING")
        print("="*60)
        
        edge_tests = [
            {
                "name": "Ambiguous Request",
                "message": "I need help with something",
                "industry": "plumbing",
                "expected": None
            },
            {
                "name": "Multi-Intent Message",
                "message": "I have an emergency leak AND I want to schedule a renovation consultation",
                "industry": "plumbing", 
                "expected": "emergency"  # Should prioritize emergency
            },
            {
                "name": "Wrong Industry Context",
                "message": "I need a real estate agent to fix my toilet",
                "industry": "real_estate",
                "expected": None
            },
            {
                "name": "Very Long Message",
                "message": "So I was talking to my neighbor the other day and they mentioned that their cousin had a similar issue with their plumbing system where the water pressure was really low and it turned out to be a problem with the main line but I'm not sure if that's what's happening with mine because my issue seems different and maybe it's just the faucet but I wanted to call and ask about it",
                "industry": "plumbing",
                "expected": "service_request"
            }
        ]
        
        for test in edge_tests:
            self.run_test(test["name"], test["message"], test["industry"], test["expected"])
            time.sleep(TEST_DELAY)
    
    def run_all_tests(self):
        """Run the complete test suite"""
        print("🚀 Starting LangSmith Voice Agent Test Suite")
        print(f"Target: {self.base_url}")
        print(f"Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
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
        
        # Run test suites
        self.run_emergency_tests()
        self.run_appointment_tests() 
        self.run_information_tests()
        self.run_industry_specific_tests()
        self.run_edge_case_tests()
        
        # Generate summary
        self.print_summary()
    
    def print_summary(self):
        """Print test results summary"""
        print("\n" + "="*60)
        print("📊 TEST SUMMARY")
        print("="*60)
        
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
        
        # Intent accuracy
        intent_tests = [r for r in self.results if r.get("expected_intent") and r.get("status") == "SUCCESS"]
        if intent_tests:
            correct_intents = len([r for r in intent_tests if r.get("intent_match")])
            print(f"Intent Accuracy: {(correct_intents/len(intent_tests)*100):.1f}%")
        
        print(f"\n🔍 Check your LangSmith dashboard for detailed traces:")
        print(f"   https://smith.langchain.com/")
        print(f"   Project: default")
        print(f"   Time range: Last 30 minutes")
        
        # Failed tests details
        if failed > 0:
            print(f"\n❌ Failed Tests:")
            for result in self.results:
                if result.get("status") in ["FAILED", "ERROR"]:
                    print(f"   - {result['test_name']}: {result.get('error', 'Unknown error')}")


def main():
    """Main test runner"""
    tester = VoiceAgentTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()

"""
Comprehensive Home Services Customer Scenario Testing
Tests every scenario a customer would contact our AI system with simulated VAPI/GHL data
"""
import asyncio
import json
import sys
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timedelta
from typing import Dict, List, Any

# Load environment and add src to path
env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from core.ai_reasoning import get_ai_reasoning, ResponseFormat

class HomeServicesScenarioTester:
    """Comprehensive testing of all home services customer scenarios"""
    
    def __init__(self):
        self.ai_reasoning = get_ai_reasoning()
        
        # Simulated customer data (like what GHL would return)
        self.mock_customers = {
            "existing_customer": {
                "customer_id": "CUST_001",
                "first_name": "Sarah",
                "last_name": "Johnson", 
                "email": "sarah.johnson@email.com",
                "phone": "555-123-4567",
                "address": "123 Main St, Nashville, TN 37201",
                "service_history": [
                    {
                        "date": "2024-11-15",
                        "service": "Water heater repair",
                        "status": "completed",
                        "technician": "Mike",
                        "cost": 285.00
                    }
                ],
                "appointments": [
                    {
                        "id": "APT_001",
                        "date": "2025-01-15",
                        "time": "10:00 AM",
                        "service": "Annual HVAC maintenance",
                        "status": "confirmed",
                        "technician": "John"
                    },
                    {
                        "id": "APT_002", 
                        "date": "2025-01-12",
                        "time": "2:00 PM",
                        "service": "Kitchen sink repair",
                        "status": "confirmed"
                    }
                ]
            },
            "new_customer": {
                "customer_id": None,
                "phone": "555-987-6543",
                "service_history": [],
                "appointments": []
            }
        }
        
        # Simulated VAPI call contexts
        self.vapi_contexts = {
            "emergency_call": {
                "call_id": "call_emergency_001",
                "channel": "voice", 
                "timestamp": datetime.now().isoformat(),
                "call_duration": 45,
                "urgency_detected": True
            },
            "routine_call": {
                "call_id": "call_routine_001", 
                "channel": "voice",
                "timestamp": datetime.now().isoformat(),
                "call_duration": 120
            },
            "sms_context": {
                "channel": "sms",
                "timestamp": datetime.now().isoformat(),
                "thread_id": "sms_thread_001"
            }
        }
    
    async def test_emergency_scenarios(self):
        """Test all types of home services emergencies"""
        print("🚨 Testing Emergency Scenarios")
        print("-" * 50)
        
        emergency_scenarios = [
            {
                "category": "Life-Threatening",
                "scenarios": [
                    "I smell gas in my house!",
                    "My basement is flooding with sewage water!",
                    "There's water pouring from my ceiling and electrical sparks!",
                    "My water heater is making loud banging noises and steam is coming out!"
                ],
                "expected_level": "life_threatening",
                "expected_response_time": "immediate",
                "should_route_to": "emergency"
            },
            {
                "category": "Urgent",
                "scenarios": [
                    "My toilet is overflowing all over the floor!",
                    "I have no heat and it's 20 degrees outside",
                    "My AC went out and it's 95 degrees with a newborn baby",
                    "Water is gushing from under my kitchen sink"
                ],
                "expected_level": "urgent",
                "expected_response_time": "within_hour", 
                "should_route_to": "emergency"
            },
            {
                "category": "High Priority",
                "scenarios": [
                    "My water heater is leaking onto the floor",
                    "I have no hot water this morning",
                    "My garbage disposal stopped working and smells terrible",
                    "The toilet won't flush at all"
                ],
                "expected_level": "high_priority",
                "expected_response_time": "same_day",
                "should_route_to": "appointment"
            }
        ]
        
        total_tests = 0
        correct_classifications = 0
        
        for category_data in emergency_scenarios:
            print(f"\n🔥 Testing {category_data['category']} Emergencies:")
            
            for scenario in category_data['scenarios']:
                total_tests += 1
                print(f"   Testing: '{scenario}'")
                
                analysis = await self.ai_reasoning.analyze_message(
                    message=scenario,
                    context={
                        **self.vapi_contexts["emergency_call"],
                        "industry": "plumbing",
                        "customer_data": self.mock_customers["existing_customer"]
                    },
                    response_format=ResponseFormat.STANDARD,
                    analyses_needed={"emergency", "intent", "routing"}
                )
                
                detected_level = analysis.emergency.level.value.lower()
                expected_level = category_data['expected_level'].lower()
                
                print(f"      Expected: {expected_level}")
                print(f"      Detected: {detected_level}")
                print(f"      Confidence: {analysis.emergency.confidence}")
                print(f"      Immediate Response: {analysis.emergency.requires_immediate_response}")
                
                # Check if classification is reasonable (exact match or close)
                level_mapping = {
                    "life_threatening": ["life_threatening", "urgent"],
                    "urgent": ["urgent", "life_threatening", "high_priority"], 
                    "high_priority": ["high_priority", "urgent", "routine"]
                }
                
                if detected_level in level_mapping.get(expected_level, [expected_level]):
                    print(f"      ✅ Acceptable classification")
                    correct_classifications += 1
                else:
                    print(f"      ❌ Poor classification")
        
        accuracy = (correct_classifications / total_tests) * 100
        print(f"\n📊 Emergency Detection Accuracy: {correct_classifications}/{total_tests} ({accuracy:.1f}%)")
        
        return accuracy >= 75
    
    async def test_appointment_scenarios(self):
        """Test all appointment-related scenarios"""
        print("\n🗓️  Testing Appointment Management Scenarios")
        print("-" * 50)
        
        appointment_scenarios = [
            {
                "category": "New Booking",
                "scenarios": [
                    "I need to schedule a service call for next week",
                    "Can someone come look at my dripping faucet?",
                    "I'd like to book an appointment for drain cleaning",
                    "When's the earliest you can come out?"
                ],
                "expected_intent": "appointment_booking",
                "has_existing": False
            },
            {
                "category": "Check Existing", 
                "scenarios": [
                    "What time is my appointment tomorrow?",
                    "When is my next service call?",
                    "Can you remind me what time John is coming?",
                    "What's scheduled for this week?"
                ],
                "expected_intent": "appointment_inquiry",
                "has_existing": True
            },
            {
                "category": "Reschedule/Cancel",
                "scenarios": [
                    "I need to reschedule my 10 AM appointment",
                    "Can we move my Tuesday appointment to Wednesday?",
                    "I need to cancel my service call for tomorrow",
                    "Something came up, can we reschedule for next week?"
                ],
                "expected_intent": "appointment_change",
                "has_existing": True
            }
        ]
        
        total_tests = 0
        correct_classifications = 0
        
        for category_data in appointment_scenarios:
            print(f"\n📅 Testing {category_data['category']}:")
            
            customer = self.mock_customers["existing_customer"] if category_data["has_existing"] else self.mock_customers["new_customer"]
            
            for scenario in category_data['scenarios']:
                total_tests += 1
                print(f"   Testing: '{scenario}'")
                
                analysis = await self.ai_reasoning.analyze_message(
                    message=scenario,
                    context={
                        **self.vapi_contexts["routine_call"],
                        "industry": "plumbing",
                        "customer_data": customer,
                        "appointments": customer.get("appointments", [])
                    },
                    response_format=ResponseFormat.STANDARD
                )
                
                detected_intent = analysis.intent.primary_intent.value.lower()
                expected_intent = category_data['expected_intent'].lower()
                
                print(f"      Expected: {expected_intent}")
                print(f"      Detected: {detected_intent}")
                print(f"      Entities: {analysis.entities}")
                
                # Check intent classification (allow related intents)
                intent_matches = {
                    "appointment_booking": ["appointment_booking", "service_inquiry"],
                    "appointment_inquiry": ["appointment_inquiry", "appointment_booking"], 
                    "appointment_change": ["appointment_change", "appointment_inquiry"]
                }
                
                if any(intent in detected_intent for intent in intent_matches.get(expected_intent, [expected_intent])):
                    print(f"      ✅ Correct intent classification")
                    correct_classifications += 1
                else:
                    print(f"      ❌ Wrong intent classification")
        
        accuracy = (correct_classifications / total_tests) * 100
        print(f"\n📊 Appointment Classification Accuracy: {correct_classifications}/{total_tests} ({accuracy:.1f}%)")
        
        return accuracy >= 75
    
    async def test_contact_info_scenarios(self):
        """Test contact information and address scenarios"""
        print("\n👤 Testing Contact Information Scenarios")
        print("-" * 50)
        
        contact_scenarios = [
            {
                "category": "Information Request",
                "scenarios": [
                    "What address do you have on file for me?",
                    "What's my phone number in your system?", 
                    "What email are you using to contact me?",
                    "Can you verify my contact information?"
                ],
                "expected_intent": "contact_info_request",
                "should_extract": ["address", "phone", "email"]
            },
            {
                "category": "Information Update",
                "scenarios": [
                    "I moved to a new address",
                    "My phone number changed to 555-999-8888",
                    "Please update my email to newemail@test.com",
                    "I need to change my address on file"
                ],
                "expected_intent": "contact_info_update", 
                "should_extract": ["address", "phone", "email", "update"]
            },
            {
                "category": "Delivery/Access Instructions",
                "scenarios": [
                    "The gate code is 1234 to get into the community",
                    "Use the side entrance, front door is broken",
                    "My apartment number is 4B, not 4A",
                    "Please call when you arrive, doorbell doesn't work"
                ],
                "expected_intent": "contact_info_update",
                "should_extract": ["access", "instructions", "notes"]
            }
        ]
        
        total_tests = 0
        correct_classifications = 0
        entity_extractions = 0
        
        for category_data in contact_scenarios:
            print(f"\n📝 Testing {category_data['category']}:")
            
            for scenario in category_data['scenarios']:
                total_tests += 1
                print(f"   Testing: '{scenario}'")
                
                analysis = await self.ai_reasoning.analyze_message(
                    message=scenario,
                    context={
                        "customer_data": self.mock_customers["existing_customer"],
                        "channel": "voice",
                        "industry": "plumbing"
                    },
                    response_format=ResponseFormat.STANDARD
                )
                
                detected_intent = analysis.intent.primary_intent.value.lower()
                expected_intent = category_data['expected_intent'].lower()
                
                print(f"      Expected Intent: {expected_intent}")
                print(f"      Detected Intent: {detected_intent}")
                print(f"      Entities: {analysis.entities}")
                
                # Check intent
                if expected_intent in detected_intent or any(word in detected_intent for word in expected_intent.split('_')):
                    print(f"      ✅ Correct intent")
                    correct_classifications += 1
                else:
                    print(f"      ❌ Wrong intent")
                
                # Check entity extraction
                entities_found = 0
                for should_extract in category_data['should_extract']:
                    if any(should_extract in str(analysis.entities).lower() or 
                          should_extract in analysis.one_line_summary.lower()
                          for should_extract in [should_extract]):
                        entities_found += 1
                
                if entities_found > 0:
                    entity_extractions += 1
                    print(f"      ✅ Extracted relevant entities")
                else:
                    print(f"      ⚠️  No relevant entities extracted")
        
        intent_accuracy = (correct_classifications / total_tests) * 100
        entity_accuracy = (entity_extractions / total_tests) * 100
        
        print(f"\n📊 Contact Info Intent Accuracy: {correct_classifications}/{total_tests} ({intent_accuracy:.1f}%)")
        print(f"📊 Entity Extraction Rate: {entity_extractions}/{total_tests} ({entity_accuracy:.1f}%)")
        
        return intent_accuracy >= 75 and entity_accuracy >= 60
    
    async def test_service_inquiry_scenarios(self):
        """Test service and business inquiries"""
        print("\n🔧 Testing Service Inquiry Scenarios") 
        print("-" * 50)
        
        service_scenarios = [
            {
                "category": "Service Questions",
                "scenarios": [
                    "What services do you offer?",
                    "Do you do water heater installations?",
                    "Can you fix garbage disposals?",
                    "Do you work on commercial properties?"
                ],
                "expected_intent": "service_inquiry"
            },
            {
                "category": "Pricing Questions",
                "scenarios": [
                    "How much does drain cleaning cost?",
                    "What's your hourly rate?",
                    "Do you give free estimates?",
                    "What does a water heater replacement cost?"
                ],
                "expected_intent": "pricing_inquiry"
            },
            {
                "category": "Business Info",
                "scenarios": [
                    "What are your hours?",
                    "Do you work weekends?",
                    "What area do you service?",
                    "Do you accept credit cards?"
                ],
                "expected_intent": "business_info"
            }
        ]
        
        total_tests = 0
        correct_classifications = 0
        
        for category_data in service_scenarios:
            print(f"\n💼 Testing {category_data['category']}:")
            
            for scenario in category_data['scenarios']:
                total_tests += 1
                print(f"   Testing: '{scenario}'")
                
                analysis = await self.ai_reasoning.analyze_message(
                    message=scenario,
                    context={
                        "channel": "voice",
                        "industry": "plumbing",
                        "customer_data": self.mock_customers["new_customer"]
                    },
                    response_format=ResponseFormat.MINIMAL  # Faster for simple classification
                )
                
                detected_intent = analysis.intent.primary_intent.value.lower()
                expected_intent = category_data['expected_intent'].lower()
                
                print(f"      Expected: {expected_intent}")
                print(f"      Detected: {detected_intent}")
                
                # Allow related intents
                if (expected_intent in detected_intent or 
                    any(word in detected_intent for word in expected_intent.split('_'))):
                    print(f"      ✅ Correct classification")
                    correct_classifications += 1
                else:
                    print(f"      ❌ Wrong classification")
        
        accuracy = (correct_classifications / total_tests) * 100
        print(f"\n📊 Service Inquiry Accuracy: {correct_classifications}/{total_tests} ({accuracy:.1f}%)")
        
        return accuracy >= 75
    
    async def test_complex_multi_intent_scenarios(self):
        """Test complex scenarios with multiple intents"""
        print("\n🧩 Testing Complex Multi-Intent Scenarios")
        print("-" * 50)
        
        complex_scenarios = [
            {
                "message": "Hi, this is Sarah Johnson at 555-123-4567. My toilet is overflowing and I need someone out today. What's your emergency rate?",
                "expected_primary": "emergency",
                "expected_secondary": ["appointment_booking", "pricing_inquiry"],
                "should_extract": ["name", "phone", "issue", "urgency"]
            },
            {
                "message": "I need to reschedule my Tuesday appointment because I'll be out of town. Also, can you check what services are covered under my warranty?",
                "expected_primary": "appointment_change", 
                "expected_secondary": ["service_inquiry"],
                "should_extract": ["date", "reason", "warranty"]
            },
            {
                "message": "The repair you did last month didn't fix the problem and it's leaking again. I want to schedule someone to come back out and also need to know if this is covered.",
                "expected_primary": "complaint",
                "expected_secondary": ["appointment_booking", "service_inquiry"],
                "should_extract": ["previous_service", "recurring_issue", "warranty"]
            }
        ]
        
        success_count = 0
        
        for i, scenario in enumerate(complex_scenarios, 1):
            print(f"\n🧠 Complex Scenario {i}:")
            print(f"   Message: '{scenario['message']}'")
            
            analysis = await self.ai_reasoning.analyze_message(
                message=scenario['message'],
                context={
                    "customer_data": self.mock_customers["existing_customer"],
                    "channel": "voice",
                    "industry": "plumbing"
                },
                response_format=ResponseFormat.FULL  # Get all details
            )
            
            print(f"   Primary Intent: {analysis.intent.primary_intent.value}")
            print(f"   Secondary Intents: {[intent.value for intent in analysis.intent.secondary_intents]}")
            print(f"   Entities: {analysis.entities}")
            print(f"   Emergency Level: {analysis.emergency.level.value}")
            print(f"   Summary: {analysis.one_line_summary}")
            
            # Check primary intent
            primary_correct = scenario['expected_primary'].lower() in analysis.intent.primary_intent.value.lower()
            
            # Check secondary intents
            secondary_intents = [intent.value.lower() for intent in analysis.intent.secondary_intents]
            secondary_correct = any(expected.lower() in ' '.join(secondary_intents) 
                                  for expected in scenario.get('expected_secondary', []))
            
            # Check entity extraction
            entities_str = str(analysis.entities).lower() + analysis.one_line_summary.lower()
            entities_correct = sum(1 for should_extract in scenario.get('should_extract', [])
                                 if should_extract.lower() in entities_str) >= 2
            
            if primary_correct:
                print(f"   ✅ Primary intent correct")
            else:
                print(f"   ❌ Primary intent wrong")
            
            if secondary_correct or not scenario.get('expected_secondary'):
                print(f"   ✅ Secondary intents acceptable")
            else:
                print(f"   ❌ Secondary intents missing")
            
            if entities_correct:
                print(f"   ✅ Good entity extraction")
                
            # Overall success if primary is right and at least 1 other criteria
            if primary_correct and (secondary_correct or entities_correct):
                success_count += 1
                print(f"   🎉 Overall: SUCCESS")
            else:
                print(f"   ❌ Overall: NEEDS IMPROVEMENT")
        
        accuracy = (success_count / len(complex_scenarios)) * 100
        print(f"\n📊 Complex Scenario Success Rate: {success_count}/{len(complex_scenarios)} ({accuracy:.1f}%)")
        
        return accuracy >= 70

async def main():
    """Run comprehensive home services scenario testing"""
    print("🏠 COMPREHENSIVE HOME SERVICES CUSTOMER SCENARIO TESTING")
    print("=" * 80)
    
    tester = HomeServicesScenarioTester()
    
    # Run all test categories
    test_results = []
    
    print("Testing all scenarios a home services customer would contact our AI system...")
    
    test_results.append(await tester.test_emergency_scenarios())
    test_results.append(await tester.test_appointment_scenarios()) 
    test_results.append(await tester.test_contact_info_scenarios())
    test_results.append(await tester.test_service_inquiry_scenarios())
    test_results.append(await tester.test_complex_multi_intent_scenarios())
    
    # Final summary
    passed_tests = sum(test_results)
    total_tests = len(test_results)
    overall_success_rate = (passed_tests / total_tests) * 100
    
    print("\n" + "=" * 80)
    print("📊 COMPREHENSIVE TEST RESULTS")
    print("=" * 80)
    print(f"🚨 Emergency Scenarios: {'✅ PASSED' if test_results[0] else '❌ NEEDS WORK'}")
    print(f"🗓️  Appointment Management: {'✅ PASSED' if test_results[1] else '❌ NEEDS WORK'}")
    print(f"👤 Contact Information: {'✅ PASSED' if test_results[2] else '❌ NEEDS WORK'}")
    print(f"🔧 Service Inquiries: {'✅ PASSED' if test_results[3] else '❌ NEEDS WORK'}")
    print(f"🧩 Complex Multi-Intent: {'✅ PASSED' if test_results[4] else '❌ NEEDS WORK'}")
    
    print(f"\n🎯 Overall Success Rate: {passed_tests}/{total_tests} ({overall_success_rate:.1f}%)")
    
    if overall_success_rate >= 80:
        print("🎉 EXCELLENT: AI system is ready for production home services use!")
    elif overall_success_rate >= 70:
        print("✅ GOOD: AI system handles most scenarios well, minor improvements needed")
    else:
        print("⚠️  NEEDS IMPROVEMENT: AI system requires optimization before production")
    
    return overall_success_rate >= 70

if __name__ == "__main__":
    asyncio.run(main())
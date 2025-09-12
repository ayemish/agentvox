"""
Test AI Reasoning Service with Real GHL Data via VAPI Endpoints
Uses the working GHL integration to test AI analysis of real appointment/contact data
"""
import json
import requests
import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment and add src to path
env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from core.ai_reasoning import get_ai_reasoning, ResponseFormat

class RealGHLAITester:
    """Test AI reasoning with real GHL data via working endpoints"""
    
    def __init__(self):
        self.base_url = "https://voice-agent-platform-production.up.railway.app/webhooks/vapi/function-call"
        self.test_contact_id = "MwsTWCWiZbrDfS2QPPBt"  # Hanson's working contact
        self.ai_reasoning = get_ai_reasoning()
    
    def get_real_contact_data(self):
        """Get real contact data from GHL via VAPI endpoint"""
        payload = {
            "message": {
                "type": "function_call",
                "toolCalls": [{
                    "id": "test_get_contact",
                    "type": "function", 
                    "function": {
                        "name": "get_contact_info",
                        "arguments": json.dumps({"phone": "2025400350"})
                    }
                }]
            }
        }
        
        try:
            response = requests.post(self.base_url, json=payload, timeout=30)
            if response.status_code == 200:
                data = response.json()
                if "results" in data and data["results"]:
                    result_str = data["results"][0]["result"]
                    return json.loads(result_str)["contact"]
            return None
        except Exception as e:
            print(f"Error getting contact data: {e}")
            return None
    
    def get_real_appointments(self):
        """Get real appointment data from GHL via VAPI endpoint"""
        payload = {
            "message": {
                "type": "function_call",
                "toolCalls": [{
                    "id": "test_get_appointments",
                    "type": "function",
                    "function": {
                        "name": "get_customer_appointments", 
                        "arguments": json.dumps({"phone": "2025400350"})
                    }
                }]
            }
        }
        
        try:
            response = requests.post(self.base_url, json=payload, timeout=30)
            if response.status_code == 200:
                data = response.json()
                if "results" in data and data["results"]:
                    result_str = data["results"][0]["result"] 
                    return json.loads(result_str)["appointments"]
            return []
        except Exception as e:
            print(f"Error getting appointments: {e}")
            return []
    
    async def test_real_appointment_scenarios(self):
        """Test AI reasoning with real appointment data"""
        print("🗓️  Testing AI Analysis with Real GHL Appointments")
        print("-" * 60)
        
        # Get real appointment data
        appointments = self.get_real_appointments()
        
        if not appointments:
            print("❌ No real appointments found")
            return False
            
        print(f"✅ Found {len(appointments)} real appointments:")
        for apt in appointments:
            print(f"   - {apt['date']} {apt['time']}: {apt['service']} ({apt['status']})")
        
        # Test messages that reference real appointments
        test_scenarios = [
            {
                "message": "What time is my appointment today?",
                "expected_intent": ["appointment_inquiry", "appointment"],
                "should_find_today": True
            },
            {
                "message": "I need to reschedule my 2 PM appointment", 
                "expected_intent": ["appointment_change", "appointment"],
                "should_find_time": True
            },
            {
                "message": "Cancel my confirmed appointment",
                "expected_intent": ["appointment_change", "appointment"],
                "should_be_urgent": False
            }
        ]
        
        success_count = 0
        
        for i, scenario in enumerate(test_scenarios, 1):
            message = scenario["message"]
            print(f"\n🧠 Test {i}: Analyzing '{message}'")
            
            # Test AI reasoning with real appointment context
            analysis = await self.ai_reasoning.analyze_message(
                message=message,
                context={
                    "customer_appointments": appointments,
                    "customer_data": {"name": "Hanson", "phone": "2025400350"},
                    "industry": "service"
                },
                response_format=ResponseFormat.STANDARD
            )
            
            print(f"   Intent: {analysis.intent.primary_intent.value}")
            print(f"   Urgency: {analysis.intent.urgency_level}")
            print(f"   Entities: {analysis.entities}")
            print(f"   Summary: {analysis.one_line_summary}")
            
            # Check if AI correctly identified appointment-related intent
            intent_correct = any(expected in analysis.intent.primary_intent.value.lower() 
                               for expected in scenario["expected_intent"])
            
            if intent_correct:
                print(f"   ✅ Correctly identified appointment intent")
                success_count += 1
            else:
                print(f"   ❌ Expected {scenario['expected_intent']}, got {analysis.intent.primary_intent.value}")
        
        accuracy = (success_count / len(test_scenarios)) * 100
        print(f"\n📊 Real Appointment Analysis Accuracy: {success_count}/{len(test_scenarios)} ({accuracy:.1f}%)")
        
        return accuracy >= 70
    
    async def test_real_contact_scenarios(self):
        """Test AI reasoning with real contact information"""
        print("\n👤 Testing AI Analysis with Real GHL Contact Data")
        print("-" * 60)
        
        # Get real contact data
        contact = self.get_real_contact_data()
        
        if not contact:
            print("❌ No real contact data found")
            return False
            
        print(f"✅ Real contact data:")
        print(f"   Name: {contact.get('first_name', '')} {contact.get('last_name', '')}")
        print(f"   Email: {contact.get('email', 'None')}")
        print(f"   Phone: {contact.get('phone', 'None')}")
        print(f"   Address: {contact.get('address', 'None')}")
        
        # Test messages that should work with real contact info
        test_scenarios = [
            {
                "message": f"Hi, this is {contact.get('first_name', 'John')} calling",
                "should_extract_name": True,
                "expected_intent": ["general_inquiry"]
            },
            {
                "message": "What address do you have on file?",
                "expected_intent": ["contact_info_request"],
                "should_reference_address": True
            },
            {
                "message": "I moved to a new address",
                "expected_intent": ["contact_info_update"],
                "should_update_info": True
            }
        ]
        
        success_count = 0
        
        for i, scenario in enumerate(test_scenarios, 1):
            message = scenario["message"]
            print(f"\n🧠 Test {i}: Analyzing '{message}'")
            
            analysis = await self.ai_reasoning.analyze_message(
                message=message,
                context={
                    "contact_data": contact,
                    "customer_id": self.test_contact_id,
                    "industry": "service"
                },
                response_format=ResponseFormat.STANDARD
            )
            
            print(f"   Intent: {analysis.intent.primary_intent.value}")
            print(f"   Entities: {analysis.entities}")
            print(f"   Summary: {analysis.one_line_summary}")
            
            # Check intent classification
            intent_correct = any(expected in analysis.intent.primary_intent.value.lower()
                               for expected in scenario["expected_intent"])
            
            # Check entity extraction for name
            name_extracted = False
            if scenario.get("should_extract_name") and contact.get('first_name'):
                name_extracted = (contact['first_name'].lower() in str(analysis.entities).lower() or
                                contact['first_name'].lower() in analysis.one_line_summary.lower())
            
            if intent_correct:
                print(f"   ✅ Correct intent classification")
                success_count += 1
            else:
                print(f"   ❌ Wrong intent: expected {scenario['expected_intent']}")
            
            if scenario.get("should_extract_name"):
                if name_extracted:
                    print(f"   ✅ Correctly extracted name")
                else:
                    print(f"   ⚠️  Should have extracted name: {contact.get('first_name')}")
        
        accuracy = (success_count / len(test_scenarios)) * 100
        print(f"\n📊 Real Contact Analysis Accuracy: {success_count}/{len(test_scenarios)} ({accuracy:.1f}%)")
        
        return accuracy >= 70

async def main():
    """Run all tests with real GHL data"""
    print("🚀 Testing AI Reasoning Service with Real GHL Data")
    print("=" * 70)
    
    tester = RealGHLAITester()
    
    # Run tests
    appointment_success = await tester.test_real_appointment_scenarios()
    contact_success = await tester.test_real_contact_scenarios()
    
    # Summary
    tests_passed = sum([appointment_success, contact_success])
    total_tests = 2
    
    print("\n" + "=" * 70)
    print(f"📊 Real GHL Data AI Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("🎉 SUCCESS: AI reasoning service works excellently with real GHL data!")
        print("✅ Production ready for voice agent platform")
    else:
        print("⚠️  Some tests failed with real data")
    
    return tests_passed == total_tests

if __name__ == "__main__":
    asyncio.run(main())
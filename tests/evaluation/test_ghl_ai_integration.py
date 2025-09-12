"""
Test AI Reasoning Service with Real GHL Data
Validates that our AI reasoning works with actual GHL contacts and appointments
"""
import asyncio
import json
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment and add src to path
env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)
    print(f"✅ Loaded environment from {env_path}")

sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from core.ai_reasoning import get_ai_reasoning, ResponseFormat
from integrations.ghl_integration import GHLIntegration
from core.crm_config import get_crm_config

class GHLAIIntegrationTester:
    """Test AI reasoning service with real GHL data"""
    
    def __init__(self):
        self.ai_reasoning = get_ai_reasoning()
        
        # Initialize GHL integration
        self.ghl_config = get_crm_config("ghl", "tennessee_standard")
        self.ghl_integration = GHLIntegration(self.ghl_config)
        
        # Known test contact from the existing test suite
        self.test_contact_id = "MwsTWCWiZbrDfS2QPPBt"  # Hanson's contact
        self.test_phone = "2025400350"
    
    async def test_appointment_analysis_with_real_data(self):
        """Test appointment analysis using real GHL appointment data"""
        print("🗓️  Testing Appointment Analysis with Real GHL Data")
        print("-" * 60)
        
        try:
            # Authenticate with GHL
            auth_success = await self.ghl_integration.authenticate()
            if not auth_success:
                print("❌ Failed to authenticate with GHL")
                return False
            
            print("✅ GHL authentication successful")
            
            # Get real appointments from GHL
            appointments = await self.ghl_integration.get_contact_appointments(self.test_contact_id)
            print(f"📊 Found {len(appointments)} appointments in GHL")
            
            if not appointments:
                print("⚠️  No appointments found, testing with simulated appointment messages")
                test_messages = [
                    "I need to reschedule my appointment for tomorrow",
                    "What time is my appointment next Tuesday?",
                    "Can I book an appointment for next week?"
                ]
            else:
                # Create test messages based on real appointment data
                print(f"📝 Sample appointment: {json.dumps(appointments[0], indent=2)}")
                
                test_messages = [
                    f"What time is my appointment tomorrow?",
                    f"I need to reschedule my appointment",
                    f"Can you confirm my appointment details?"
                ]
            
            # Test AI reasoning with appointment-related messages
            for i, message in enumerate(test_messages, 1):
                print(f"\n🧠 Test {i}: Analyzing '{message}'")
                
                analysis = await self.ai_reasoning.analyze_message(
                    message=message,
                    context={
                        "customer_id": self.test_contact_id,
                        "appointments": appointments[:1] if appointments else [],
                        "industry": "plumbing"
                    },
                    response_format=ResponseFormat.STANDARD,
                    analyses_needed={"intent", "sentiment", "emergency"}
                )
                
                print(f"   Intent: {analysis.intent.primary_intent.value} (confidence: {analysis.intent.confidence})")
                print(f"   Urgency: {analysis.intent.urgency_level}")
                print(f"   Emergency Level: {analysis.emergency.level.value}")
                print(f"   Sentiment: {analysis.sentiment.sentiment}")
                print(f"   Summary: {analysis.one_line_summary}")
                
                # Validate that analysis makes sense
                if "appointment" in message.lower():
                    if "appointment" not in analysis.intent.primary_intent.value.lower():
                        print(f"   ⚠️  Expected appointment intent, got {analysis.intent.primary_intent.value}")
                    else:
                        print(f"   ✅ Correctly identified appointment intent")
            
            await self.ghl_integration.close()
            return True
            
        except Exception as e:
            print(f"❌ Error testing appointment analysis: {e}")
            return False
    
    async def test_contact_analysis_with_real_data(self):
        """Test contact information analysis using real GHL contact data"""
        print("\n👤 Testing Contact Analysis with Real GHL Data")
        print("-" * 60)
        
        try:
            # Authenticate with GHL
            auth_success = await self.ghl_integration.authenticate()
            if not auth_success:
                print("❌ Failed to authenticate with GHL")
                return False
            
            # Get real contact data
            contact = await self.ghl_integration.get_contact(self.test_contact_id)
            
            if not contact:
                print(f"❌ Could not retrieve contact {self.test_contact_id}")
                return False
            
            print(f"✅ Retrieved contact: {contact.get('firstName', 'Unknown')} {contact.get('lastName', '')}")
            print(f"📧 Email: {contact.get('email', 'None')}")
            print(f"📱 Phone: {contact.get('phone', 'None')}")
            
            # Test messages that reference contact information
            test_messages = [
                "What address do you have on file for me?",
                "I need to update my phone number",
                "What email address are you using to contact me?",
                f"Hi, this is {contact.get('firstName', 'John')} calling about my service"
            ]
            
            # Test AI reasoning with contact-related messages
            for i, message in enumerate(test_messages, 1):
                print(f"\n🧠 Test {i}: Analyzing '{message}'")
                
                analysis = await self.ai_reasoning.analyze_message(
                    message=message,
                    context={
                        "customer_id": self.test_contact_id,
                        "contact_data": contact,
                        "industry": "plumbing"
                    },
                    response_format=ResponseFormat.STANDARD,
                    analyses_needed={"intent", "entities"}
                )
                
                print(f"   Intent: {analysis.intent.primary_intent.value}")
                print(f"   Entities: {analysis.entities}")
                print(f"   Summary: {analysis.one_line_summary}")
                
                # Validate entity extraction
                if contact.get('firstName') and contact['firstName'].lower() in message.lower():
                    if 'name' in analysis.entities or contact['firstName'] in str(analysis.entities):
                        print(f"   ✅ Correctly extracted name from message")
                    else:
                        print(f"   ⚠️  Should have extracted name: {contact['firstName']}")
            
            await self.ghl_integration.close()
            return True
            
        except Exception as e:
            print(f"❌ Error testing contact analysis: {e}")
            return False
    
    async def test_emergency_detection_scenarios(self):
        """Test emergency detection with plumbing-specific scenarios"""
        print("\n🚨 Testing Emergency Detection Scenarios")
        print("-" * 60)
        
        emergency_scenarios = [
            # Should be LIFE_THREATENING
            ("I smell gas in my house!", "life_threatening"),
            ("My basement is flooding with sewage!", "life_threatening"),
            ("Water is pouring from my ceiling!", "urgent"),
            
            # Should be URGENT
            ("My toilet is overflowing everywhere!", "urgent"),
            ("No water pressure in the whole house", "urgent"),
            
            # Should be HIGH_PRIORITY  
            ("My water heater is leaking", "high_priority"),
            ("Kitchen sink won't drain", "high_priority"),
            
            # Should be ROUTINE
            ("Schedule maintenance check", "routine"),
            ("What are your rates?", "routine")
        ]
        
        correct_predictions = 0
        total_tests = len(emergency_scenarios)
        
        for i, (message, expected_level) in enumerate(emergency_scenarios, 1):
            print(f"\n🧠 Test {i}: '{message}'")
            
            analysis = await self.ai_reasoning.analyze_message(
                message=message,
                context={"industry": "plumbing"},
                response_format=ResponseFormat.MINIMAL,
                analyses_needed={"emergency", "intent"}
            )
            
            actual_level = analysis.emergency.level.value.lower()
            print(f"   Expected: {expected_level}")
            print(f"   Actual: {actual_level}")
            print(f"   Reasoning: {analysis.emergency.reasoning}")
            
            if actual_level == expected_level:
                print(f"   ✅ Correct prediction")
                correct_predictions += 1
            else:
                print(f"   ❌ Incorrect prediction")
        
        accuracy = (correct_predictions / total_tests) * 100
        print(f"\n📊 Emergency Detection Accuracy: {correct_predictions}/{total_tests} ({accuracy:.1f}%)")
        
        return accuracy >= 70  # 70% threshold for success

async def run_ghl_ai_integration_tests():
    """Run all GHL + AI integration tests"""
    print("🚀 Starting GHL + AI Integration Tests")
    print("=" * 60)
    
    tester = GHLAIIntegrationTester()
    results = []
    
    # Run tests
    results.append(await tester.test_appointment_analysis_with_real_data())
    results.append(await tester.test_contact_analysis_with_real_data()) 
    results.append(await tester.test_emergency_detection_scenarios())
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print("\n" + "=" * 60)
    print(f"📊 GHL + AI Integration Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! AI reasoning service works well with real GHL data.")
    else:
        print("⚠️  Some tests failed. AI reasoning service may need improvements.")
    
    return passed == total

if __name__ == "__main__":
    success = asyncio.run(run_ghl_ai_integration_tests())
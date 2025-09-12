"""
Quick Home Services Scenario Test
Tests key customer scenarios with simulated data in under 1 minute
"""
import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

sys.path.append(str(Path(__file__).parent.parent.parent / "src"))

from core.ai_reasoning import get_ai_reasoning, ResponseFormat

async def quick_scenario_test():
    """Test key scenarios quickly"""
    print("🏠 Quick Home Services Scenario Test")
    print("=" * 50)
    
    ai_reasoning = get_ai_reasoning()
    
    # Key scenarios to test
    test_cases = [
        {
            "message": "My basement is flooding from a burst pipe!",
            "expected_intent": "emergency",
            "expected_emergency": ["urgent", "life_threatening"],
            "category": "Emergency"
        },
        {
            "message": "What time is my appointment tomorrow?", 
            "expected_intent": "appointment",
            "expected_emergency": ["routine"],
            "category": "Appointment Inquiry"
        },
        {
            "message": "I need to update my address",
            "expected_intent": "contact_info_update",
            "expected_emergency": ["routine"],
            "category": "Contact Update"
        },
        {
            "message": "How much does drain cleaning cost?",
            "expected_intent": "pricing_inquiry", 
            "expected_emergency": ["routine"],
            "category": "Service Question"
        },
        {
            "message": "Hi, this is Sarah at 555-1234. My toilet is clogged and overflowing. Can someone come today?",
            "expected_intent": "emergency",
            "expected_emergency": ["urgent"],
            "category": "Complex Emergency"
        }
    ]
    
    success_count = 0
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧠 Test {i} ({test_case['category']}): '{test_case['message']}'")
        
        try:
            analysis = await ai_reasoning.analyze_message(
                message=test_case['message'],
                context={
                    "industry": "plumbing",
                    "channel": "voice"
                },
                response_format=ResponseFormat.MINIMAL  # Fast
            )
            
            intent = analysis.intent.primary_intent.value.lower()
            emergency = analysis.emergency.level.value.lower()
            
            print(f"   Intent: {intent}")
            print(f"   Emergency: {emergency}")
            print(f"   Summary: {analysis.one_line_summary}")
            
            # Check if results are reasonable
            intent_ok = any(expected in intent for expected in test_case['expected_intent'].split('_'))
            emergency_ok = emergency in test_case['expected_emergency']
            
            if intent_ok:
                print(f"   ✅ Intent classification correct")
                success_count += 1
            else:
                print(f"   ❌ Intent classification wrong")
                
            if emergency_ok:
                print(f"   ✅ Emergency level appropriate")
            else:
                print(f"   ⚠️  Emergency level: expected {test_case['expected_emergency']}, got {emergency}")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
    
    accuracy = (success_count / len(test_cases)) * 100
    print(f"\n📊 Quick Test Results: {success_count}/{len(test_cases)} ({accuracy:.1f}%)")
    
    if accuracy >= 80:
        print("🎉 AI reasoning service is working excellently!")
    elif accuracy >= 60:
        print("✅ AI reasoning service is working well")
    else:
        print("⚠️  AI reasoning service needs improvement")
        
    return accuracy >= 60

if __name__ == "__main__":
    success = asyncio.run(quick_scenario_test())
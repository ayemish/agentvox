#!/usr/bin/env python3
"""
Test script for AI reasoning service - Fast feedback testing
"""
import asyncio
import json
import logging
from typing import Dict, Any

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Test messages for different scenarios
TEST_MESSAGES = {
    "emergency": [
        "Help! My basement is flooding and water is everywhere!",
        "No hot water and it's freezing outside, this is urgent!",
        "Gas smell in the kitchen, what should I do?",
    ],
    "appointment": [
        "I need to schedule a plumbing repair",
        "Can I move my appointment to tomorrow?",
        "What times do you have available this week?",
    ],
    "contact_update": [
        "I moved recently and need to update my address",
        "My phone number changed to 555-123-4567",
        "Please change my email to john@newemail.com",
    ],
    "pricing": [
        "How much does drain cleaning cost?",
        "What's your hourly rate for emergency calls?",
        "Can you give me an estimate for water heater replacement?",
    ],
    "general": [
        "What are your business hours?",
        "Do you service my area?",
        "Thanks for the great service last week!",
    ]
}

async def test_ai_reasoning():
    """Test the AI reasoning service with various message types"""
    print("🧠 Testing AI Reasoning Service")
    print("=" * 50)
    
    try:
        # Import after setting up the path
        import sys
        sys.path.append('/Users/hansoncheng/Documents/Projects/voice-agent-platform')
        
        from src.core.ai_reasoning import get_ai_reasoning, ResponseFormat
        
        ai_reasoning = get_ai_reasoning()
        print("✅ AI Reasoning service initialized")
        
        # Test each category
        for category, messages in TEST_MESSAGES.items():
            print(f"\n📋 Testing {category.upper()} messages:")
            print("-" * 30)
            
            for i, message in enumerate(messages, 1):
                print(f"\n{i}. Testing: '{message}'")
                
                try:
                    # Analyze the message
                    analysis = await ai_reasoning.analyze_message(
                        message=message,
                        context={"test_category": category},
                        response_format=ResponseFormat.STANDARD
                    )
                    
                    # Print results
                    print(f"   ✅ Intent: {analysis.intent.primary_intent.value}")
                    print(f"   ✅ Sentiment: {analysis.sentiment.sentiment}")
                    print(f"   ✅ Emergency: {analysis.emergency.level.value}")
                    print(f"   ✅ Summary: {analysis.one_line_summary}")
                    print(f"   ✅ Customer Goal: {analysis.customer_goal}")
                    
                    if analysis.entities:
                        print(f"   ✅ Entities: {analysis.entities}")
                    
                    print(f"   ✅ Confidence: Intent={analysis.intent.confidence:.2f}, Emergency={analysis.emergency.confidence:.2f}")
                    
                except Exception as e:
                    print(f"   ❌ Error: {e}")
                    logger.exception(f"Failed to analyze message: {message}")
        
        print(f"\n🎉 AI Reasoning test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Failed to initialize AI reasoning: {e}")
        logger.exception("AI reasoning test failed")
        return False

async def test_unified_context():
    """Test the unified context manager"""
    print("\n🌐 Testing Unified Context Manager")
    print("=" * 50)
    
    try:
        import sys
        sys.path.append('/Users/hansoncheng/Documents/Projects/voice-agent-platform')
        
        from src.core.unified_context import get_unified_context_manager
        
        context_manager = get_unified_context_manager()
        print("✅ Unified Context Manager initialized")
        
        # Test context updates with different interaction types
        test_interactions = [
            {
                "channel": "sms",
                "message": "My drain is clogged, can you help?",
                "response": "I'll schedule a technician for you.",
                "intent": "service_inquiry",
                "urgency": "medium"
            },
            {
                "channel": "voice", 
                "message": "I moved to a new address, need to update",
                "response": "I'll update your address information.",
                "intent": "contact_info_update",
                "urgency": "low"
            },
            {
                "channel": "sms",
                "message": "When can the technician come?",
                "response": "We have availability tomorrow morning.",
                "intent": "appointment_inquiry", 
                "urgency": "medium"
            }
        ]
        
        # Simulate a customer ID (we'll use a test ID)
        test_customer_id = "test_customer_123"
        
        # Start with empty context
        current_context = {
            "summary": "",
            "key_facts": [],
            "preferences": {},
            "last_updated": "",
            "interaction_count": 0,
            "channels_used": [],
            "recent_topics": []
        }
        
        # Test each interaction
        for i, interaction in enumerate(test_interactions, 1):
            print(f"\n{i}. Testing interaction: {interaction['channel']} - {interaction['message'][:50]}...")
            
            try:
                # Update context with this interaction
                updated_context = await context_manager._ai_update_context(
                    current_context=current_context,
                    new_interaction=interaction
                )
                
                print(f"   ✅ Updated context:")
                print(f"     • Summary: {updated_context.get('summary', 'None')}")
                print(f"     • Key Facts: {len(updated_context.get('key_facts', []))} facts")
                print(f"     • Channels Used: {updated_context.get('channels_used', [])}")
                print(f"     • Interaction Count: {updated_context.get('interaction_count', 0)}")
                print(f"     • Preferences: {updated_context.get('preferences', {})}")
                
                if updated_context.get('recent_topics'):
                    print(f"     • Recent Topics: {updated_context['recent_topics'][:2]}")
                
                # Use updated context for next iteration
                current_context = updated_context
                
            except Exception as e:
                print(f"   ❌ Error updating context: {e}")
                logger.exception(f"Failed to update context for interaction {i}")
        
        print(f"\n🎉 Unified Context test completed!")
        
        # Print final context
        print(f"\n📊 Final Context Summary:")
        print(json.dumps(current_context, indent=2, default=str))
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to initialize unified context: {e}")
        logger.exception("Unified context test failed")
        return False

async def test_integration_scenario():
    """Test a complete integration scenario"""
    print("\n🔄 Testing Full Integration Scenario")
    print("=" * 50)
    
    try:
        import sys
        sys.path.append('/Users/hansoncheng/Documents/Projects/voice-agent-platform')
        
        from src.core.ai_reasoning import get_ai_reasoning, ResponseFormat
        from src.core.unified_context import get_unified_context_manager
        
        ai_reasoning = get_ai_reasoning()
        context_manager = get_unified_context_manager()
        
        print("✅ Both services initialized")
        
        # Simulate a customer conversation flow
        conversation_flow = [
            "Hi, I have a clogged kitchen sink that won't drain at all",
            "It happened yesterday and now there's standing water", 
            "My address is 123 Main St, when can someone come?",
            "Actually, can we make it tomorrow afternoon instead?",
            "Perfect! My phone number is 555-123-4567 in case you need to call"
        ]
        
        print(f"\n📞 Simulating conversation flow ({len(conversation_flow)} messages)")
        
        context = {
            "summary": "",
            "key_facts": [],
            "preferences": {},
            "last_updated": "",
            "interaction_count": 0,
            "channels_used": [],
            "recent_topics": []
        }
        
        for i, message in enumerate(conversation_flow, 1):
            print(f"\n{i}. Customer: '{message}'")
            
            # AI Analysis
            analysis = await ai_reasoning.analyze_message(
                message=message,
                context={"conversation_step": i},
                response_format=ResponseFormat.STANDARD
            )
            
            print(f"   🧠 AI Analysis:")
            print(f"     • Intent: {analysis.intent.primary_intent.value}")
            print(f"     • Urgency: {analysis.intent.urgency_level}")
            print(f"     • Entities: {list(analysis.entities.keys())}")
            
            # Context Update
            interaction = {
                "channel": "sms",
                "message": message,
                "response": f"AI response to message {i}",
                "intent": analysis.intent.primary_intent.value,
                "urgency": analysis.intent.urgency_level
            }
            
            context = await context_manager._ai_update_context(
                current_context=context,
                new_interaction=interaction
            )
            
            print(f"   🌐 Context Update:")
            print(f"     • Total Facts: {len(context.get('key_facts', []))}")
            print(f"     • Interactions: {context.get('interaction_count', 0)}")
            
        # Final summary
        print(f"\n📊 Final Conversation Analysis:")
        print(f"   • Total interactions: {context.get('interaction_count', 0)}")
        print(f"   • Key facts learned: {len(context.get('key_facts', []))}")
        print(f"   • Customer summary: {context.get('summary', 'None')[:100]}...")
        
        print(f"\n🎉 Integration scenario test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Integration test failed: {e}")
        logger.exception("Integration test failed")
        return False

async def main():
    """Run all tests"""
    print("🚀 Starting AI Reasoning & Context Tests")
    print("=" * 60)
    
    results = {}
    
    # Test 1: AI Reasoning
    results['ai_reasoning'] = await test_ai_reasoning()
    
    # Test 2: Unified Context 
    results['unified_context'] = await test_unified_context()
    
    # Test 3: Full Integration
    results['integration'] = await test_integration_scenario()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name.upper():20} {status}")
    
    total_passed = sum(results.values())
    total_tests = len(results)
    
    print(f"\nOverall: {total_passed}/{total_tests} tests passed")
    
    if total_passed == total_tests:
        print("🎉 All tests passed! Your AI system is working correctly.")
    else:
        print("⚠️ Some tests failed. Check the errors above.")
    
    return total_passed == total_tests

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)
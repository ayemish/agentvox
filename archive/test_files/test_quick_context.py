#!/usr/bin/env python3
"""
Quick test for unified context with real database connection
"""
import asyncio
import logging
import json
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_context_with_real_customer():
    """Test context loading/updating with real customer data"""
    print("🔍 Testing Unified Context with Real Database")
    print("=" * 50)
    
    try:
        import sys
        sys.path.append('/Users/hansoncheng/Documents/Projects/voice-agent-platform')
        
        from src.core.unified_context import get_unified_context_manager
        
        context_manager = get_unified_context_manager()
        print("✅ Context manager initialized")
        
        # Test with a real customer (we'll use a test phone number)
        test_phone = "+15551234567"  # Use a test number
        
        print(f"\n1. Loading context for test customer: {test_phone}")
        
        # Load existing context
        existing_context = await context_manager.load_unified_context(test_phone)
        print(f"   ✅ Loaded context:")
        print(f"     • Summary: {existing_context.get('summary', 'None')[:100]}")
        print(f"     • Key Facts: {len(existing_context.get('key_facts', []))}")
        print(f"     • Interactions: {existing_context.get('interaction_count', 0)}")
        print(f"     • Channels: {existing_context.get('channels_used', [])}")
        
        print(f"\n2. Testing context update...")
        
        # Test updating context with new interaction
        new_interaction = {
            "channel": "sms",
            "message": "My water heater is making strange noises and not heating properly",
            "response": "I'll schedule a technician to check your water heater",
            "intent": "service_inquiry",
            "urgency": "medium"
        }
        
        updated_context = await context_manager.update_unified_context(
            customer_id=test_phone,
            new_interaction=new_interaction
        )
        
        print(f"   ✅ Context updated:")
        print(f"     • Summary: {updated_context.get('summary', 'None')[:100]}")
        print(f"     • Key Facts: {len(updated_context.get('key_facts', []))}")
        print(f"     • Interactions: {updated_context.get('interaction_count', 0)}")
        
        # Show recent changes
        if updated_context.get('key_facts'):
            print(f"     • Latest Facts: {updated_context['key_facts'][-2:]}")
        
        print(f"\n3. Testing context summary for AI...")
        
        ai_summary = await context_manager.get_context_summary_for_ai(test_phone)
        print(f"   ✅ AI Summary: {ai_summary}")
        
        print(f"\n🎉 Context test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Context test failed: {e}")
        logger.exception("Context test failed")
        return False

async def test_ai_reasoning_quick():
    """Quick AI reasoning test"""
    print("\n🧠 Quick AI Reasoning Test")
    print("=" * 30)
    
    try:
        import sys
        sys.path.append('/Users/hansoncheng/Documents/Projects/voice-agent-platform')
        
        from src.core.ai_reasoning import get_ai_reasoning, ResponseFormat
        
        ai_reasoning = get_ai_reasoning()
        
        # Quick test messages
        test_messages = [
            "Help! My basement is flooding!",
            "I need to schedule a repair",
            "How much do you charge?"
        ]
        
        for msg in test_messages:
            print(f"\nTesting: '{msg}'")
            
            analysis = await ai_reasoning.analyze_message(
                message=msg,
                response_format=ResponseFormat.MINIMAL
            )
            
            print(f"  ✅ {analysis.intent.primary_intent.value} | {analysis.emergency.level.value} | {analysis.sentiment.sentiment}")
        
        return True
        
    except Exception as e:
        print(f"❌ AI reasoning quick test failed: {e}")
        return False

async def main():
    """Run quick tests"""
    print("⚡ Quick AI & Context Tests")
    print("=" * 40)
    
    # Test AI reasoning first (faster)
    ai_success = await test_ai_reasoning_quick()
    
    # Test context with database
    context_success = await test_context_with_real_customer()
    
    print(f"\n📊 Results:")
    print(f"AI Reasoning: {'✅ PASSED' if ai_success else '❌ FAILED'}")
    print(f"Context Manager: {'✅ PASSED' if context_success else '❌ FAILED'}")
    
    if ai_success and context_success:
        print(f"\n🎉 All quick tests passed!")
    else:
        print(f"\n⚠️  Some tests failed - check logs above")

if __name__ == "__main__":
    asyncio.run(main())
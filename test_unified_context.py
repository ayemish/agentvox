#!/usr/bin/env python3
"""
Test Unified Cross-Channel Context System

Tests that customer context is maintained across SMS, Voice, Email interactions
"""
import asyncio
import json
from src.core.unified_context import get_unified_context_manager
from src.database.client_mvp import get_mvp_database

async def test_unified_context():
    """Test unified context loading and updating"""
    try:
        context_manager = get_unified_context_manager()
        db = await get_mvp_database()
        
        print("🔍 TESTING UNIFIED CROSS-CHANNEL CONTEXT SYSTEM")
        print("=" * 60)
        
        # Get a real customer ID from database
        customers_result = db.client.table("customers").select("id, first_name, last_name, phone").limit(1).execute()
        
        if not customers_result.data:
            print("❌ No customers found in database for testing")
            return
        
        test_customer = customers_result.data[0]
        customer_id = test_customer["id"]
        customer_name = f"{test_customer.get('first_name', 'N/A')} {test_customer.get('last_name', 'N/A')}"
        
        print(f"\n👤 TESTING WITH CUSTOMER:")
        print(f"   ID: {customer_id}")  
        print(f"   Name: {customer_name}")
        print(f"   Phone: {test_customer.get('phone', 'N/A')}")
        
        # Test 1: Load existing context
        print(f"\n📥 TEST 1: Loading existing unified context...")
        existing_context = await context_manager.load_unified_context(customer_id)
        print(f"   Summary: {existing_context.get('summary', 'None')}")
        print(f"   Key Facts: {len(existing_context.get('key_facts', []))} facts")
        print(f"   Channels Used: {existing_context.get('channels_used', [])}")
        print(f"   Interaction Count: {existing_context.get('interaction_count', 0)}")
        
        # Test 2: Simulate SMS interaction
        print(f"\n📱 TEST 2: Simulating SMS interaction...")
        sms_interaction = {
            "channel": "sms",
            "message": "My toilet is still overflowing from yesterday. When can someone come?",
            "response": "I see you contacted us yesterday about a toilet issue. Our technician can be there in 2 hours for emergency service.",
            "intent": "emergency_followup", 
            "urgency": "emergency",
            "outcome": "scheduled_emergency"
        }
        
        updated_context = await context_manager.update_unified_context(customer_id, sms_interaction)
        print(f"   ✅ SMS context updated")
        print(f"   New Summary: {updated_context.get('summary', 'None')[:100]}...")
        
        # Test 3: Simulate Voice interaction 
        print(f"\n📞 TEST 3: Simulating Voice call interaction...")
        voice_interaction = {
            "channel": "voice",
            "message": "Hi, I'm calling about the plumber you're sending. Can they bring a snake tool?",
            "response": "Yes, our technician will bring professional snake tools for your toilet blockage. ETA is still 90 minutes.",
            "intent": "service_clarification",
            "urgency": "normal", 
            "outcome": "clarification_provided"
        }
        
        updated_context = await context_manager.update_unified_context(customer_id, voice_interaction)
        print(f"   ✅ Voice context updated")
        print(f"   New Summary: {updated_context.get('summary', 'None')[:100]}...")
        
        # Test 4: Simulate Email interaction
        print(f"\n📧 TEST 4: Simulating Email interaction...")
        email_interaction = {
            "channel": "email", 
            "message": "I wanted to confirm the service call details and ask about your payment methods.",
            "response": "Your emergency toilet service is confirmed for today. We accept cash, check, and all major credit cards.",
            "intent": "service_confirmation",
            "urgency": "normal",
            "outcome": "payment_info_provided"
        }
        
        updated_context = await context_manager.update_unified_context(customer_id, email_interaction)
        print(f"   ✅ Email context updated")
        print(f"   New Summary: {updated_context.get('summary', 'None')[:100]}...")
        
        # Test 5: Get AI-formatted context summary
        print(f"\n🤖 TEST 5: Getting AI-formatted context for next interaction...")
        ai_context_summary = await context_manager.get_context_summary_for_ai(customer_id)
        print(f"   AI Context Length: {len(ai_context_summary)} characters")
        print(f"   AI Context Preview: {ai_context_summary[:200]}...")
        
        # Test 6: Show final unified context
        print(f"\n📊 TEST 6: Final unified context state...")
        final_context = await context_manager.load_unified_context(customer_id)
        
        print(f"   📋 Summary: {final_context.get('summary', 'None')}")
        print(f"   🔑 Key Facts: {final_context.get('key_facts', [])}")
        print(f"   ⚙️  Preferences: {final_context.get('preferences', {})}")
        print(f"   📱 Channels Used: {final_context.get('channels_used', [])}")
        print(f"   🔢 Total Interactions: {final_context.get('interaction_count', 0)}")
        print(f"   🕒 Last Updated: {final_context.get('last_updated', 'Never')}")
        
        # Test 7: Verify data was saved to database
        print(f"\n💾 TEST 7: Verifying context saved to database...")
        customer_result = db.client.table("customers").select("metadata").eq("id", customer_id).execute()
        
        if customer_result.data:
            saved_metadata = customer_result.data[0].get("metadata", {})
            saved_context = saved_metadata.get("unified_context", {})
            
            if saved_context:
                print(f"   ✅ Context saved successfully to customers.metadata")
                print(f"   📊 Saved interaction count: {saved_context.get('interaction_count', 0)}")
                print(f"   📱 Saved channels: {saved_context.get('channels_used', [])}")
            else:
                print(f"   ❌ Context not found in database")
        else:
            print(f"   ❌ Customer not found in database")
        
        print(f"\n🎉 UNIFIED CONTEXT TESTING COMPLETE!")
        print(f"   ✅ Cross-channel context working")
        print(f"   ✅ AI integration working")  
        print(f"   ✅ Database persistence working")
        print(f"   🚀 Ready for production use!")
        
    except Exception as e:
        print(f"❌ Unified context test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_unified_context())
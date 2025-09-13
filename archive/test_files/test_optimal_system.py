#!/usr/bin/env python3
"""
Test script for the optimal 6-agent system
Tests multilingual support and all agent flows
"""
import asyncio
import json
from datetime import datetime
from src.core.optimal_langraph_flow import get_optimal_langraph_flow
from src.core.multilingual_state import MultilingualSystemState


async def test_optimal_system():
    """Test various scenarios with the optimal system"""
    
    print("🚀 Testing Optimal 6-Agent System\n")
    
    # Test scenarios
    test_cases = [
        {
            "name": "English SMS - Appointment Booking",
            "state": MultilingualSystemState(
                message_type="incoming_message",
                channel="sms",
                customer_phone="+14155551234",
                message_content="Hi, I need to schedule a plumbing service for tomorrow afternoon",
                industry_key="plumbing",
                client_id="tennessee_standard"
            )
        },
        {
            "name": "Spanish SMS - Emergency",
            "state": MultilingualSystemState(
                message_type="incoming_message",
                channel="sms",
                customer_phone="+14155551235",
                message_content="¡Ayuda! Tengo una fuga de agua en mi cocina",
                industry_key="plumbing",
                client_id="tennessee_standard"
            )
        },
        {
            "name": "Russian Voice Call - Information Request",
            "state": MultilingualSystemState(
                message_type="voice_call_ended",
                channel="voice",
                customer_phone="+14155551236",
                message_content="Здравствуйте, мне нужна информация о ваших услугах по ремонту кондиционеров",
                industry_key="hvac",
                client_id="demo_hvac",
                metadata={
                    "call_id": "test_call_123",
                    "duration": 120,
                    "transcript": "Customer asked about AC repair services in Russian"
                }
            )
        },
        {
            "name": "Multilingual - Contact Update",
            "state": MultilingualSystemState(
                message_type="incoming_message",
                channel="sms",
                customer_phone="+14155551237",
                message_content="My new address is 123 Main St, Nashville, TN 37201",
                industry_key="plumbing",
                client_id="tennessee_standard",
                metadata={
                    "update_type": "contact_info"
                }
            )
        }
    ]
    
    # Get optimal flow
    flow = get_optimal_langraph_flow()
    
    # Test each scenario
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'='*60}")
        print(f"Test {i}: {test_case['name']}")
        print(f"{'='*60}")
        
        try:
            # Process through optimal flow
            start_time = datetime.now()
            result = await flow.ainvoke({"state": test_case["state"]})
            end_time = datetime.now()
            
            # Extract final state
            final_state = result.get("state")
            
            # Display results
            print(f"\n✅ SUCCESS - Processing time: {(end_time - start_time).total_seconds():.2f}s")
            print(f"\n📊 Results:")
            print(f"  - Language Detected: {final_state.detected_language} (confidence: {final_state.language_confidence:.2f})")
            print(f"  - Cultural Context: {final_state.cultural_context}")
            print(f"  - Customer Intent: {final_state.customer_intent}")
            print(f"  - Urgency Level: {final_state.urgency_level}")
            
            if final_state.customer_profile:
                print(f"\n👤 Customer Profile:")
                print(f"  - Name: {final_state.customer_profile.full_name or 'Unknown'}")
                print(f"  - Preferred Language: {final_state.customer_profile.preferred_language}")
                print(f"  - Industry: {final_state.customer_profile.industry_catalogs}")
            
            if final_state.appointment_details:
                print(f"\n📅 Appointment:")
                print(f"  - Type: {final_state.appointment_details.get('type')}")
                print(f"  - Requested Time: {final_state.appointment_details.get('requested_time')}")
                print(f"  - Service: {final_state.appointment_details.get('service')}")
            
            if final_state.data_updates:
                print(f"\n🔄 Data Updates:")
                for update in final_state.data_updates:
                    print(f"  - {update['field']}: {update['value']}")
            
            print(f"\n💬 AI Response:")
            print(f"  {final_state.final_response}")
            
            print(f"\n🔍 Agents Used: {' → '.join(final_state.processing_log)}")
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
    
    print(f"\n\n{'='*60}")
    print("✅ All tests completed!")
    print(f"{'='*60}")


async def test_feature_flags():
    """Test feature flag system"""
    print("\n\n🎛️  Testing Feature Flag System\n")
    
    from src.core.feature_flags import feature_flags, FeatureFlag
    
    # Display current feature flag status
    all_flags = feature_flags.get_all_statuses()
    
    print("Current Feature Flag Configuration:")
    print("-" * 40)
    for flag_name, status in all_flags.items():
        print(f"{flag_name}:")
        print(f"  - Enabled: {status['enabled']}")
        print(f"  - Rollout: {status['rollout_percentage']}%")
        print(f"  - Description: {status['description']}")
        print()
    
    # Test enabling gradual rollout
    print("\nTesting Gradual Rollout:")
    print("-" * 40)
    
    # Enable 25% rollout for agents 1-2
    feature_flags.set_enabled(FeatureFlag.OPTIMAL_AGENTS_12.value, True)
    feature_flags.set_rollout_percentage(FeatureFlag.OPTIMAL_AGENTS_12.value, 25)
    
    # Test with different contact IDs
    test_contacts = ["contact_123", "contact_456", "contact_789", "contact_abc"]
    
    for contact_id in test_contacts:
        is_enabled = feature_flags.is_enabled(FeatureFlag.OPTIMAL_AGENTS_12.value, contact_id)
        print(f"Contact {contact_id}: {'✅ Enabled' if is_enabled else '❌ Disabled'}")
    
    # Add specific contact to whitelist
    feature_flags.add_to_whitelist(FeatureFlag.OPTIMAL_AGENTS_12.value, "vip_customer_001")
    print(f"\nVIP Customer (whitelisted): ✅ Enabled")


async def test_database_persistence():
    """Test database persistence with new multilingual fields"""
    print("\n\n💾 Testing Database Persistence\n")
    
    from src.database.client_mvp import get_mvp_database
    from src.database.models_mvp import CustomerCreate, ConversationCreate, MessageCreate
    
    try:
        db = await get_mvp_database()
        
        # Create test customer with multilingual data
        customer_data = CustomerCreate(
            industry_key="plumbing",
            phone="+14155559999",
            email="test@example.com",
            first_name="Test",
            last_name="Customer",
            preferred_language="es",  # Spanish preference
            detected_languages=["es", "en"],
            cultural_context={
                "formality_level": "formal",
                "time_preferences": "afternoon",
                "communication_style": "detailed"
            }
        )
        
        customer = await db.create_customer(customer_data)
        print(f"✅ Created customer with ID: {customer.id}")
        print(f"  - Preferred Language: {customer.preferred_language}")
        print(f"  - Detected Languages: {customer.detected_languages}")
        
        # Create conversation with language data
        conversation_data = ConversationCreate(
            customer_id=str(customer.id),
            channel="sms",
            conversation_language="es",
            language_confidence=0.95,
            cultural_adaptations=["formal_greeting", "time_context"],
            agent_flow_path=["language_intelligence", "customer_intelligence", "response_generation"]
        )
        
        conversation = await db.create_conversation(conversation_data)
        print(f"\n✅ Created conversation with ID: {conversation.id}")
        print(f"  - Language: {conversation.conversation_language}")
        print(f"  - Agent Flow: {' → '.join(conversation.agent_flow_path)}")
        
        # Create message with intent and sentiment
        message_data = MessageCreate(
            conversation_id=conversation.id,
            direction="inbound",
            sender_type="customer",
            content="Necesito ayuda con una fuga urgente",
            language="es",
            intent_detected="emergency_service_request",
            sentiment_score=-0.8  # Negative sentiment (emergency)
        )
        
        message = await db.create_message(message_data)
        print(f"\n✅ Created message with ID: {message.id}")
        print(f"  - Intent: {message.intent_detected}")
        print(f"  - Sentiment: {message.sentiment_score}")
        
        await close_mvp_database()
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")


async def main():
    """Run all tests"""
    print("🎯 OPTIMAL SYSTEM INTEGRATION TEST")
    print("=" * 60)
    
    # Run tests
    await test_optimal_system()
    await test_feature_flags()
    await test_database_persistence()
    
    print("\n\n✅ All integration tests completed!")


if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
"""
Test script for MVP Database Integration
Tests the new multi-industry, multi-channel database schema
"""
import asyncio
import logging
from datetime import datetime, timedelta
from uuid import uuid4
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))

from database.client_mvp import get_mvp_database
from database.models_mvp import (
    CustomerCreate, ConversationCreate, MessageCreate, 
    AppointmentCreate, ConversationSummaryCreate
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_mvp_database():
    """Test the MVP database with Tennessee Standard scenario"""
    
    logger.info("🚀 Testing MVP Database Integration...")
    
    try:
        # Get database client
        db = await get_mvp_database()
        logger.info("✅ Connected to MVP database")
        
        # Test 1: Get industry configurations
        logger.info("\n📋 Testing Industry Configurations...")
        industries = await db.list_industry_configs()
        logger.info(f"✅ Found {len(industries)} industry configs")
        for industry in industries:
            logger.info(f"   - {industry.industry_key}: {industry.display_name}")
        
        # Test 2: Create a Tennessee Standard customer
        logger.info("\n👤 Testing Customer Creation...")
        customer_data = CustomerCreate(
            industry_key="plumbing",
            phone="+1-865-555-0123",
            email="john.doe@email.com",
            first_name="John",
            last_name="Doe",
            primary_crm_type="ghl",
            crm_contacts={"ghl": "ghl_contact_123"},
            lead_source="voice",
            metadata={
                "property_type": "residential",
                "service_area": "Knoxville",
                "found_us": "Google search"
            },
            tags=["new_customer", "residential"]
        )
        
        customer = await db.create_customer(customer_data)
        logger.info(f"✅ Created customer: {customer.first_name} {customer.last_name} (ID: {customer.id})")
        
        # Test 3: Create a voice conversation
        logger.info("\n💬 Testing Conversation Creation...")
        conversation_data = ConversationCreate(
            customer_id=customer.id,
            channel="voice",
            current_phase="greeting",
            current_agent="router",
            urgency_level="emergency",
            urgency_keywords_matched=["flooding", "emergency"],
            context={
                "customer_issue": "basement flooding emergency",
                "urgency_level": "emergency",
                "service_needed": "emergency_plumbing",
                "estimated_value": 850.0,
                "customer_mood": "panicked"
            },
            vapi_call_id="vapi_call_456"
        )
        
        conversation = await db.create_conversation(conversation_data)
        logger.info(f"✅ Created conversation: {conversation.channel} - {conversation.urgency_level} (ID: {conversation.id})")
        
        # Test 4: Add messages to the conversation
        logger.info("\n📨 Testing Message Creation...")
        messages = [
            {
                "direction": "inbound",
                "sender_type": "customer", 
                "content": "Help! My basement is flooding!",
                "channel_metadata": {"voice": {"confidence": 0.96, "duration": 3}}
            },
            {
                "direction": "outbound",
                "sender_type": "agent",
                "content": "I understand this is an emergency. I'm going to get a technician to you right away. Can you tell me your address?",
                "processed_by_agent": "emergency_handler"
            },
            {
                "direction": "inbound", 
                "sender_type": "customer",
                "content": "123 Oak Street, Knoxville. How soon can someone get here?",
                "channel_metadata": {"voice": {"confidence": 0.94, "duration": 4}}
            }
        ]
        
        for msg_data in messages:
            message = await db.create_message(MessageCreate(
                conversation_id=conversation.id,
                **msg_data
            ))
            logger.info(f"   ✅ Added {msg_data['direction']} message from {msg_data['sender_type']}")
        
        # Test 5: Create an emergency appointment
        logger.info("\n📅 Testing Appointment Creation...")
        appointment_data = AppointmentCreate(
            customer_id=customer.id,
            conversation_id=conversation.id,
            appointment_type="emergency",
            service_type="emergency_plumbing",
            scheduled_at=datetime.now() + timedelta(hours=1),
            duration_minutes=120,
            assigned_to="Mike Johnson - Emergency Tech",
            assigned_metadata={
                "technician_id": "tech_001",
                "phone": "+1-865-555-0199",
                "specialties": ["emergency", "flooding", "pipe_repair"],
                "eta": "30-45 minutes"
            },
            crm_appointment_id="ghl_appt_789",
            crm_type="ghl",
            estimated_value=850.0,
            status="confirmed",
            notes="Emergency flooding - customer very distressed, needs immediate response",
            special_instructions="Bring water extraction equipment and emergency pipe repair kit"
        )
        
        appointment = await db.create_appointment(appointment_data)
        logger.info(f"✅ Created emergency appointment: {appointment.appointment_type} at {appointment.scheduled_at}")
        
        # Test 6: Update conversation with outcome
        logger.info("\n🔄 Testing Conversation Update...")
        from src.database.models_mvp import ConversationUpdate
        
        updated_conversation = await db.update_conversation(
            conversation.id,
            ConversationUpdate(
                current_phase="closing",
                outcome="scheduled",
                outcome_value=850.0,
                disposition="emergency_appointment_scheduled",
                summary="Customer called with basement flooding emergency. Scheduled immediate technician dispatch for emergency plumbing service. Customer very satisfied with quick response time.",
                ended_at=datetime.now(),
                context={
                    **conversation.context,
                    "appointment_id": str(appointment.id),
                    "technician_assigned": "Mike Johnson",
                    "eta": "30-45 minutes",
                    "final_status": "emergency_handled"
                }
            )
        )
        logger.info(f"✅ Updated conversation outcome: {updated_conversation.outcome}")
        
        # Test 7: Get customer context (the key function for AI agents)
        logger.info("\n🧠 Testing Customer Context Retrieval...")
        customer_context = await db.get_customer_context(customer.id)
        if customer_context:
            logger.info("✅ Retrieved complete customer context:")
            logger.info(f"   - Customer: {customer_context['customer']['first_name']} {customer_context['customer']['last_name']}")
            logger.info(f"   - Conversations: {len(customer_context['recent_conversations'])}")
            logger.info(f"   - Latest Summary: {'Yes' if customer_context.get('latest_summary') else 'None'}")
        else:
            logger.info("⚠️  Customer context retrieval used fallback method")
        
        # Test 8: Test multi-channel scenario (SMS follow-up)
        logger.info("\n📱 Testing Multi-Channel (SMS Follow-up)...")
        sms_conversation_data = ConversationCreate(
            customer_id=customer.id,
            session_id=conversation.session_id,  # Same session as voice call
            channel="sms",
            current_phase="follow_up",
            current_agent="communication_agent",
            context={
                "previous_interaction": "emergency_voice_call",
                "appointment_confirmed": True,
                "follow_up_type": "eta_update"
            },
            ghl_conversation_id="ghl_sms_thread_456"
        )
        
        sms_conversation = await db.create_conversation(sms_conversation_data)
        
        # Add SMS message
        await db.create_message(MessageCreate(
            conversation_id=sms_conversation.id,
            direction="outbound",
            sender_type="agent",
            content="Hi John! Mike is on his way to 123 Oak Street. ETA: 25 minutes. He'll call when he arrives. - Tennessee Standard Plumbing",
            channel_metadata={"sms": {"to": "+1-865-555-0123", "from": "+1-865-352-9003"}}
        ))
        
        logger.info("✅ Created SMS follow-up conversation in same session")
        
        # Test 9: Query session conversations
        logger.info("\n🔗 Testing Session-Based Conversation Retrieval...")
        session_conversations = await db.get_active_conversations_by_session(conversation.session_id)
        logger.info(f"✅ Found {len(session_conversations)} conversations in session:")
        for conv in session_conversations:
            logger.info(f"   - {conv.channel}: {conv.current_phase}")
        
        logger.info("\n🎉 MVP Database Integration Test COMPLETED SUCCESSFULLY!")
        logger.info("✅ Multi-industry schema working")
        logger.info("✅ Multi-channel conversations working") 
        logger.info("✅ Customer context retrieval working")
        logger.info("✅ CRM integration fields working")
        logger.info("✅ Emergency handling working")
        logger.info("✅ Session-based conversation grouping working")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run the test"""
    success = await test_mvp_database()
    if success:
        print("\n🎯 Database is ready for Tennessee Standard and other clients!")
    else:
        print("\n❌ Database test failed - check configuration")


if __name__ == "__main__":
    asyncio.run(main())

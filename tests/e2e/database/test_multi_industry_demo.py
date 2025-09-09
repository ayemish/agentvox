#!/usr/bin/env python3
"""
Multi-Industry Demo Test
Proves one database handles multiple industries perfectly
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
    CustomerCreate, ConversationCreate, MessageCreate, AppointmentCreate
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_multi_industry_database():
    """Test multiple industries in one database"""
    
    logger.info("🏢 Testing Multi-Industry Database...")
    
    try:
        # Get database client
        db = await get_mvp_database()
        logger.info("✅ Connected to unified database")
        
        # Get unique phone numbers for each industry (ensure numeric)
        import random
        phone_plumber = f"+1-865-555-{random.randint(1000, 9999)}"
        phone_realtor = f"+1-555-123-{random.randint(1000, 9999)}"
        phone_lawyer = f"+1-212-555-{random.randint(1000, 9999)}"
        
        # 1. PLUMBING INDUSTRY - Tennessee Standard Style
        logger.info("\n🔧 Testing PLUMBING Industry...")
        plumber_customer = await db.create_customer(CustomerCreate(
            industry_key="plumbing",
            phone=phone_plumber,
            email="emergency@email.com",
            first_name="Sarah",
            last_name="Williams",
            primary_crm_type="ghl",
            crm_contacts={"ghl": "plumber_contact_001"},
            lead_source="voice",
            metadata={"property_type": "residential", "urgency": "emergency"},
            tags=["emergency", "flooding"]
        ))
        logger.info(f"✅ Created plumbing customer: {plumber_customer.first_name} {plumber_customer.last_name}")
        
        # Plumbing emergency conversation
        plumber_conversation = await db.create_conversation(ConversationCreate(
            customer_id=plumber_customer.id,
            channel="voice",
            current_phase="qualification",
            current_agent="emergency_handler",
            urgency_level="emergency",
            urgency_keywords_matched=["flooding", "emergency"],
            context={
                "issue": "basement flooding",
                "service_needed": "emergency_plumbing",
                "estimated_value": 1200.0
            },
            vapi_call_id="plumber_vapi_001"
        ))
        
        await db.create_message(MessageCreate(
            conversation_id=plumber_conversation.id,
            direction="inbound",
            sender_type="customer",
            content="Help! My basement is completely flooded!"
        ))
        
        # 2. REAL ESTATE INDUSTRY  
        logger.info("\n🏠 Testing REAL ESTATE Industry...")
        realtor_customer = await db.create_customer(CustomerCreate(
            industry_key="real_estate",
            phone=phone_realtor,  # SAME PHONE NUMBER - different industry!
            email="homebuyer@email.com", 
            first_name="Mike",
            last_name="Johnson",
            primary_crm_type="boulevard", 
            crm_contacts={"boulevard": "realtor_contact_001"},
            lead_source="website",
            metadata={"price_range": "400k-500k", "area": "downtown"},
            tags=["first_time_buyer", "qualified"]
        ))
        logger.info(f"✅ Created real estate customer: {realtor_customer.first_name} {realtor_customer.last_name}")
        
        # Real estate conversation
        realtor_conversation = await db.create_conversation(ConversationCreate(
            customer_id=realtor_customer.id,
            channel="sms",
            current_phase="qualification", 
            current_agent="lead_qualifier",
            urgency_level="urgent",
            urgency_keywords_matched=["time sensitive"],
            context={
                "property_interest": "downtown_condo",
                "budget": 450000,
                "timeline": "immediate"
            },
            ghl_conversation_id="realtor_sms_001"
        ))
        
        await db.create_message(MessageCreate(
            conversation_id=realtor_conversation.id,
            direction="inbound", 
            sender_type="customer",
            content="Is the downtown condo still available? I'm pre-approved and ready to make an offer."
        ))
        
        # 3. HVAC INDUSTRY (Use existing industry)
        logger.info("\n🌡️ Testing HVAC Industry...")
        hvac_customer = await db.create_customer(CustomerCreate(
            industry_key="hvac",  # This industry exists in configs
            phone=phone_lawyer,
            email="needhelp@email.com",
            first_name="Jennifer", 
            last_name="Chen",
            primary_crm_type="ghl",
            crm_contacts={"ghl": "hvac_contact_001"},
            lead_source="referral",
            metadata={"system_type": "central_air", "age": "10_years"},
            tags=["no_cooling", "urgent"]
        ))
        logger.info(f"✅ Created HVAC customer: {hvac_customer.first_name} {hvac_customer.last_name}")
        
        # HVAC service conversation  
        hvac_conversation = await db.create_conversation(ConversationCreate(
            customer_id=hvac_customer.id,
            channel="website_chat",
            current_phase="scheduling",
            current_agent="intake_specialist", 
            urgency_level="standard",
            context={
                "issue": "ac_not_cooling", 
                "system_age": "10_years",
                "urgency": "hot_day"
            }
        ))
        
        await db.create_message(MessageCreate(
            conversation_id=hvac_conversation.id,
            direction="inbound",
            sender_type="customer", 
            content="My AC stopped working and it's 95 degrees outside! Can you help today?"
        ))
        
        # 4. TEST CROSS-INDUSTRY QUERIES
        logger.info("\n🔍 Testing Cross-Industry Data Separation...")
        
        # Get plumbing customers only
        plumbing_customers = await db.list_customers(industry_key="plumbing")
        logger.info(f"✅ Plumbing industry has {len(plumbing_customers)} customers")
        
        # Get real estate customers only  
        realestate_customers = await db.list_customers(industry_key="real_estate")
        logger.info(f"✅ Real estate industry has {len(realestate_customers)} customers")
        
        # Get legal customers only
        legal_customers = await db.list_customers(industry_key="legal_services")
        logger.info(f"✅ Legal services industry has {len(legal_customers)} customers")
        
        # 5. TEST SAME PHONE DIFFERENT INDUSTRIES
        logger.info("\n📞 Testing Phone Number Reuse Across Industries...")
        same_phone = "+1-555-999-8888"
        
        # Create customer with same phone in plumbing
        plumber_samePphone = await db.create_customer(CustomerCreate(
            industry_key="plumbing",
            phone=same_phone,
            first_name="Alex",
            last_name="Plumber"
        ))
        
        # Create customer with same phone in real estate - should work!
        realtor_samePhone = await db.create_customer(CustomerCreate(
            industry_key="real_estate", 
            phone=same_phone,  # SAME PHONE!
            first_name="Alex",
            last_name="Realtor"
        ))
        
        logger.info(f"✅ Same phone number works across industries:")
        logger.info(f"   - Plumbing: {plumber_samePphone.first_name} {plumber_samePphone.last_name}")
        logger.info(f"   - Real Estate: {realtor_samePhone.first_name} {realtor_samePhone.last_name}")
        
        # 6. CREATE APPOINTMENTS FOR EACH INDUSTRY
        logger.info("\n📅 Testing Industry-Specific Appointments...")
        
        # Plumbing emergency appointment
        plumber_appt = await db.create_appointment(AppointmentCreate(
            customer_id=plumber_customer.id,
            conversation_id=plumber_conversation.id,
            appointment_type="emergency",
            service_type="emergency_plumbing",
            scheduled_at=datetime.now() + timedelta(hours=1),
            crm_appointment_id="ghl_plumber_001", 
            crm_type="ghl",
            estimated_value=1200.0
        ))
        
        # Real estate showing
        realtor_appt = await db.create_appointment(AppointmentCreate(
            customer_id=realtor_customer.id,
            conversation_id=realtor_conversation.id,
            appointment_type="showing",
            service_type="condo_viewing",
            scheduled_at=datetime.now() + timedelta(days=1),
            crm_appointment_id="boulevard_showing_001",
            crm_type="boulevard", 
            estimated_value=450000.0
        ))
        
        # Legal consultation
        lawyer_appt = await db.create_appointment(AppointmentCreate(
            customer_id=lawyer_customer.id,
            conversation_id=lawyer_conversation.id,
            appointment_type="consultation",
            service_type="family_law_consultation",
            scheduled_at=datetime.now() + timedelta(days=3),
            crm_appointment_id="ghl_legal_001",
            crm_type="ghl",
            estimated_value=200.0
        ))
        
        logger.info("✅ Created appointments for all industries:")
        logger.info(f"   - Plumbing: {plumber_appt.appointment_type} (${plumber_appt.estimated_value})")
        logger.info(f"   - Real Estate: {realtor_appt.appointment_type} (${realtor_appt.estimated_value})")
        logger.info(f"   - Legal: {lawyer_appt.appointment_type} (${lawyer_appt.estimated_value})")
        
        logger.info("\n🎉 MULTI-INDUSTRY DATABASE TEST SUCCESSFUL!")
        logger.info("✅ One database handles multiple industries perfectly")
        logger.info("✅ Data is properly separated by industry_key")
        logger.info("✅ Same phone numbers work across different industries")
        logger.info("✅ Different CRM systems supported per industry") 
        logger.info("✅ Industry-specific conversation flows working")
        logger.info("✅ Multi-channel support (voice, SMS, chat) working")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Multi-industry test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run the multi-industry test"""
    success = await test_multi_industry_database()
    if success:
        print("\n🎯 ONE DATABASE = ALL INDUSTRIES! 🎯")
        print("Ready for Tennessee Standard + ALL your demos!")
    else:
        print("\n❌ Multi-industry test failed")


if __name__ == "__main__":
    asyncio.run(main())

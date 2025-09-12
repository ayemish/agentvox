#!/usr/bin/env python3
"""
Test our critical fixes
"""
import asyncio
import sys
from datetime import datetime
from src.database.client_mvp import get_mvp_database

async def test_fixes():
    """Test the fixes we implemented"""
    try:
        db = await get_mvp_database()
        
        customer_phone = "2025400350"
        ghl_contact_id = "MwsTWCWiZbrDfS2QPPBt"
        
        print("🧪 Testing Critical Fixes")
        print("=" * 60)
        
        # 1. Test GHL Contact ID linking
        print("1️⃣ TESTING GHL CONTACT ID LINKING:")
        print("-" * 40)
        
        customer = await db.get_customer_by_phone("plumbing", customer_phone)
        if customer:
            print(f"✅ Customer found: {customer.first_name} {customer.last_name}")
            print(f"   - Customer ID: {customer.id}")
            print(f"   - Current CRM Contacts: {customer.crm_contacts}")
            
            # Test our sync function
            from src.agents.crm_integration_agent import CRMIntegrationAgent
            
            crm_agent = CRMIntegrationAgent("plumbing", "tennessee_standard")
            
            # Simulate CRM contact data
            fake_crm_contact = {
                "id": ghl_contact_id,
                "phone": customer_phone,
                "firstName": customer.first_name,
                "lastName": customer.last_name
            }
            
            # Test the sync function
            await crm_agent._sync_crm_contact_to_database(customer.phone, fake_crm_contact)
            
            # Check if it worked
            updated_customer = await db.get_customer_by_phone("plumbing", customer_phone)
            print(f"   - Updated CRM Contacts: {updated_customer.crm_contacts}")
            
            if updated_customer.crm_contacts.get("ghl") == ghl_contact_id:
                print("   ✅ GHL Contact ID linking WORKS!")
            else:
                print("   ❌ GHL Contact ID linking FAILED!")
                
        else:
            print("❌ Customer not found!")
        
        print()
        
        # 2. Test Unified Context Updates
        print("2️⃣ TESTING UNIFIED CONTEXT UPDATES:")
        print("-" * 40)
        
        if customer:
            from src.core.unified_context import UnifiedContextManager
            
            context_manager = UnifiedContextManager()
            
            # Test loading context
            try:
                context = await context_manager.load_unified_context(customer.id)
                print(f"✅ Context loaded for customer {customer.id}")
                print(f"   - Recent conversations: {len(context.get('recent_conversations', []))}")
                
                # Test updating context with voice call data
                voice_interaction = {
                    "channel": "voice",
                    "type": "call_completed",
                    "timestamp": datetime.utcnow().isoformat(),
                    "content": "Customer called about plumbing service",
                    "metadata": {
                        "call_id": "test-call-123",
                        "outcome": "completed"
                    }
                }
                
                updated_context = await context_manager.update_unified_context(
                    customer.id, 
                    voice_interaction
                )
                print("   ✅ Unified context update WORKS!")
                
            except Exception as e:
                print(f"   ❌ Unified context update FAILED: {e}")
        
        print()
        
        # 3. Test Database Appointment Creation
        print("3️⃣ TESTING APPOINTMENT SYNC:")
        print("-" * 40)
        
        if customer:
            try:
                from src.database.models_mvp import AppointmentCreate
                from dateutil.parser import parse as parse_date
                
                # Test appointment creation
                test_appointment = AppointmentCreate(
                    customer_id=str(customer.id),
                    external_appointment_id="test-apt-123",
                    title="Test Plumbing Service",
                    appointment_type="service_call",
                    service_type="Plumbing",
                    scheduled_at=parse_date("2025-09-15T10:00:00Z"),
                    estimated_duration_minutes=60,
                    status="scheduled",
                    notes="Test appointment from fix validation",
                    metadata={
                        "crm_source": "ghl",
                        "created_from": "test"
                    }
                )
                
                appointment_id = await db.create_appointment(test_appointment.model_dump())
                print(f"✅ Appointment creation WORKS! ID: {appointment_id}")
                
                # Clean up test appointment
                db.client.table("appointments").delete().eq("id", appointment_id).execute()
                print("   ✅ Test appointment cleaned up")
                
            except Exception as e:
                print(f"   ❌ Appointment creation FAILED: {e}")
                import traceback
                traceback.print_exc()
        
        print()
        print("=" * 60)
        print("🎯 SUMMARY:")
        print("- GHL Contact ID linking: Testing...")
        print("- Unified Context updates: Testing...")
        print("- Appointment sync: Testing...")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_fixes())
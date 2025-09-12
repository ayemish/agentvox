#!/usr/bin/env python3
"""
Check VAPI call data in Supabase database
"""
import asyncio
import sys
from datetime import datetime
from src.database.client_mvp import get_mvp_database

async def check_vapi_call():
    """Check if VAPI call was properly logged"""
    try:
        db = await get_mvp_database()
        
        call_id = "53fa9755-2ab0-4053-9a1b-be3cfc2fb1bb"
        customer_phone = "+12025400350"
        ghl_contact_id = "MwsTWCWiZbrDfS2QPPBt"
        appointment_id = "RNVK41qljVI2q50gS9Wp"
        
        print("🔍 Checking VAPI Call Database Records")
        print("=" * 60)
        print(f"Call ID: {call_id}")
        print(f"Customer Phone: {customer_phone}")
        print(f"GHL Contact ID: {ghl_contact_id}")
        print(f"Appointment ID: {appointment_id}")
        print()
        
        # 1. Check customers table
        print("1️⃣ CHECKING CUSTOMERS TABLE:")
        print("-" * 40)
        
        # Search by phone number
        customer_by_phone = await db.get_customer_by_phone("plumbing", customer_phone.replace("+1", ""))
        if customer_by_phone:
            print(f"✅ Customer found by phone: {customer_by_phone.first_name} {customer_by_phone.last_name}")
            print(f"   - Customer ID: {customer_by_phone.id}")
            print(f"   - CRM Contacts: {customer_by_phone.crm_contacts}")
            print(f"   - Phone: {customer_by_phone.phone}")
            print(f"   - Created: {customer_by_phone.created_at}")
            print(f"   - Last CRM Sync: {customer_by_phone.last_crm_sync}")
            customer_id = customer_by_phone.id
        else:
            # Try without +1 prefix
            alt_phone = customer_phone.replace("+1", "")
            customer_by_phone = await db.get_customer_by_phone("plumbing", alt_phone)
            if customer_by_phone:
                print(f"✅ Customer found by alternate phone format: {customer_by_phone.first_name} {customer_by_phone.last_name}")
                customer_id = customer_by_phone.id
            else:
                print(f"❌ Customer NOT found by phone number: {customer_phone}")
                customer_id = None
        
        # Also search by GHL contact ID
        if customer_id and customer_by_phone:
            ghl_id_in_contacts = customer_by_phone.crm_contacts.get("ghl", None) == ghl_contact_id
            print(f"   - GHL Contact ID matches: {ghl_id_in_contacts}")
        
        print()
        
        # 2. Check conversations table
        print("2️⃣ CHECKING CONVERSATIONS TABLE:")
        print("-" * 40)
        
        conversations = []
        if customer_id:
            conversations = await db.get_customer_conversations(customer_id, channel="voice")
            
        if conversations:
            print(f"✅ Found {len(conversations)} voice conversations for customer")
            for i, conv in enumerate(conversations):
                print(f"   Conversation {i+1}:")
                print(f"   - ID: {conv.id}")
                print(f"   - Started: {conv.started_at}")
                print(f"   - Phase: {conv.current_phase}")
                print(f"   - Channel: {conv.channel}")
                print(f"   - External ID: {conv.external_conversation_id}")
                print(f"   - VAPI Call ID: {conv.vapi_call_id}")
                print(f"   - Context contains call_id: {call_id in str(conv.context) if conv.context else False}")
                print()
        else:
            print("❌ No voice conversations found for customer")
        
        print()
        
        # 3. Check messages table
        print("3️⃣ CHECKING MESSAGES TABLE:")
        print("-" * 40)
        
        total_messages = 0
        for conv in conversations:
            messages = await db.get_conversation_messages(conv.id)
            if messages:
                print(f"✅ Conversation {conv.id} has {len(messages)} messages")
                total_messages += len(messages)
                
                for j, msg in enumerate(messages):
                    print(f"   Message {j+1}: {msg.sender_type} ({msg.direction}) - {msg.content[:100]}...")
                    if msg.channel_metadata and call_id in str(msg.channel_metadata):
                        print(f"   ↳ Contains call_id in channel_metadata ✅")
            else:
                print(f"❌ Conversation {conv.id} has no messages")
        
        if total_messages == 0:
            print("❌ No messages found for any conversations")
        
        print()
        
        # 4. Check appointments table  
        print("4️⃣ CHECKING APPOINTMENTS TABLE:")
        print("-" * 40)
        
        if customer_id:
            appointments = await db.get_customer_appointments(customer_id)
            
            if appointments:
                print(f"✅ Found {len(appointments)} appointments for customer")
                for i, apt in enumerate(appointments):
                    print(f"   Appointment {i+1}:")
                    print(f"   - ID: {apt.id}")
                    print(f"   - External ID: {apt.external_appointment_id}")
                    print(f"   - Scheduled: {apt.scheduled_at}")
                    print(f"   - Title: {apt.title}")
                    print(f"   - Status: {apt.status}")
                    print(f"   - Service: {apt.service_type}")
                    print(f"   - Matches expected: {apt.external_appointment_id == appointment_id}")
                    print()
            else:
                print("❌ No appointments found for customer")
        else:
            print("❌ Cannot check appointments - no customer found")
        
        print()
        
        # 5. Check for unified context updates
        print("5️⃣ CHECKING UNIFIED CONTEXT:")
        print("-" * 40)
        
        if customer_id:
            try:
                context = await db.get_customer_context(customer_id)
                if context:
                    print("✅ Customer context available:")
                    print(f"   - Recent conversations: {len(context.get('recent_conversations', []))}")
                    print(f"   - Latest summary available: {context.get('latest_summary') is not None}")
                    print(f"   - Context generated at: {context.get('context_generated_at')}")
                else:
                    print("❌ No unified customer context found")
            except Exception as e:
                print(f"❌ Error fetching customer context: {e}")
        else:
            print("❌ Cannot check unified context - no customer found")
        
        print()
        
        # 6. Check for database errors or sync issues
        print("6️⃣ CHECKING FOR DATABASE ERRORS:")
        print("-" * 40)
        
        try:
            # Check CRM sync logs for recent activity
            sync_logs = await db.get_sync_logs(
                entity_type="conversation",
                crm_type="ghl", 
                limit=10
            )
            
            recent_logs = [log for log in sync_logs if log.metadata and (call_id in str(log.metadata) or ghl_contact_id in str(log.metadata))]
            
            if recent_logs:
                print(f"✅ Found {len(recent_logs)} CRM sync logs related to this call")
                for log in recent_logs:
                    print(f"   - Status: {log.sync_status}")
                    print(f"   - Attempted: {log.attempted_at}")
                    print(f"   - Error: {log.error_message or 'None'}")
            else:
                print("ℹ️ No CRM sync logs found for this call")
            
        except Exception as e:
            print(f"❌ Error checking sync logs: {e}")
        
        print()
        print("=" * 60)
        print("📊 SUMMARY:")
        print(f"Customer Found: {'✅' if customer_id else '❌'}")
        print(f"Conversations: {len(conversations)} found")
        print(f"Messages: {total_messages} found")
        print(f"Appointments: {len(appointments) if customer_id and 'appointments' in locals() else '?'} found")
        print(f"Unified Context: {'✅' if customer_id and 'context' in locals() and context else '❌'}")
        
    except Exception as e:
        print(f"❌ Database check failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(check_vapi_call())
#!/usr/bin/env python3
"""
Test the GHL integration directly to see what's happening
"""

import asyncio
import os
import sys

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

async def test_direct_ghl_call():
    """Test the GHL integration directly"""
    
    try:
        from src.integrations.ghl_integration import GHLIntegration
        from src.core.crm_config import get_crm_config
        
        print("🧪 TESTING DIRECT GHL INTEGRATION")
        print("=" * 60)
        print("🎯 Goal: Call GHL API directly to see what we get")
        print("📋 Contact ID: MwsTWCWiZbrDfS2QPPBt")
        print()
        
        # Initialize GHL integration
        ghl_config = get_crm_config("ghl", "tennessee_standard")
        ghl_integration = GHLIntegration(ghl_config)
        
        print("🔐 Authenticating with GHL...")
        auth_success = await ghl_integration.authenticate()
        
        if not auth_success:
            print("❌ Authentication failed!")
            return
            
        print("✅ Authentication successful!")
        
        # Get appointments directly
        contact_id = "MwsTWCWiZbrDfS2QPPBt"
        print(f"\n🔍 Getting appointments for contact: {contact_id}")
        
        appointments = await ghl_integration.get_contact_appointments(contact_id)
        
        print(f"\n📊 RESULTS:")
        print(f"   Number of appointments returned: {len(appointments)}")
        
        if appointments:
            print(f"\n📋 APPOINTMENT DETAILS:")
            for i, apt in enumerate(appointments):
                print(f"\n   Appointment {i+1}:")
                print(f"      ID: {apt.get('id', 'N/A')}")
                print(f"      Title: {apt.get('title', 'N/A')}")
                print(f"      Status: {apt.get('appointmentStatus', apt.get('status', 'N/A'))}")
                print(f"      Start Time: {apt.get('startTime', 'N/A')}")
                print(f"      End Time: {apt.get('endTime', 'N/A')}")
        else:
            print("\n❌ NO APPOINTMENTS RETURNED")
            print("This is the root cause of the issue!")
        
        # Close the connection
        await ghl_integration.close()
        
    except Exception as e:
        print(f"💥 ERROR: {e}")
        import traceback
        print(f"📍 Full traceback:")
        print(traceback.format_exc())

if __name__ == "__main__":
    asyncio.run(test_direct_ghl_call())
    
    print("\n" + "=" * 60)
    print("🔍 WHAT THIS TELLS US:")
    print("If appointments are returned: The issue is in the Appointment Agent filtering")
    print("If no appointments returned: The issue is in the GHL integration itself")
    print("If there's an error: We need to fix the integration configuration")
    print("=" * 60)

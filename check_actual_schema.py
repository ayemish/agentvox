#!/usr/bin/env python3
"""
Check actual Supabase schema using API calls
"""
from supabase import create_client, Client

SUPABASE_URL = "https://wbuqrcijfjvfvqwpfrrc.supabase.co"
SERVICE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6IndidXFyY2lqZmp2ZnZxd3BmcnJjIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1NzM2Mjk0OCwiZXhwIjoyMDcyOTM4OTQ4fQ.sqIhBr7mfytizzvbp51ZcGOuXnjBBLOVcUeXH4HG910"

def check_schema():
    """Check actual database schema"""
    try:
        # Use service role key to bypass RLS
        supabase: Client = create_client(SUPABASE_URL, SERVICE_KEY)
        
        print("🔍 Checking actual database schema...")
        
        # Try to create a test conversation to see what columns are expected/missing
        test_data = {
            "customer_id": "test-customer-123",
            "channel": "sms",
            "conversation_language": "en",
            "language_confidence": 1.0,
            "agent_flow_path": ["language_intelligence", "customer_intelligence"]
        }
        
        try:
            # This might succeed or give us schema error info
            result = supabase.table("conversations").insert(test_data).execute()
            print(f"✅ Test insert succeeded: {result.data}")
            
            # Clean up test data
            if result.data:
                test_id = result.data[0]['id']
                supabase.table("conversations").delete().eq('id', test_id).execute()
                print("🧹 Cleaned up test data")
                
        except Exception as insert_error:
            print(f"📋 Schema info from insert error: {insert_error}")
            
        # Try to select from conversations to see existing structure
        try:
            result = supabase.table("conversations").select("*").limit(1).execute()
            if result.data:
                print(f"✅ Conversations table columns: {list(result.data[0].keys())}")
            else:
                print("⚠️ Conversations table is empty")
        except Exception as select_error:
            print(f"❌ Select error: {select_error}")
            
        # Check customers table
        try:
            result = supabase.table("customers").select("*").limit(1).execute()
            if result.data:
                print(f"✅ Customers table columns: {list(result.data[0].keys())}")
            else:
                print("⚠️ Customers table is empty")
        except Exception as cust_error:
            print(f"📋 Customers schema info: {cust_error}")
            
        # Check messages table
        try:
            result = supabase.table("messages").select("*").limit(1).execute()
            if result.data:
                print(f"✅ Messages table columns: {list(result.data[0].keys())}")
            else:
                print("⚠️ Messages table is empty")
        except Exception as msg_error:
            print(f"📋 Messages schema info: {msg_error}")
            
    except Exception as e:
        print(f"❌ Database connection error: {e}")

if __name__ == "__main__":
    check_schema()